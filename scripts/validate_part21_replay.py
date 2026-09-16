
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

contract = json.loads((ROOT / "config" / "replay_framework.json").read_text(encoding="utf-8-sig"))
workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
module = (ROOT / "infra" / "terraform" / "modules" / "replay_control" / "main.tf").read_text(encoding="utf-8-sig")

errors = []
if contract.get("checkpoint_policy") != "compare_and_swap":
    errors.append("checkpoint_policy_invalid")
if contract.get("overlap_policy") != "reject_active_overlap":
    errors.append("overlap_policy_invalid")
if "replay-backfill-policy:" not in workflow:
    errors.append("ci_gate_missing")
for token in [
    'resource "aws_dynamodb_table" "audit"',
    'resource "aws_dynamodb_table" "locks"',
    'billing_mode                = "PAY_PER_REQUEST"',
    'point_in_time_recovery',
]:
    if token not in module:
        errors.append(f"terraform_missing:{token}")

report = {
    "part": 21,
    "contract_valid": not errors,
    "terraform_design_valid": not any(e.startswith("terraform_") for e in errors),
    "ci_replay_gate_present": "replay-backfill-policy:" in workflow,
    "aws_runtime_status": contract["aws_runtime_status"],
    "persistent_resources_created": contract["persistent_resources_created"],
    "errors": errors,
    "passed": not errors,
}
out = ROOT / "evidence" / "part-21" / "policy_validation.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
