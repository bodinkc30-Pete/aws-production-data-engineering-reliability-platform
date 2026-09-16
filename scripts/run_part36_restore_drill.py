from __future__ import annotations

from pathlib import Path
from time import perf_counter
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.recovery.backup_restore_dr import (
    backup_inventory,
    load_policy,
    result_record,
    restore_sequence,
    simulate_restore,
)

POLICY = load_policy(ROOT / "config" / "backup_restore_dr.json")
EVIDENCE = ROOT / "evidence" / "part-36"
EVIDENCE.mkdir(parents=True, exist_ok=True)

scenarios = [
    ("deleted_object", {"incident": "DELETED_OBJECT", "elapsed_minutes": 24}),
    ("deleted_table", {"incident": "DELETED_TABLE", "elapsed_minutes": 31}),
    ("corrupted_state", {"incident": "CORRUPTED_STATE", "elapsed_minutes": 42}),
    (
        "regional_failover",
        {
            "incident": "PRIMARY_PATH_UNAVAILABLE",
            "primary_available": False,
            "recovery_region_available": True,
            "elapsed_minutes": 67,
        },
    ),
]

started = perf_counter()
results = {}
for name, kwargs in scenarios:
    results[name] = result_record(simulate_restore(POLICY, **kwargs))
duration_seconds = round(perf_counter() - started, 6)

report = {
    "part": 36,
    "drill_type": "DETERMINISTIC_LOCAL_RECOVERY_SIMULATION",
    "objectives": POLICY["objectives"],
    "inventory": backup_inventory(POLICY),
    "restore_sequence": restore_sequence(POLICY),
    "regional_strategy": POLICY["regional_strategy"],
    "scenarios": results,
    "timed_drill_seconds": duration_seconds,
    "all_recovered": all(item["recovered"] for item in results.values()),
    "all_reconciled": all(item["reconciliation_passed"] for item in results.values()),
    "all_rpo_met": all(item["rpo_met"] for item in results.values()),
    "all_rto_met": all(item["rto_met"] for item in results.values()),
    "authenticated_aws_runtime": False,
    "persistent_resources_created": False,
    "incremental_aws_resource_cost": 0,
}
report["passed"] = all(
    report[key]
    for key in ("all_recovered", "all_reconciled", "all_rpo_met", "all_rto_met")
)
(EVIDENCE / "restore_drill.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
