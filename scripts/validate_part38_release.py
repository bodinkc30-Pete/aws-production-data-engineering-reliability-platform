from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence" / "part-38"

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

errors = []
for name in ["e2e_acceptance_v2.json", "failure_lab.json"]:
    path = E / name
    if not path.exists() or not load(path).get("passed"):
        errors.append(f"{name}:missing_or_failed")
ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
for token in ["enterprise-acceptance-v2", "run_part38_enterprise_acceptance.py", "run_part38_failure_lab.py", "validate_part38_release.py"]:
    if token not in ci:
        errors.append(f"ci_missing:{token}")
readme = (ROOT / "README.md").read_text(encoding="utf-8-sig")
for part in range(15, 39):
    if f"Part {part}" not in readme:
        errors.append(f"readme_missing:Part {part}")
policy = load(ROOT / "config" / "enterprise_acceptance_v2.json")
truth = policy["truth_boundary"]
if truth["real_enterprise_production_claim"] or truth["all_phase2_authenticated_aws_runtime_claim"] or truth["exact_aws_bill_claim"] or truth["credit_balance_claim"]:
    errors.append("truth_boundary_overclaim")
report = {
    "part": 38,
    "acceptance_valid": "e2e_acceptance_v2.json:missing_or_failed" not in errors,
    "failure_lab_valid": "failure_lab.json:missing_or_failed" not in errors,
    "ci_gate_present": "enterprise-acceptance-v2" in ci,
    "readme_phase2_coverage": not any(e.startswith("readme_missing") for e in errors),
    "claim_boundary_valid": "truth_boundary_overclaim" not in errors,
    "persistent_resources_created": False,
    "incremental_aws_resource_cost": 0,
    "errors": errors,
    "passed": not errors,
}
E.mkdir(parents=True, exist_ok=True)
(E / "policy_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
