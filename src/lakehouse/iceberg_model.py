from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


class CommitConflict(RuntimeError):
    """Optimistic commit failed because the table head changed."""


class InvalidEvolution(ValueError):
    """Schema or partition evolution violates the table contract."""


@dataclass(frozen=True)
class DataFile:
    path: str
    partition: str
    size_bytes: int
    row_keys: tuple[str, ...]


@dataclass(frozen=True)
class Snapshot:
    snapshot_id: int
    parent_snapshot_id: int | None
    operation: str
    schema_id: int
    partition_spec_id: int
    rows: dict[str, dict[str, Any]]
    files: tuple[DataFile, ...]


@dataclass
class IcebergTable:
    schemas: dict[int, dict[str, dict[str, Any]]]
    partition_specs: dict[int, tuple[str, ...]]
    snapshots: dict[int, Snapshot] = field(default_factory=dict)
    current_snapshot_id: int | None = None
    next_snapshot_id: int = 1

    @classmethod
    def create(
        cls,
        schema: dict[str, dict[str, Any]],
        partition_spec: tuple[str, ...],
    ) -> "IcebergTable":
        table = cls(schemas={1: deepcopy(schema)}, partition_specs={1: partition_spec})
        table._commit_snapshot(
            operation="create",
            rows={},
            files=(),
            schema_id=1,
            partition_spec_id=1,
            parent_snapshot_id=None,
        )
        return table

    @property
    def current(self) -> Snapshot:
        assert self.current_snapshot_id is not None
        return self.snapshots[self.current_snapshot_id]

    def _assert_base(self, base_snapshot_id: int) -> None:
        if base_snapshot_id != self.current_snapshot_id:
            raise CommitConflict(
                f"base_snapshot={base_snapshot_id} current_snapshot={self.current_snapshot_id}"
            )

    def _commit_snapshot(
        self,
        *,
        operation: str,
        rows: dict[str, dict[str, Any]],
        files: tuple[DataFile, ...],
        schema_id: int,
        partition_spec_id: int,
        parent_snapshot_id: int | None,
    ) -> Snapshot:
        snapshot = Snapshot(
            snapshot_id=self.next_snapshot_id,
            parent_snapshot_id=parent_snapshot_id,
            operation=operation,
            schema_id=schema_id,
            partition_spec_id=partition_spec_id,
            rows=deepcopy(rows),
            files=files,
        )
        self.snapshots[snapshot.snapshot_id] = snapshot
        self.current_snapshot_id = snapshot.snapshot_id
        self.next_snapshot_id += 1
        return snapshot

    def append(
        self,
        records: list[dict[str, Any]],
        data_files: list[DataFile],
        *,
        base_snapshot_id: int,
        key_field: str = "order_id",
    ) -> Snapshot:
        self._assert_base(base_snapshot_id)
        rows = deepcopy(self.current.rows)
        for row in records:
            key = str(row[key_field])
            rows[key] = deepcopy(row)
        files = self.current.files + tuple(data_files)
        return self._commit_snapshot(
            operation="append",
            rows=rows,
            files=files,
            schema_id=self.current.schema_id,
            partition_spec_id=self.current.partition_spec_id,
            parent_snapshot_id=self.current.snapshot_id,
        )

    def query_snapshot(self, snapshot_id: int | None = None) -> list[dict[str, Any]]:
        snap = self.current if snapshot_id is None else self.snapshots[snapshot_id]
        return [deepcopy(snap.rows[k]) for k in sorted(snap.rows)]

    def history(self) -> list[dict[str, Any]]:
        return [
            {
                "snapshot_id": s.snapshot_id,
                "parent_snapshot_id": s.parent_snapshot_id,
                "operation": s.operation,
                "schema_id": s.schema_id,
                "partition_spec_id": s.partition_spec_id,
                "file_count": len(s.files),
                "row_count": len(s.rows),
            }
            for s in self.snapshots.values()
        ]

    def evolve_schema(
        self,
        new_schema: dict[str, dict[str, Any]],
        *,
        base_snapshot_id: int,
    ) -> Snapshot:
        self._assert_base(base_snapshot_id)
        old = self.schemas[self.current.schema_id]
        removed = sorted(set(old) - set(new_schema))
        type_changes = sorted(
            name for name in old.keys() & new_schema.keys()
            if old[name].get("type") != new_schema[name].get("type")
        )
        added_required = sorted(
            name for name in set(new_schema) - set(old)
            if bool(new_schema[name].get("required"))
        )
        if removed or type_changes or added_required:
            raise InvalidEvolution(
                f"removed={removed};type_changes={type_changes};added_required={added_required}"
            )
        schema_id = max(self.schemas) + 1
        self.schemas[schema_id] = deepcopy(new_schema)
        return self._commit_snapshot(
            operation="schema_evolution",
            rows=self.current.rows,
            files=self.current.files,
            schema_id=schema_id,
            partition_spec_id=self.current.partition_spec_id,
            parent_snapshot_id=self.current.snapshot_id,
        )

    def evolve_partition_spec(
        self,
        new_spec: tuple[str, ...],
        *,
        base_snapshot_id: int,
    ) -> Snapshot:
        self._assert_base(base_snapshot_id)
        if not new_spec or new_spec == self.partition_specs[self.current.partition_spec_id]:
            raise InvalidEvolution("partition_spec_must_change_and_not_be_empty")
        spec_id = max(self.partition_specs) + 1
        self.partition_specs[spec_id] = tuple(new_spec)
        return self._commit_snapshot(
            operation="partition_evolution",
            rows=self.current.rows,
            files=self.current.files,
            schema_id=self.current.schema_id,
            partition_spec_id=spec_id,
            parent_snapshot_id=self.current.snapshot_id,
        )

    def compact(
        self,
        *,
        base_snapshot_id: int,
        target_file_size_bytes: int,
        min_input_files: int,
    ) -> Snapshot:
        self._assert_base(base_snapshot_id)
        if len(self.current.files) < min_input_files:
            raise InvalidEvolution("compaction_threshold_not_met")
        partitions: dict[str, list[DataFile]] = {}
        for data_file in self.current.files:
            partitions.setdefault(data_file.partition, []).append(data_file)
        compacted: list[DataFile] = []
        for partition, files in sorted(partitions.items()):
            all_keys = tuple(key for f in files for key in f.row_keys)
            total_size = sum(f.size_bytes for f in files)
            output_count = max(1, (total_size + target_file_size_bytes - 1) // target_file_size_bytes)
            chunk_size = max(1, (len(all_keys) + output_count - 1) // output_count)
            for index in range(output_count):
                keys = all_keys[index * chunk_size:(index + 1) * chunk_size]
                if not keys:
                    continue
                share = max(1, total_size // output_count)
                compacted.append(
                    DataFile(
                        path=f"compact/{self.next_snapshot_id}/{partition}/{index}.parquet",
                        partition=partition,
                        size_bytes=min(target_file_size_bytes, share),
                        row_keys=tuple(keys),
                    )
                )
        return self._commit_snapshot(
            operation="compact_binpack",
            rows=self.current.rows,
            files=tuple(compacted),
            schema_id=self.current.schema_id,
            partition_spec_id=self.current.partition_spec_id,
            parent_snapshot_id=self.current.snapshot_id,
        )

    def rollback(self, target_snapshot_id: int, *, base_snapshot_id: int) -> Snapshot:
        self._assert_base(base_snapshot_id)
        if target_snapshot_id not in self.snapshots:
            raise KeyError(f"unknown_snapshot:{target_snapshot_id}")
        target = self.snapshots[target_snapshot_id]
        return self._commit_snapshot(
            operation=f"rollback_to_{target_snapshot_id}",
            rows=target.rows,
            files=target.files,
            schema_id=target.schema_id,
            partition_spec_id=target.partition_spec_id,
            parent_snapshot_id=self.current.snapshot_id,
        )

    def file_metrics(self, target_file_size_bytes: int) -> dict[str, Any]:
        files = self.current.files
        small_cutoff = int(target_file_size_bytes * 0.75)
        small = [f for f in files if f.size_bytes < small_cutoff]
        return {
            "file_count": len(files),
            "small_file_count": len(small),
            "small_file_ratio": (len(small) / len(files)) if files else 0.0,
            "total_bytes": sum(f.size_bytes for f in files),
        }


def default_order_schema() -> dict[str, dict[str, Any]]:
    return {
        "order_id": {"type": "string", "required": True},
        "tenant_id": {"type": "string", "required": True},
        "event_ts": {"type": "timestamp", "required": True},
        "amount": {"type": "double", "required": True},
    }


def reconcile_rows(before: list[dict[str, Any]], after: list[dict[str, Any]]) -> dict[str, Any]:
    before_map = {str(r["order_id"]): r for r in before}
    after_map = {str(r["order_id"]): r for r in after}
    mismatched = sorted(k for k in before_map.keys() & after_map.keys() if before_map[k] != after_map[k])
    report = {
        "before_count": len(before_map),
        "after_count": len(after_map),
        "missing": sorted(set(before_map) - set(after_map)),
        "extra": sorted(set(after_map) - set(before_map)),
        "mismatched": mismatched,
    }
    report["passed"] = not report["missing"] and not report["extra"] and not mismatched
    return report
