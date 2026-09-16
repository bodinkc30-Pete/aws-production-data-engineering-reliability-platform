from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "streaming_reliability.json").read_text(encoding="utf-8-sig"))
MODULE = (ROOT / "infra" / "terraform" / "modules" / "kinesis_reliability" / "main.tf").read_text(encoding="utf-8-sig")
VARS = (ROOT / "infra" / "terraform" / "modules" / "kinesis_reliability" / "variables.tf").read_text(encoding="utf-8-sig")


def main() -> int:
    errors = []
    if CONTRACT.get("retention_hours") != 24:
        errors.append("retention_hours_not_24")
    if CONTRACT.get("checkpoint_commit") != "after_successful_batch":
        errors.append("checkpoint_commit_invalid")
    if CONTRACT.get("persistent_resources_created") is not False:
        errors.append("persistent_runtime_overclaim")
    required = [
        'resource "aws_kinesis_stream" "this"',
        'resource "aws_dynamodb_table" "checkpoints"',
        'resource "aws_dynamodb_table" "dedup"',
        'GetRecords.IteratorAgeMilliseconds',
        'WriteProvisionedThroughputExceeded',
        'ReadProvisionedThroughputExceeded',
    ]
    for token in required:
        if token not in MODULE:
            errors.append(f"terraform_missing:{token}")
    if 'stream_mode = "PROVISIONED"' not in MODULE:
        errors.append("stream_mode_not_provisioned")
    if 'alias/aws/kinesis' not in VARS:
        errors.append("kms_default_missing")
    if 'var.retention_hours >= 24 && var.retention_hours <= 168' not in VARS:
        errors.append("retention_bound_missing")

    report = {
        "part": 18,
        "contract_valid": not any(not e.startswith("terraform_") for e in errors),
        "terraform_design_valid": not errors,
        "checkpointing_present": "checkpoints" in MODULE,
        "dedup_present": "dedup" in MODULE,
        "lag_monitoring_present": "GetRecords.IteratorAgeMilliseconds" in MODULE,
        "aws_runtime_status": CONTRACT["aws_runtime_status"],
        "persistent_resources_created": CONTRACT["persistent_resources_created"],
        "errors": errors,
        "passed": not errors,
    }
    out = ROOT / "evidence" / "part-18" / "policy_validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
