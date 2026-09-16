from __future__ import annotations

from pathlib import Path
import json


def load_contract(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def expected_subject(contract: dict, environment: str) -> str:
    if environment not in contract["environments"]:
        raise ValueError(f"unknown environment: {environment}")
    return f'{contract["repository_subject_prefix"]}:environment:{environment}'


def can_promote(contract: dict, source: str, target: str) -> bool:
    if target not in contract["environments"]:
        return False
    return source in contract["environments"][target]["promotion_from"]


def validate_session_limit(contract: dict) -> list[str]:
    value = contract.get("max_session_duration_seconds")
    return [] if value == 3600 else ["session_duration_must_be_3600"]


def validate_subject_prefix(contract: dict) -> list[str]:
    prefix = contract.get("repository_subject_prefix", "")
    errors = []
    if contract.get("subject_mode") != "immutable":
        errors.append("subject_mode_not_immutable")
    if prefix.count("@") < 2 or not prefix.startswith("repo:"):
        errors.append("immutable_repository_ids_missing")
    return errors


def validate_trust_policy(policy: dict, expected_sub: str, provider_arn: str) -> list[str]:
    errors: list[str] = []
    statements = policy.get("Statement", [])
    if len(statements) != 1:
        return ["trust_statement_count_invalid"]
    statement = statements[0]
    if statement.get("Action") != "sts:AssumeRoleWithWebIdentity":
        errors.append("assume_action_invalid")
    if statement.get("Principal", {}).get("Federated") != provider_arn:
        errors.append("federated_principal_invalid")
    condition = statement.get("Condition", {}).get("StringEquals", {})
    if condition.get("token.actions.githubusercontent.com:aud") != "sts.amazonaws.com":
        errors.append("audience_condition_missing_or_invalid")
    sub = condition.get("token.actions.githubusercontent.com:sub")
    if sub != expected_sub:
        errors.append("subject_condition_missing_or_invalid")
    if isinstance(sub, str) and ("*" in sub or "?" in sub):
        errors.append("subject_wildcard_forbidden")
    if "StringLike" in statement.get("Condition", {}):
        errors.append("stringlike_not_allowed_for_subject")
    return errors


def validate_permission_policy(policy: dict, environment: str) -> list[str]:
    errors: list[str] = []
    other_envs = {"dev", "test", "prod"} - {environment}
    for statement in policy.get("Statement", []):
        actions = statement.get("Action", [])
        resources = statement.get("Resource", [])
        actions = [actions] if isinstance(actions, str) else actions
        resources = [resources] if isinstance(resources, str) else resources
        if "*" in actions or any(action.endswith(":*") for action in actions):
            errors.append("wildcard_action_forbidden")
        if "*" in resources:
            errors.append("wildcard_resource_forbidden")
        for resource in resources:
            if any(f"p09-{other}-" in resource for other in other_envs):
                errors.append("cross_environment_resource_forbidden")
    return sorted(set(errors))


def validate_workflow_text(text: str) -> list[str]:
    errors: list[str] = []
    required = [
        "id-token: write",
        "vars.AWS_DEPLOY_ROLE_ARN",
        "target_environment",
        "environment: ${{ inputs.target_environment }}",
        "aws-actions/configure-aws-credentials@v6",
        "role-duration-seconds: 3600",
    ]
    for token in required:
        if token not in text:
            errors.append(f"workflow_missing:{token}")
    forbidden = [
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "secrets.AWS_DEPLOY_ROLE_ARN",
    ]
    for token in forbidden:
        if token in text:
            errors.append(f"workflow_forbidden:{token}")
    return errors


def validate_contract(contract: dict) -> list[str]:
    errors = validate_subject_prefix(contract) + validate_session_limit(contract)
    if contract.get("issuer") != "https://token.actions.githubusercontent.com":
        errors.append("issuer_invalid")
    if contract.get("audience") != "sts.amazonaws.com":
        errors.append("audience_invalid")
    if contract.get("long_lived_aws_keys_allowed") is not False:
        errors.append("long_lived_keys_must_be_forbidden")
    return errors
