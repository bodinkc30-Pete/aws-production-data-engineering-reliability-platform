from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.iac.oidc_governance import (
    can_promote,
    expected_subject,
    load_contract,
    validate_permission_policy,
    validate_trust_policy,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = load_contract(ROOT / "config" / "oidc_boundaries.json")
PROVIDER = "arn:aws:iam::ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"


def trust_without_sub() -> dict:
    return {"Statement": [{
        "Action": "sts:AssumeRoleWithWebIdentity",
        "Principal": {"Federated": PROVIDER},
        "Condition": {"StringEquals": {
            "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        }},
    }]}


def main() -> int:
    expected = expected_subject(CONTRACT, "dev")
    missing_sub = validate_trust_policy(trust_without_sub(), expected, PROVIDER)
    excessive = validate_permission_policy({"Statement": [{"Action": "iam:*", "Resource": "*"}]}, "dev")
    report = {
        "part": 16,
        "runtime": "deterministic_simulation",
        "unauthorized_dev_to_prod_blocked": not can_promote(CONTRACT, "dev", "prod"),
        "missing_trust_condition_detected": "subject_condition_missing_or_invalid" in missing_sub,
        "excessive_action_scope_detected": "wildcard_action_forbidden" in excessive,
        "excessive_resource_scope_detected": "wildcard_resource_forbidden" in excessive,
        "long_lived_aws_keys_allowed": CONTRACT["long_lived_aws_keys_allowed"],
    }
    report["passed"] = all([
        report["unauthorized_dev_to_prod_blocked"],
        report["missing_trust_condition_detected"],
        report["excessive_action_scope_detected"],
        report["excessive_resource_scope_detected"],
        report["long_lived_aws_keys_allowed"] is False,
    ])
    out = ROOT / "evidence" / "part-16" / "failure_lab.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
