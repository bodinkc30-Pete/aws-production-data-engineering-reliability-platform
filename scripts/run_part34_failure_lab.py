from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.governance.lake_formation import authorize, load_policy

EVIDENCE = ROOT / "evidence" / "part-34"
EVIDENCE.mkdir(parents=True, exist_ok=True)
policy = load_policy(ROOT / "config" / "lake_formation_governance.json")

unauthorized_column = authorize(
    policy, "role:retail-analyst", "retail.orders", "SELECT", "customer_id"
)
unauthorized_table = authorize(
    policy, "role:retail-analyst", "finance.payments", "SELECT", "amount"
)
wrong_tag = authorize(
    policy, "role:finance-analyst", "retail.orders", "SELECT", "amount"
)

changed = deepcopy(policy)
changed["resources"]["retail.orders"]["schema_version"] = 2
changed["resources"]["retail.orders"]["columns"].append("currency")
stale = authorize(
    changed, "role:retail-analyst", "retail.orders", "SELECT", "amount"
)

report = {
    "part": 34,
    "unauthorized_column_access": {
        "detected": unauthorized_column.reason == "COLUMN_NOT_GRANTED",
        "decision": unauthorized_column.to_dict(),
    },
    "unauthorized_table_access": {
        "detected": unauthorized_table.reason == "NO_MATCHING_GRANT",
        "decision": unauthorized_table.to_dict(),
    },
    "wrong_lf_tag_grant": {
        "detected": wrong_tag.reason == "NO_MATCHING_GRANT",
        "decision": wrong_tag.to_dict(),
    },
    "stale_grant_after_schema_change": {
        "detected": stale.reason == "STALE_GRANT_AFTER_SCHEMA_CHANGE",
        "decision": stale.to_dict(),
        "resource_schema_version": 2,
        "grant_schema_version": 1,
    },
}
report["passed"] = all(
    report[key]["detected"]
    for key in (
        "unauthorized_column_access",
        "unauthorized_table_access",
        "wrong_lf_tag_grant",
        "stale_grant_after_schema_change",
    )
)
(EVIDENCE / "failure_lab.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
