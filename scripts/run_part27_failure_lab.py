from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.warehouse.workload import (
    MaterializedViewState,
    compare_workload,
    evaluate_mv_state,
    query_guard,
    refresh_mv,
)

OUT = ROOT / "evidence" / "part-27" / "failure_lab.json"

stale = evaluate_mv_state(3, 2)
failed_refresh = refresh_mv(MaterializedViewState(3, 2), fail=True)
expensive = query_guard(8_000_000, 12.0, max_rows=5_000_000, max_seconds=60.0)
spike = compare_workload([500.0] * 16, 4, 4)

report = {
    "part": 27,
    "runtime": "deterministic_failure_lab",
    "stale_mv": stale,
    "refresh_failure": failed_refresh.refresh_status,
    "refresh_failure_kept_prior_version": failed_refresh.refreshed_version == 2,
    "expensive_query": expensive,
    "concurrency_spike": spike,
}
report["passed"] = all([
    stale == "STALE",
    failed_refresh.refresh_status == "FAILED",
    report["refresh_failure_kept_prior_version"],
    expensive == "ABORT_MAX_SCAN_ROWS",
    spike["primary_only"]["p95_queue_ms"] > 0,
    spike["queue_reduction_ms"] > 0,
])

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
