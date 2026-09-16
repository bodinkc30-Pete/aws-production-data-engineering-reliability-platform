from __future__ import annotations

from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.reconciliation.cross_engine import reconcile_pair

POLICY = json.loads((ROOT / "config" / "cross_engine_reconciliation.json").read_text(encoding="utf-8"))
BASE = [
    {"transaction_id": "T001", "business_date": "2026-09-01", "amount": Decimal("10.00"), "semantic_state": "SYNTHETIC", "status": "SETTLED", "is_synthetic": True},
    {"transaction_id": "T002", "business_date": "2026-09-01", "amount": Decimal("0.00"), "semantic_state": "ZERO", "status": "SETTLED", "is_synthetic": True},
    {"transaction_id": "T003", "business_date": "2026-09-01", "amount": None, "semantic_state": "MISSING", "status": "PENDING", "is_synthetic": True},
    {"transaction_id": "T004", "business_date": "2026-09-02", "amount": Decimal("25.50"), "semantic_state": "SYNTHETIC", "status": "SETTLED", "is_synthetic": True},
]
PARTITIONS = ["2026-09-01", "2026-09-02"]


def replace_row(rows, key, **changes):
    updated = deepcopy(rows)
    for row in updated:
        if row["transaction_id"] == key:
            row.update(changes)
            return updated
    raise KeyError(key)


def issues(result):
    return sorted({item["issue"] for item in result["drilldown"]})


def main() -> int:
    missing_partition = reconcile_pair(BASE, deepcopy(BASE), POLICY, PARTITIONS, ["2026-09-01"])
    duplicate_rows = deepcopy(BASE) + [deepcopy(BASE[0])]
    duplicate_warehouse = reconcile_pair(BASE, duplicate_rows, POLICY, PARTITIONS, PARTITIONS)
    amount_rows = replace_row(BASE, "T004", amount=Decimal("26.00"))
    amount_mismatch = reconcile_pair(BASE, amount_rows, POLICY, PARTITIONS, PARTITIONS)
    null_zero_rows = replace_row(BASE, "T003", amount=Decimal("0.00"), semantic_state="ZERO")
    null_zero = reconcile_pair(BASE, null_zero_rows, POLICY, PARTITIONS, PARTITIONS)

    corrupted = duplicate_rows
    corrupted = replace_row(corrupted, "T004", amount=Decimal("26.00"))
    corrupted = replace_row(corrupted, "T003", amount=Decimal("0.00"), semantic_state="ZERO")
    before_recovery = reconcile_pair(BASE, corrupted, POLICY, PARTITIONS, ["2026-09-01"])
    after_recovery = reconcile_pair(BASE, deepcopy(BASE), POLICY, PARTITIONS, PARTITIONS)

    report = {
        "part": 28,
        "runtime": "deterministic_failure_lab",
        "missing_partition_detected": "MISSING_PARTITION" in issues(missing_partition),
        "duplicate_warehouse_row_detected": "DUPLICATE_KEY" in issues(duplicate_warehouse),
        "amount_mismatch_detected": "AMOUNT_MISMATCH" in issues(amount_mismatch),
        "null_vs_zero_detected": "NULL_VS_ZERO_MISMATCH" in issues(null_zero),
        "semantic_state_mismatch_detected": "SEMANTIC_STATE_MISMATCH" in issues(null_zero),
        "hash_mismatch_detected": "HASH_MISMATCH" in issues(amount_mismatch),
        "before_recovery_passed": before_recovery["passed"],
        "before_recovery_issues": issues(before_recovery),
        "after_recovery_passed": after_recovery["passed"],
        "after_recovery_drilldown": after_recovery["drilldown"],
    }
    report["passed"] = all([
        report["missing_partition_detected"], report["duplicate_warehouse_row_detected"],
        report["amount_mismatch_detected"], report["null_vs_zero_detected"],
        report["semantic_state_mismatch_detected"], report["hash_mismatch_detected"],
        not report["before_recovery_passed"], report["after_recovery_passed"],
    ])

    out = ROOT / "evidence" / "part-28" / "failure_lab.json"
    out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
