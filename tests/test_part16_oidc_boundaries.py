from pathlib import Path
import json

from src.iac.oidc_governance import (
    can_promote,
    expected_subject,
    validate_contract,
    validate_permission_policy,
    validate_trust_policy,
    validate_workflow_text,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "oidc_boundaries.json").read_text(encoding="utf-8-sig"))
WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
MODULE = (ROOT / "infra" / "terraform" / "modules" / "github_oidc_deploy_role" / "main.tf").read_text(encoding="utf-8-sig")
PROVIDER = "arn:aws:iam::ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"


def trust(sub: str, audience: str = "sts.amazonaws.com") -> dict:
    return {"Statement": [{
        "Action": "sts:AssumeRoleWithWebIdentity",
        "Principal": {"Federated": PROVIDER},
        "Condition": {"StringEquals": {
            "token.actions.githubusercontent.com:aud": audience,
            "token.actions.githubusercontent.com:sub": sub,
        }},
    }]}

def test_contract_is_strict_and_forbids_long_lived_keys():
    assert validate_contract(CONTRACT) == []
    assert CONTRACT["long_lived_aws_keys_allowed"] is False
    assert CONTRACT["max_session_duration_seconds"] == 3600


def test_environment_subjects_are_exact_and_unique():
    subjects = {env: expected_subject(CONTRACT, env) for env in ("dev", "test", "prod")}
    assert len(set(subjects.values())) == 3
    for env, subject in subjects.items():
        assert subject.endswith(f":environment:{env}")
        assert "*" not in subject and "?" not in subject


def test_promotion_path_blocks_unauthorized_transition():
    assert can_promote(CONTRACT, "dev", "test") is True
    assert can_promote(CONTRACT, "test", "prod") is True
    assert can_promote(CONTRACT, "dev", "prod") is False
    assert can_promote(CONTRACT, "prod", "dev") is False


def test_exact_trust_policy_passes():
    sub = expected_subject(CONTRACT, "dev")
    assert validate_trust_policy(trust(sub), sub, PROVIDER) == []

def test_missing_subject_condition_is_rejected():
    policy = trust(expected_subject(CONTRACT, "dev"))
    del policy["Statement"][0]["Condition"]["StringEquals"]["token.actions.githubusercontent.com:sub"]
    errors = validate_trust_policy(policy, expected_subject(CONTRACT, "dev"), PROVIDER)
    assert "subject_condition_missing_or_invalid" in errors


def test_wildcard_subject_is_rejected():
    policy = trust(CONTRACT["repository_subject_prefix"] + ":environment:*")
    errors = validate_trust_policy(policy, expected_subject(CONTRACT, "dev"), PROVIDER)
    assert "subject_condition_missing_or_invalid" in errors
    assert "subject_wildcard_forbidden" in errors


def test_wrong_audience_is_rejected():
    policy = trust(expected_subject(CONTRACT, "dev"), audience="wrong.example")
    errors = validate_trust_policy(policy, expected_subject(CONTRACT, "dev"), PROVIDER)
    assert "audience_condition_missing_or_invalid" in errors


def test_permission_policy_rejects_wildcards_and_cross_environment_scope():
    policy = {"Statement": [{"Action": "s3:*", "Resource": "*"}, {
        "Action": ["s3:GetObject"],
        "Resource": ["arn:aws:s3:::p09-prod-data/*"],
    }]}
    errors = validate_permission_policy(policy, "dev")
    assert "wildcard_action_forbidden" in errors
    assert "wildcard_resource_forbidden" in errors
    assert "cross_environment_resource_forbidden" in errors

def test_environment_scoped_permission_policy_passes():
    policy = {"Statement": [{
        "Action": ["s3:GetObject", "s3:PutObject"],
        "Resource": ["arn:aws:s3:::p09-dev-data/*"],
    }, {
        "Action": ["iam:PassRole"],
        "Resource": ["arn:aws:iam::ACCOUNT_ID:role/p09-dev-glue-role"],
    }]}
    assert validate_permission_policy(policy, "dev") == []


def test_workflow_uses_job_scoped_oidc_and_environment_variables():
    assert validate_workflow_text(WORKFLOW) == []
    prefix = WORKFLOW.split("jobs:", 1)[0]
    assert "id-token: write" not in prefix
    assert "vars.AWS_DEPLOY_ROLE_ARN" in WORKFLOW
    assert "secrets.AWS_DEPLOY_ROLE_ARN" not in WORKFLOW


def test_apply_is_blocked_until_remote_state_is_enabled():
    assert "REMOTE_STATE_ENABLED != 'true'" in WORKFLOW
    assert "Block apply until remote state is explicitly activated" in WORKFLOW
    assert "-auto-approve" not in WORKFLOW


def test_terraform_module_has_exact_trust_and_no_wildcard_permissions():
    assert 'test     = "StringEquals"' in MODULE
    assert 'variable = "token.actions.githubusercontent.com:aud"' in MODULE
    assert 'variable = "token.actions.githubusercontent.com:sub"' in MODULE
    assert 'actions = ["sts:AssumeRoleWithWebIdentity"]' in MODULE
    assert 'resources = ["*"]' not in MODULE
    assert 'actions = ["*"]' not in MODULE
