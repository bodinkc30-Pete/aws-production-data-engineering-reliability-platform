from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.recovery.backup_restore_dr import load_policy, result_record, simulate_restore

POLICY = load_policy(ROOT / "config" / "backup_restore_dr.json")
EVIDENCE = ROOT / "evidence" / "part-36"
EVIDENCE.mkdir(parents=True, exist_ok=True)

cases = {
    "missing_backup": (
        {"incident": "DELETED_OBJECT", "backup_available": False},
        "NO_VALID_BACKUP",
    ),
    "corrupted_state_without_control_backup": (
        {"incident": "CORRUPTED_STATE", "metadata_backup_available": False},
        "CONTROL_STATE_BACKUP_MISSING",
    ),
    "recovery_region_unavailable": (
        {
            "incident": "PRIMARY_PATH_UNAVAILABLE",
            "primary_available": False,
            "recovery_region_available": False,
        },
        "RECOVERY_REGION_UNAVAILABLE",
    ),
    "incomplete_restore": (
        {
            "incident": "INCOMPLETE_RESTORE",
            "expected_rows": 100,
            "restored_rows": 98,
            "checksum_match": False,
        },
        "RESTORE_RECONCILIATION_FAILED",
    ),
    "stale_recovery_point": (
        {"incident": "DELETED_TABLE", "backup_age_minutes": 61},
        "RPO_VIOLATION",
    ),
}

results = {}
for name, (kwargs, expected_reason) in cases.items():
    result = simulate_restore(POLICY, **kwargs)
    record = result_record(result)
    record["expected_reason"] = expected_reason
    record["detected"] = (
        result.recovered is False
        and result.status == "BLOCKED"
        and result.reason == expected_reason
    )
    results[name] = record

report = {
    "part": 36,
    "failure_cases": results,
    "passed": all(item["detected"] for item in results.values()),
}

(EVIDENCE / "failure_lab.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
