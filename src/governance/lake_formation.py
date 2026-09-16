from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable
import json
import re


@dataclass(frozen=True)
class AccessDecision:
    status: str
    reason: str
    principal: str
    resource: str
    action: str
    column: str | None = None
    grant_type: str | None = None

    @property
    def allowed(self) -> bool:
        return self.status == "ALLOW"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self) | {"allowed": self.allowed}


def load_policy(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))

def sanitize_identifier(value: str) -> str:
    if value.startswith("arn:aws:"):
        return "arn:aws:<redacted>"
    if re.fullmatch(r"\d{12}", value):
        return "<redacted-account>"
    return value


def _matches_expression(tags: dict[str, str], expression: dict[str, list[str]]) -> bool:
    return all(tags.get(key) in allowed for key, allowed in expression.items())


def _grant_schema_is_current(grant: dict[str, Any], resource: dict[str, Any]) -> bool:
    expected = grant.get("schema_version")
    return expected is None or int(expected) == int(resource["schema_version"])


def _named_grant_matches(grant: dict[str, Any], resource_name: str) -> bool:
    return grant.get("resource") == resource_name


def _tag_grant_matches(grant: dict[str, Any], resource: dict[str, Any]) -> bool:
    return grant.get("grant_type") == "LF_TAG_POLICY" and _matches_expression(
        resource.get("lf_tags", {}), grant.get("expression", {})
    )

def authorize(
    policy: dict[str, Any],
    principal: str,
    resource_name: str,
    action: str,
    column: str | None = None,
) -> AccessDecision:
    resources = policy.get("resources", {})
    resource = resources.get(resource_name)
    if resource is None:
        return AccessDecision("DENY", "UNKNOWN_RESOURCE", principal, resource_name, action, column)
    if column is not None and column not in resource.get("columns", []):
        return AccessDecision("DENY", "UNKNOWN_COLUMN", principal, resource_name, action, column)
    if principal in set(policy.get("data_lake_administrators", [])):
        return AccessDecision("ALLOW", "DATA_LAKE_ADMIN_IMPLICIT", principal, resource_name, action, column, "ADMIN")

    stale_match = False
    column_denied = False
    for grant in policy.get("grants", []):
        if grant.get("principal") != principal:
            continue
        exact = _named_grant_matches(grant, resource_name)
        tagged = _tag_grant_matches(grant, resource)
        if not exact and not tagged:
            continue
        if action not in grant.get("permissions", []):
            continue
        if exact and not _grant_schema_is_current(grant, resource):
            stale_match = True
            continue
        columns = grant.get("columns")
        if column is not None and columns is not None and column not in columns:
            column_denied = True
            continue
        return AccessDecision("ALLOW", "MATCHING_GOVERNANCE_GRANT", principal, resource_name, action, column, grant.get("grant_type"))

    reason = "STALE_GRANT_AFTER_SCHEMA_CHANGE" if stale_match else "COLUMN_NOT_GRANTED" if column_denied else "NO_MATCHING_GRANT"
    return AccessDecision("DENY", reason, principal, resource_name, action, column)

def validate_policy(policy: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    admins = set(policy.get("data_lake_administrators", []))
    if not admins:
        errors.append("data_lake_admin_missing")
    grant_principals = {g.get("principal") for g in policy.get("grants", [])}
    if admins & grant_principals:
        errors.append("admin_used_as_consumer_principal")
    required_precondition = "REMOVE_IAM_ALLOWED_PRINCIPALS_FROM_GOVERNED_RESOURCES"
    if required_precondition not in policy.get("activation_preconditions", []):
        errors.append("iam_allowed_principals_precondition_missing")

    tag_catalog = policy.get("lf_tags", {})
    for name, resource in policy.get("resources", {}).items():
        if not resource.get("columns"):
            errors.append(f"resource_columns_missing:{name}")
        for key, value in resource.get("lf_tags", {}).items():
            if value not in tag_catalog.get(key, []):
                errors.append(f"invalid_lf_tag:{name}:{key}={value}")

    for grant in policy.get("grants", []):
        resource_name = grant.get("resource")
        if resource_name:
            resource = policy.get("resources", {}).get(resource_name)
            if resource is None:
                errors.append(f"grant_resource_missing:{resource_name}")
                continue
            unknown = set(grant.get("columns", [])) - set(resource.get("columns", []))
            for column in sorted(unknown):
                errors.append(f"grant_unknown_column:{resource_name}:{column}")
    share = policy.get("sharing", {})
    if share.get("cross_account_engine") != "AWS_RAM_VIA_LAKE_FORMATION":
        errors.append("governed_sharing_engine_invalid")
    if not any(
        g.get("grant_type") == "GOVERNED_SHARE" and g.get("grant_option_required") is True
        for g in policy.get("grants", [])
    ):
        errors.append("governed_share_grant_option_missing")
    return errors


def audit_cases(policy: dict[str, Any], cases: Iterable[dict[str, Any]]) -> dict[str, Any]:
    results = []
    for case in cases:
        decision = authorize(policy, **case)
        item = decision.to_dict()
        item["principal"] = sanitize_identifier(item["principal"])
        results.append(item)
    return {"results": results, "allow_count": sum(x["allowed"] for x in results), "deny_count": sum(not x["allowed"] for x in results)}
