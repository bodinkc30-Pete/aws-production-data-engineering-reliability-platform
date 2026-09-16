from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.iac.oidc_governance import load_contract, validate_contract, validate_workflow_text

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "config" / "oidc_boundaries.json"
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "ci.yml"
MODULE_PATH = ROOT / "infra" / "terraform" / "modules" / "github_oidc_deploy_role" / "main.tf"


def main() -> int:
    contract = load_contract(CONTRACT_PATH)
    workflow = WORKFLOW_PATH.read_text(encoding="utf-8-sig")
    module = MODULE_PATH.read_text(encoding="utf-8-sig")
    errors = validate_contract(contract) + validate_workflow_text(workflow)
    required_tf = [
        'actions = ["sts:AssumeRoleWithWebIdentity"]',
        'variable = "token.actions.githubusercontent.com:aud"',
        'variable = "token.actions.githubusercontent.com:sub"',
        'max_session_duration = var.max_session_duration_seconds',
    ]
    for token in required_tf:
        if token not in module:
            errors.append(f"terraform_missing:{token}")
    if 'resources = ["*"]' in module or 'actions = ["*"]' in module:
        errors.append("terraform_wildcard_scope_forbidden")
    report = {
        "part": 16,
        "contract_valid": not validate_contract(contract),
        "workflow_valid": not validate_workflow_text(workflow),
        "terraform_module_static_valid": not any(e.startswith("terraform_") for e in errors),
        "github_oidc_runtime_status": contract["github_oidc_runtime_status"],
        "aws_exchange_status": contract["aws_exchange_status"],
        "errors": errors,
        "passed": not errors,
    }
    out = ROOT / "evidence" / "part-16" / "policy_validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
