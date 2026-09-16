from __future__ import annotations

from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.governance.lake_formation import audit_cases, load_policy, validate_policy

EVIDENCE = ROOT / "evidence" / "part-34"
EVIDENCE.mkdir(parents=True, exist_ok=True)
policy = load_policy(ROOT / "config" / "lake_formation_governance.json")

cases = [
    {"principal": "role:retail-analyst", "resource_name": "retail.orders", "action": "SELECT", "column": "amount"},
    {"principal": "role:retail-analyst", "resource_name": "retail.orders", "action": "SELECT", "column": "customer_id"},
    {"principal": "role:retail-analyst", "resource_name": "finance.payments", "action": "SELECT", "column": "amount"},
    {"principal": "role:finance-analyst", "resource_name": "finance.payments", "action": "SELECT", "column": "settlement_account"},
    {"principal": "role:finance-analyst", "resource_name": "retail.orders", "action": "SELECT", "column": "amount"},
    {"principal": "account:external-consumer", "resource_name": "retail.orders", "action": "SELECT", "column": "amount"},
    {"principal": "account:external-consumer", "resource_name": "retail.orders", "action": "SELECT", "column": "customer_id"},
]

report = audit_cases(policy, cases)
report.update({
    "part": 34,
    "policy_errors": validate_policy(policy),
    "truth_classification": policy["truth_classification"],
    "authenticated_aws_enforcement": policy["authenticated_aws_enforcement"],
    "persistent_resources_created": policy["persistent_resources_created"],
})
serialized = json.dumps(report, indent=2)
contains_sensitive_identifier = bool(
    re.search(r"\b\d{12}\b", serialized) or "arn:aws:iam::" in serialized
)
report["sanitized_identifiers"] = not contains_sensitive_identifier
report["passed"] = (
    report["allow_count"] == 3
    and report["deny_count"] == 4
    and not report["policy_errors"]
    and report["sanitized_identifiers"]
)
(EVIDENCE / "access_proof.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
