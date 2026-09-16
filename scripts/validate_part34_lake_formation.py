from __future__ import annotations

from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.governance.lake_formation import load_policy, validate_policy

EVIDENCE = ROOT / "evidence" / "part-34"
policy = load_policy(ROOT / "config" / "lake_formation_governance.json")
access = json.loads((EVIDENCE / "access_proof.json").read_text(encoding="utf-8-sig"))
lab = json.loads((EVIDENCE / "failure_lab.json").read_text(encoding="utf-8-sig"))
ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
doc = (ROOT / "docs" / "part-34" / "LAKE_FORMATION_FINE_GRAINED_GOVERNANCE.md").read_text(encoding="utf-8-sig")
tf = (ROOT / "infra" / "terraform" / "modules" / "lake_formation_governance" / "main.tf").read_text(encoding="utf-8-sig")

errors = validate_policy(policy)
if not access.get("passed"):
    errors.append("access_proof_not_passed")
if not lab.get("passed"):
    errors.append("failure_lab_not_passed")

if "lake-formation-governance-policy:" not in ci:
    errors.append("ci_governance_gate_missing")
for token in ("aws_lakeformation_data_lake_settings", "table_with_columns", "lf_tag_policy"):
    if token not in tf:
        errors.append(f"terraform_control_missing:{token}")
if "IAM_ALLOWED_PRINCIPALS" not in doc:
    errors.append("iam_allowed_principals_activation_warning_missing")
if "authenticated AWS enforcement" not in doc:
    errors.append("truth_boundary_missing")
serialized = json.dumps(access)
if re.search(r"\b\d{12}\b", serialized) or "arn:aws:iam::" in serialized:
    errors.append("unsanitized_identifier_in_access_evidence")
if policy.get("persistent_resources_created") is not False:
    errors.append("persistent_resource_boundary_invalid")
if policy.get("authenticated_aws_enforcement") is not False:
    errors.append("authenticated_runtime_overclaim")

result = {
    "part": 34,
    "policy_valid": not validate_policy(policy),
    "positive_negative_access_proof": access.get("passed") is True,
    "failure_lab_valid": lab.get("passed") is True,
    "terraform_design_present": not any(e.startswith("terraform_control_missing") for e in errors),
    "ci_gate_present": "ci_governance_gate_missing" not in errors,
    "sanitized_identifiers": access.get("sanitized_identifiers") is True,
    "authenticated_aws_enforcement": policy.get("authenticated_aws_enforcement"),
    "persistent_resources_created": policy.get("persistent_resources_created"),
    "errors": errors,
    "passed": not errors,
}
EVIDENCE.mkdir(parents=True, exist_ok=True)
(EVIDENCE / "policy_validation.json").write_text(
    json.dumps(result, indent=2), encoding="utf-8"
)
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 1)
