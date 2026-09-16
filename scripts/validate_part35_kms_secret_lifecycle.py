from __future__ import annotations

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "part-35"
policy = json.loads((ROOT / "config" / "kms_secret_lifecycle.json").read_text(encoding="utf-8-sig"))
proof = json.loads((EVIDENCE / "retrieval_proof.json").read_text(encoding="utf-8-sig"))
lab = json.loads((EVIDENCE / "failure_lab.json").read_text(encoding="utf-8-sig"))
ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
tf = (ROOT / "infra" / "terraform" / "modules" / "kms_secret_lifecycle" / "main.tf").read_text(encoding="utf-8-sig")
errors: list[str] = []

if policy["kms"]["key_owner"] in policy["kms"]["key_users"]:
    errors.append("key_admin_not_separated")
if policy["secrets"]["owner"] == policy["secrets"]["runtime_reader"]:
    errors.append("secret_owner_not_separated")
if policy["audit"]["record_secret_values"] is not False:
    errors.append("secret_values_may_be_logged")
if not proof.get("passed"):
    errors.append("retrieval_proof_failed")
if not lab.get("passed"):
    errors.append("failure_lab_failed")
required_tf = [
    "aws_kms_key", "aws_kms_grant", "encryption_context_subset",
    "aws_secretsmanager_secret", "aws_secretsmanager_secret_rotation",
    "kms:ViaService", "secretsmanager:GetSecretValue",
]
for token in required_tf:
    if token not in tf:
        errors.append(f"terraform_token_missing:{token}")
if "aws_secretsmanager_secret_version" in tf or "secret_string" in tf.lower():
    errors.append("terraform_must_not_store_secret_value")
if "kms-secret-lifecycle-policy:" not in ci:
    errors.append("ci_gate_missing")
if policy.get("authenticated_aws_runtime") is not False:
    errors.append("aws_runtime_boundary_invalid")
if policy.get("persistent_resources_created") is not False:
    errors.append("persistent_resource_boundary_invalid")

result = {
    "part": 35,
    "ownership_valid": "key_admin_not_separated" not in errors and "secret_owner_not_separated" not in errors,
    "rotation_model_valid": policy["kms"]["enable_key_rotation"] is True and policy["secrets"]["rotation_days"] > 0,
    "usage_boundaries_valid": not any(item.startswith("terraform_token_missing") for item in errors),
    "audit_trail_safe": "secret_values_may_be_logged" not in errors,
    "retrieval_pattern_valid": "retrieval_proof_failed" not in errors,
    "failure_lab_valid": "failure_lab_failed" not in errors,
    "ci_gate_present": "ci_gate_missing" not in errors,
    "authenticated_aws_runtime": policy.get("authenticated_aws_runtime"),
    "persistent_resources_created": policy.get("persistent_resources_created"),
    "errors": errors,
    "passed": not errors,
}
EVIDENCE.mkdir(parents=True, exist_ok=True)
(EVIDENCE / "policy_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 1)
