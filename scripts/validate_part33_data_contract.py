from __future__ import annotations

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "part-33"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

policy = read_json(ROOT / "config" / "data_contract_release.json")
pr_checks = read_json(EVIDENCE / "pr_contract_checks.json")
failure_lab = read_json(EVIDENCE / "failure_lab.json")
ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
doc = (ROOT / "docs" / "part-33" / "DATA_CONTRACT_CICD_BREAKING_CHANGE_PREVENTION.md").read_text(encoding="utf-8-sig")
release_dir = ROOT / "contracts" / "order_event" / "releases"
errors: list[str] = []

for name in ("v1.json", "v2.json", "candidate_v3_compatible.json"):
    if not (release_dir / name).exists():
        errors.append(f"versioned_contract_missing:{name}")
if policy.get("compatibility_mode") != "BACKWARD_ALL":
    errors.append("compatibility_mode_not_backward_all")
if int(policy.get("minimum_deprecation_days", 0)) < 30:
    errors.append("deprecation_window_policy_too_short")
if policy.get("breaking_change_policy") != "BLOCK_PR":
    errors.append("breaking_change_policy_not_block_pr")
if not pr_checks.get("passed"):
    errors.append("pr_contract_checks_not_passed")
if pr_checks.get("results", {}).get("compatible_v3", {}).get("status") != "PASS":
    errors.append("compatible_candidate_not_passed")
for key in ("required_field_removal", "incompatible_type_change", "semantic_state_collapse", "undocumented_producer_change"):
    if pr_checks.get("results", {}).get(key, {}).get("status") != "BLOCK":
        errors.append(f"breaking_case_not_blocked:{key}")
if not failure_lab.get("passed"):
    errors.append("failure_lab_not_passed")
if "data-contract-release-policy:" not in ci:
    errors.append("ci_contract_gate_missing")
if "semantic-state" not in doc.lower() or "deprecation" not in doc.lower():
    errors.append("documentation_incomplete")
if policy.get("persistent_resources_created") is not False:
    errors.append("persistent_resource_boundary_invalid")
if not str(policy.get("aws_runtime_status", "")).startswith("NOT_REQUIRED"):
    errors.append("aws_runtime_boundary_invalid")

result = {
    "part": 33,
    "versioned_contracts_present": not any(e.startswith("versioned_contract_missing") for e in errors),
    "compatibility_gate_valid": "compatibility_mode_not_backward_all" not in errors,
    "ownership_and_semantic_policy_valid": policy.get("consumer_owner_required") is True and policy.get("semantic_state_policy") == "DISTINCT_STATES_MUST_NOT_COLLAPSE",
    "deprecation_window_valid": "deprecation_window_policy_too_short" not in errors,
    "pr_style_checks_valid": not any("pr_contract" in e or "breaking_case" in e or "compatible_candidate" in e for e in errors),
    "failure_lab_valid": "failure_lab_not_passed" not in errors,
    "ci_contract_gate_present": "ci_contract_gate_missing" not in errors,
    "persistent_resources_created": policy.get("persistent_resources_created"),
    "errors": errors,
    "passed": not errors,
}
EVIDENCE.mkdir(parents=True, exist_ok=True)
(EVIDENCE / "policy_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 1)
