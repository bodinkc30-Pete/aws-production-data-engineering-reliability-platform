from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import json
import shutil
import statistics
import time

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

DATES = np.array([f"2026-09-{day:02d}" for day in range(1, 11)], dtype="U10")
TARGET_DATE = "2026-09-01"


@dataclass
class ScaleResult:
    rows: int
    unpartitioned_bytes: int
    partitioned_bytes: int
    target_partition_bytes: int
    write_unpartitioned_s: float
    write_partitioned_s: float
    query_unpartitioned_s: float
    query_partitioned_s: float
    baseline_scan_s: float
    dq_scan_s: float
    dq_overhead_pct: float
    query_speedup: float
    bytes_reduction_pct: float
    throughput_rows_per_s: float

def _make_table(start: int, count: int) -> pa.Table:
    ids = np.arange(start, start + count, dtype=np.int64)
    date_idx = ids % len(DATES)
    event_date = pa.array(DATES[date_idx], type=pa.string())
    shop_id = np.where((ids % 10) < 8, 0, 1 + (ids % 99)).astype(np.int32)
    amount_np = ((ids % 10000) + 100).astype(np.float64) / 100.0
    quality_mask = (ids % 1000) == 0
    quality_value = pa.array(amount_np, mask=quality_mask)
    return pa.table({
        "event_id": pa.array(ids),
        "event_date": event_date,
        "shop_id": pa.array(shop_id),
        "amount": pa.array(amount_np),
        "quality_value": quality_value,
        "is_synthetic": pa.array(np.ones(count, dtype=bool)),
    })


def _dir_size(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*.parquet"))


def _median_runtime(fn, repeats: int = 3) -> float:
    values = []
    for _ in range(repeats):
        started = time.perf_counter()
        fn()
        values.append(time.perf_counter() - started)
    return statistics.median(values)

def _query_sum(dataset: ds.Dataset, target: str) -> float:
    table = dataset.scanner(
        columns=["amount"],
        filter=ds.field("event_date") == target,
    ).to_table()
    value = pc.sum(table["amount"]).as_py()
    return float(value or 0.0)


def _baseline_scan(dataset: ds.Dataset) -> float:
    total = 0.0
    for batch in dataset.scanner(columns=["amount"]).to_batches():
        value = pc.sum(batch.column(0)).as_py()
        total += float(value or 0.0)
    return total


def _dq_scan(dataset: ds.Dataset) -> dict[str, int]:
    nulls = 0
    negatives = 0
    for batch in dataset.scanner(columns=["amount", "quality_value"]).to_batches():
        nulls += batch.column(1).null_count
        negative = pc.less(batch.column(0), 0)
        negatives += int(pc.sum(pc.cast(negative, pa.int64())).as_py() or 0)
    return {"quality_nulls": nulls, "negative_amounts": negatives}


def skew_metrics(rows: int = 1_000_000, partitions: int = 8) -> dict[str, float | int]:
    ids = np.arange(rows, dtype=np.int64)
    shops = np.where((ids % 10) < 8, 0, 1 + (ids % 99)).astype(np.int32)
    baseline_partition = shops % partitions
    salted_partition = np.where(shops == 0, ids % partitions, shops % partitions)
    baseline_counts = np.bincount(baseline_partition, minlength=partitions)
    salted_counts = np.bincount(salted_partition, minlength=partitions)
    mean = rows / partitions
    return {
        "rows": rows,
        "partitions": partitions,
        "hot_key_share": float((shops == 0).mean()),
        "baseline_max_partition_rows": int(baseline_counts.max()),
        "salted_max_partition_rows": int(salted_counts.max()),
        "baseline_max_to_mean": float(baseline_counts.max() / mean),
        "salted_max_to_mean": float(salted_counts.max() / mean),
        "improvement_pct": float((1 - salted_counts.max() / baseline_counts.max()) * 100),
    }


def _benchmark_scale(base: Path, rows: int, chunk_size: int) -> ScaleResult:
    scale_dir = base / str(rows)
    if scale_dir.exists():
        shutil.rmtree(scale_dir)
    part_dir = scale_dir / "partitioned"
    part_dir.mkdir(parents=True, exist_ok=True)
    unpart_file = scale_dir / "unpartitioned.parquet"
    writer = None
    unpart_s = 0.0
    part_s = 0.0
    partitioning = ds.partitioning(pa.schema([("event_date", pa.string())]), flavor="hive")
    file_format = ds.ParquetFileFormat()
    write_options = file_format.make_write_options(compression="zstd")
    try:
        for batch_no, start in enumerate(range(0, rows, chunk_size)):
            count = min(chunk_size, rows - start)
            table = _make_table(start, count)
            if writer is None:
                writer = pq.ParquetWriter(unpart_file, table.schema, compression="zstd")
            t0 = time.perf_counter(); writer.write_table(table, row_group_size=min(100_000, count)); unpart_s += time.perf_counter() - t0
            t0 = time.perf_counter()
            ds.write_dataset(table, part_dir, format=file_format, file_options=write_options, partitioning=partitioning, existing_data_behavior="overwrite_or_ignore", basename_template=f"part-{batch_no:04d}-{{i}}.parquet")
            part_s += time.perf_counter() - t0
    finally:
        if writer is not None:
            writer.close()
    unpart_ds = ds.dataset(unpart_file, format="parquet")
    part_ds = ds.dataset(part_dir, format="parquet", partitioning="hive")
    q_unpart = _median_runtime(lambda: _query_sum(unpart_ds, TARGET_DATE))
    q_part = _median_runtime(lambda: _query_sum(part_ds, TARGET_DATE))
    baseline_s = _median_runtime(lambda: _baseline_scan(unpart_ds))
    dq_s = _median_runtime(lambda: _dq_scan(unpart_ds))
    unpart_bytes = unpart_file.stat().st_size
    part_bytes = _dir_size(part_dir)
    target_bytes = _dir_size(part_dir / f"event_date={TARGET_DATE}")
    overhead = ((dq_s - baseline_s) / baseline_s * 100) if baseline_s else 0.0
    speedup = (q_unpart / q_part) if q_part else 0.0
    bytes_reduction = (1 - target_bytes / unpart_bytes) * 100 if unpart_bytes else 0.0
    return ScaleResult(
        rows=rows,
        unpartitioned_bytes=unpart_bytes,
        partitioned_bytes=part_bytes,
        target_partition_bytes=target_bytes,
        write_unpartitioned_s=unpart_s,
        write_partitioned_s=part_s,
        query_unpartitioned_s=q_unpart,
        query_partitioned_s=q_part,
        baseline_scan_s=baseline_s,
        dq_scan_s=dq_s,
        dq_overhead_pct=overhead,
        query_speedup=speedup,
        bytes_reduction_pct=bytes_reduction,
        throughput_rows_per_s=rows / unpart_s if unpart_s else 0.0,
    )


def run_local_benchmarks(base: Path, scales=(100_000, 1_000_000, 10_000_000), chunk_size: int = 500_000, cleanup: bool = True) -> dict[str, object]:
    base.mkdir(parents=True, exist_ok=True)
    results = [_benchmark_scale(base, rows, chunk_size) for rows in scales]
    output = {
        "scales": [asdict(item) for item in results],
        "skew": skew_metrics(),
        "target_date": TARGET_DATE,
        "partition_count": len(DATES),
    }
    if cleanup:
        shutil.rmtree(base, ignore_errors=True)
    return output
