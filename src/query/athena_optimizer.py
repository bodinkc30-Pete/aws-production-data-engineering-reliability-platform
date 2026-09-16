from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

MIB = 1024 * 1024
GIB = 1024 * MIB


class QueryPlanningError(RuntimeError):
    """Raised when a query cannot be planned safely."""


@dataclass(frozen=True)
class ParquetFile:
    path: str
    event_date: str
    region: str
    size_bytes: int
    row_count: int
    malformed: bool = False


@dataclass(frozen=True)
class QuerySpec:
    selected_columns: tuple[str, ...]
    event_date: str | None = None
    region: str | None = None
    predicate_column: str | None = None
    predicate_block_fraction: float = 1.0
    expected_catalog_version: int | None = None


@dataclass
class AthenaDataset:
    files: list[ParquetFile]
    columns: tuple[str, ...]
    column_weights: dict[str, float]
    catalog_version: int = 1
    projection_enabled: bool = True
    projection_start: str = "2026-08-01"
    projection_end: str = "2026-09-30"
    projected_regions: tuple[str, ...] = ("ap-southeast-1", "us-east-1")
    bytes_scanned_cutoff_per_query: int = GIB
    file_open_overhead_ms: float = 8.0
    throughput_mib_per_second: float = 400.0

    def existing_partitions(self) -> set[tuple[str, str]]:
        return {(f.event_date, f.region) for f in self.files}

    def projected_partitions(self) -> set[tuple[str, str]]:
        start = date.fromisoformat(self.projection_start)
        end = date.fromisoformat(self.projection_end)
        partitions: set[tuple[str, str]] = set()
        current = start
        while current <= end:
            for region in self.projected_regions:
                partitions.add((current.isoformat(), region))
            current += timedelta(days=1)
        return partitions

    def refresh_catalog(self) -> int:
        self.catalog_version += 1
        return self.catalog_version


def _validate_query(dataset: AthenaDataset, query: QuerySpec) -> None:
    unknown = sorted(set(query.selected_columns) - set(dataset.columns))
    if unknown:
        raise QueryPlanningError(f"unknown_columns:{','.join(unknown)}")
    if query.predicate_column and query.predicate_column not in dataset.columns:
        raise QueryPlanningError(f"unknown_predicate_column:{query.predicate_column}")
    if not 0 < query.predicate_block_fraction <= 1:
        raise QueryPlanningError("predicate_block_fraction_must_be_between_0_and_1")


def _partition_matches(file: ParquetFile, query: QuerySpec) -> bool:
    if query.event_date and file.event_date != query.event_date:
        return False
    if query.region and file.region != query.region:
        return False
    return True


def _partition_identity(query: QuerySpec) -> tuple[str, str] | None:
    if query.event_date and query.region:
        return (query.event_date, query.region)
    return None


def estimate_scan_bytes(dataset: AthenaDataset, query: QuerySpec) -> dict[str, Any]:
    _validate_query(dataset, query)
    if query.expected_catalog_version is not None and query.expected_catalog_version != dataset.catalog_version:
        return {
            "status": "STALE_CATALOG",
            "bytes_scanned": 0,
            "files_opened": 0,
            "rows": None,
            "reason": f"expected_catalog_version={query.expected_catalog_version};actual={dataset.catalog_version}",
        }

    partition = _partition_identity(query)
    if partition and dataset.projection_enabled:
        if partition not in dataset.projected_partitions():
            return {
                "status": "OUTSIDE_PROJECTION_RANGE",
                "bytes_scanned": 0,
                "files_opened": 0,
                "rows": None,
                "reason": "partition_outside_projection_range",
            }
        if partition not in dataset.existing_partitions():
            return {
                "status": "MISSING_PARTITION",
                "bytes_scanned": 0,
                "files_opened": 0,
                "rows": None,
                "reason": "projected_partition_has_no_s3_data",
            }

    candidate_files = [f for f in dataset.files if _partition_matches(f, query)]
    malformed = [f.path for f in candidate_files if f.malformed]
    if malformed:
        return {
            "status": "MALFORMED_PARQUET",
            "bytes_scanned": 0,
            "files_opened": len(candidate_files),
            "rows": None,
            "reason": malformed[0],
        }

    total_weight = sum(dataset.column_weights.values())
    selected_weight = sum(dataset.column_weights[c] for c in query.selected_columns)
    column_fraction = selected_weight / total_weight if total_weight else 1.0
    predicate_fraction = query.predicate_block_fraction if query.predicate_column else 1.0
    raw_bytes = sum(f.size_bytes for f in candidate_files)
    scanned = int(raw_bytes * column_fraction * predicate_fraction)
    rows = int(sum(f.row_count for f in candidate_files) * predicate_fraction)

    duration_ms = (
        (scanned / MIB) / dataset.throughput_mib_per_second * 1000.0
        + len(candidate_files) * dataset.file_open_overhead_ms
    )
    return {
        "status": "OK",
        "bytes_scanned": scanned,
        "raw_partition_bytes": raw_bytes,
        "files_opened": len(candidate_files),
        "rows": rows,
        "column_fraction": round(column_fraction, 6),
        "predicate_fraction": predicate_fraction,
        "estimated_duration_ms": round(duration_ms, 3),
    }


