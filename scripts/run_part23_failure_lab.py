from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.lakehouse.iceberg_model import (
    CommitConflict,
    DataFile,
    IcebergTable,
    InvalidEvolution,
    default_order_schema,
    reconcile_rows,
)

OUT = ROOT / "evidence" / "part-23" / "failure_lab.json"
TARGET = 128 * 1024 * 1024

table = IcebergTable.create(default_order_schema(), ("days(event_ts)",))
rows = [
    {"order_id": f"o{i}", "tenant_id": "t1", "event_ts": "2026-09-01T00:00:00Z", "amount": float(i)}
    for i in range(1, 7)
]
files = [DataFile(f"data/f{i}.parquet", "2026-09-01", 32 * 1024 * 1024, (f"o{i}",)) for i in range(1, 7)]
base = table.current.snapshot_id
append_snapshot = table.append(rows, files, base_snapshot_id=base)

conflict_blocked = False
try:
    table.append(
        [{"order_id": "late", "tenant_id": "t9", "event_ts": "2026-09-03T00:00:00Z", "amount": 1.0}],
        [DataFile("data/late.parquet", "2026-09-03", 10, ("late",))],
        base_snapshot_id=base,
    )
except CommitConflict:
    conflict_blocked = True

bad_schema_blocked = False
bad_schema = default_order_schema()
bad_schema["amount"] = {"type": "string", "required": True}
try:
    table.evolve_schema(bad_schema, base_snapshot_id=table.current.snapshot_id)
except InvalidEvolution:
    bad_schema_blocked = True

before_compaction_rows = table.query_snapshot()
before_compaction_metrics = table.file_metrics(TARGET)
compacted = table.compact(
    base_snapshot_id=table.current.snapshot_id,
    target_file_size_bytes=TARGET,
    min_input_files=5,
)
after_compaction_rows = table.query_snapshot()
after_compaction_metrics = table.file_metrics(TARGET)
compaction_reconciliation = reconcile_rows(before_compaction_rows, after_compaction_rows)

rollback_target_rows = table.query_snapshot(append_snapshot.snapshot_id)
rollback_snapshot = table.rollback(
    append_snapshot.snapshot_id,
    base_snapshot_id=table.current.snapshot_id,
)
rollback_rows = table.query_snapshot()
rollback_reconciliation = reconcile_rows(rollback_target_rows, rollback_rows)

report = {
    "part": 23,
    "runtime": "deterministic_simulation",
    "conflicting_write_blocked": conflict_blocked,
    "bad_schema_evolution_blocked": bad_schema_blocked,
    "snapshot_history": table.history(),
    "before_compaction": before_compaction_metrics,
    "after_compaction": after_compaction_metrics,
    "compaction_snapshot_id": compacted.snapshot_id,
    "compaction_query_consistency": compaction_reconciliation,
    "rollback_target_snapshot_id": append_snapshot.snapshot_id,
    "rollback_snapshot_id": rollback_snapshot.snapshot_id,
    "rollback_query_consistency": rollback_reconciliation,
    "passed": all([
        conflict_blocked,
        bad_schema_blocked,
        after_compaction_metrics["file_count"] < before_compaction_metrics["file_count"],
        compaction_reconciliation["passed"],
        rollback_reconciliation["passed"],
    ]),
}
OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
