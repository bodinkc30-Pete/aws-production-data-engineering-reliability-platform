from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "dlq_routing.json").read_text(encoding="utf-8-sig"))
TF = (ROOT / "infra" / "terraform" / "modules" / "dlq_operations" / "main.tf").read_text(encoding="utf-8-sig")
WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
OUT = ROOT / "evidence" / "part-22"
OUT.mkdir(parents=True, exist_ok=True)

errors = []
if CONTRACT.get("max_receive_count") != 5:
    errors.append("max_receive_count_not_bounded")
if CONTRACT.get("redrive_rate_per_second", 999) > 500:
    errors.append("redrive_rate_exceeds_aws_limit")
if set(CONTRACT.get("redrive_requires", [])) != {"correction_applied", "validation_passed", "owner_approved"}:
    errors.append("redrive_criteria_incomplete")
if CONTRACT.get("persistent_resources_created") is not False:
    errors.append("runtime_truth_boundary_invalid")

required_tf = [
    'resource "aws_sqs_queue" "source"', 'resource "aws_sqs_queue" "dlq"',
    'redrivePermission = "byQueue"', 'ApproximateNumberOfMessagesVisible',
    'resource "aws_sns_topic" "dlq_alerts"', 'resource "aws_dynamodb_table" "audit"',
]
for token in required_tf:
    if token not in TF:
        errors.append(f"terraform_missing:{token}")

required_ci = [
    "dlq-operational-policy:",
    "tests/test_part22_dlq_routing.py",
    "scripts/run_part22_failure_lab.py",
    "scripts/validate_part22_dlq.py",
]
for token in required_ci:
    if token not in WORKFLOW:
        errors.append(f"ci_missing:{token}")

report = {
    "part": 22,
    "contract_valid": not any(e.startswith("max_") or e.startswith("redrive_") for e in errors),
    "terraform_design_valid": not any(e.startswith("terraform_missing") for e in errors),
    "ci_operational_gate_present": not any(e.startswith("ci_missing") for e in errors),
    "aws_runtime_status": CONTRACT.get("aws_runtime_status"),
    "persistent_resources_created": CONTRACT.get("persistent_resources_created"),
    "errors": errors,
    "passed": not errors,
}
(OUT / "policy_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