def enforce_workgroup_cutoff(dataset: AthenaDataset, query: QuerySpec) -> dict[str, Any]:
    result = estimate_scan_bytes(dataset, query)
    if result["status"] != "OK":
        return result
    if result["bytes_scanned"] > dataset.bytes_scanned_cutoff_per_query:
        return {
            **result,
            "status": "BYTES_CUTOFF_BLOCKED",
            "reason": "bytes_scanned_cutoff_per_query_exceeded",
        }
    if query.event_date is None and query.region is None:
        return {
            **result,
            "status": "FULL_SCAN_FLAGGED",
            "reason": "missing_partition_predicate",
        }
    return result


def file_size_report(dataset: AthenaDataset, target_mib: int = 128) -> dict[str, Any]:
    sizes = [f.size_bytes for f in dataset.files]
    target = target_mib * MIB
    small = [size for size in sizes if size < target // 2]
    return {
        "file_count": len(sizes),
        "total_bytes": sum(sizes),
        "average_file_mib": round((sum(sizes) / max(len(sizes), 1)) / MIB, 3),
        "small_file_count": len(small),
        "target_file_mib": target_mib,
    }


def compact_files(dataset: AthenaDataset, target_mib: int = 128) -> AthenaDataset:
    target = target_mib * MIB
    grouped: dict[tuple[str, str], list[ParquetFile]] = {}
    for file in dataset.files:
        grouped.setdefault((file.event_date, file.region), []).append(file)
    compacted: list[ParquetFile] = []
    for (event_date, region), files in sorted(grouped.items()):
        total_bytes = sum(f.size_bytes for f in files)
        total_rows = sum(f.row_count for f in files)
        file_count = max(1, (total_bytes + target - 1) // target)
        base_size = total_bytes // file_count
        base_rows = total_rows // file_count
        for index in range(file_count):
            size = base_size if index < file_count - 1 else total_bytes - base_size * (file_count - 1)
            rows = base_rows if index < file_count - 1 else total_rows - base_rows * (file_count - 1)
            compacted.append(ParquetFile(
                path=f"compact/event_date={event_date}/region={region}/part-{index:03d}.parquet",
                event_date=event_date,
                region=region,
                size_bytes=size,
                row_count=rows,
            ))
    return AthenaDataset(
        files=compacted,
        columns=dataset.columns,
        column_weights=dict(dataset.column_weights),
        catalog_version=dataset.catalog_version + 1,
        projection_enabled=dataset.projection_enabled,
        projection_start=dataset.projection_start,
        projection_end=dataset.projection_end,
        projected_regions=dataset.projected_regions,
        bytes_scanned_cutoff_per_query=dataset.bytes_scanned_cutoff_per_query,
        file_open_overhead_ms=dataset.file_open_overhead_ms,
        throughput_mib_per_second=dataset.throughput_mib_per_second,
    )


def estimated_scan_cost_usd(bytes_scanned: int, usd_per_tb: float = 5.0) -> float:
    return round((bytes_scanned / (1024 ** 4)) * usd_per_tb, 8)


def build_demo_dataset(*, malformed_partition: tuple[str, str] | None = None) -> AthenaDataset:
    columns = (
        "event_id", "customer_id", "amount", "status",
        "event_ts", "product_id", "channel", "payload_hash",
    )
    weights = {
        "event_id": 0.10,
        "customer_id": 0.15,
        "amount": 0.08,
        "status": 0.07,
        "event_ts": 0.12,
        "product_id": 0.14,
        "channel": 0.08,
        "payload_hash": 0.26,
    }
    files: list[ParquetFile] = []
    start = date(2026, 8, 1)
    for day_offset in range(30):
        event_date = (start + timedelta(days=day_offset)).isoformat()
        for region in ("ap-southeast-1", "us-east-1"):
            for index in range(4):
                files.append(ParquetFile(
                    path=f"event_date={event_date}/region={region}/part-{index:03d}.parquet",
                    event_date=event_date,
                    region=region,
                    size_bytes=32 * MIB,
                    row_count=250_000,
                    malformed=(malformed_partition == (event_date, region) and index == 0),
                ))
    return AthenaDataset(files=files, columns=columns, column_weights=weights)
