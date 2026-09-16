from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "event_ingestion.json").read_text(encoding="utf-8-sig"))
MODULE = (ROOT / "infra" / "terraform" / "modules" / "event_ingestion" / "main.tf").read_text(encoding="utf-8-sig")


def main() -> int:
    errors = []
    if CONTRACT.get("delivery_semantics") != "at_least_once":
        errors.append("delivery_semantics_must_be_at_least_once")
    if CONTRACT.get("ordering_semantics") != "not_guaranteed":
        errors.append("ordering_must_not_be_overclaimed")
    if CONTRACT.get("persistent_resources_created") is not False:
        errors.append("persistent_resource_claim_invalid")

    required = [
        'eventbridge = true',
        '"detail-type" = ["Object Created"]',
        'dead_letter_config {',
        'redrive_policy = jsonencode({',
        'billing_mode = "PAY_PER_REQUEST"',
        'kms_master_key_id',
        'identifiers = ["events.amazonaws.com"]',
    ]
    for token in required:
        if token not in MODULE:
            errors.append(f"terraform_missing:{token}")

    if 'actions = ["*"]' in MODULE or 'resources = ["*"]' in MODULE:
        errors.append("wildcard_scope_forbidden")
    if "sqs_managed_sse_enabled" in MODULE:
        errors.append("aws_owned_queue_key_not_allowed_for_eventbridge_target")

    report = {
        "part": 17,
        "contract_valid": not any(e.startswith("delivery_") or e.startswith("ordering_") for e in errors),
        "terraform_event_path_valid": not any(e.startswith("terraform_missing") for e in errors),
        "least_privilege_static_valid": "wildcard_scope_forbidden" not in errors,
        "customer_managed_queue_kms_required": "kms_master_key_id" in MODULE,
        "aws_runtime_status": CONTRACT["aws_runtime_status"],
        "persistent_resources_created": CONTRACT["persistent_resources_created"],
        "errors": errors,
        "passed": not errors,
    }
    out = ROOT / "evidence" / "part-17" / "policy_validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
