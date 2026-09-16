from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class RetrievalDecision:
    status: str
    reason: str
    principal: str
    environment: str
    secret_name: str
    version_stage: str
    version_id: str | None
    allowed: bool
    refresh_required: bool = False


def load_policy(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def expected_secret_name(policy: dict, environment: str) -> str | None:
    return policy["secrets"]["environment_names"].get(environment)


def validate_policy(policy: dict) -> list[str]:
    errors: list[str] = []
    if policy.get("part") != 35:
        errors.append("part_mismatch")
    kms = policy.get("kms", {})
    secrets = policy.get("secrets", {})
    if not kms.get("customer_managed_key"):
        errors.append("customer_managed_key_required")
    if kms.get("key_owner") in set(kms.get("key_users", [])):
        errors.append("key_admin_must_be_separate_from_key_user")
    if kms.get("enable_key_rotation") is not True:
        errors.append("kms_rotation_required")
    if int(kms.get("rotation_period_days", 0)) <= 0:
        errors.append("kms_rotation_period_invalid")
    if secrets.get("owner") == secrets.get("runtime_reader"):
        errors.append("secret_owner_must_be_separate_from_runtime_reader")
    if secrets.get("retrieval_stage") != "AWSCURRENT":
        errors.append("runtime_must_read_awscurrent")
    if policy.get("audit", {}).get("record_secret_values") is not False:
        errors.append("audit_must_not_record_secret_values")
    return errors

def authorize_retrieval(
    policy: dict,
    *,
    principal: str,
    environment: str,
    requested_secret_name: str,
    requested_version_stage: str,
    cached_version_id: str | None,
    current_version_id: str,
    secret_read_allowed: bool,
    kms_grant_present: bool,
    encryption_context_matches: bool,
) -> RetrievalDecision:
    expected = expected_secret_name(policy, environment)
    if expected is None or requested_secret_name != expected:
        return RetrievalDecision("DENY", "WRONG_ENVIRONMENT_SECRET", principal, environment, requested_secret_name, requested_version_stage, None, False)
    if principal != policy["secrets"]["runtime_reader"] or not secret_read_allowed:
        return RetrievalDecision("DENY", "SECRET_READ_DENIED", principal, environment, requested_secret_name, requested_version_stage, None, False)
    if requested_version_stage != policy["secrets"]["retrieval_stage"]:
        return RetrievalDecision("DENY", "NONCURRENT_STAGE_BLOCKED", principal, environment, requested_secret_name, requested_version_stage, None, False)
    if not kms_grant_present:
        return RetrievalDecision("DENY", "KMS_DECRYPT_MISSING_GRANT", principal, environment, requested_secret_name, requested_version_stage, None, False)
    if not encryption_context_matches:
        return RetrievalDecision("DENY", "KMS_ENCRYPTION_CONTEXT_MISMATCH", principal, environment, requested_secret_name, requested_version_stage, None, False)
    if cached_version_id and cached_version_id != current_version_id:
        return RetrievalDecision("RETRY", "ROTATION_REFRESH_REQUIRED", principal, environment, requested_secret_name, requested_version_stage, current_version_id, False, True)
    return RetrievalDecision("ALLOW", "CURRENT_SECRET_VERSION_AUTHORIZED", principal, environment, requested_secret_name, requested_version_stage, current_version_id, True)


def retrieval_with_rotation_refresh(policy: dict, **request) -> list[RetrievalDecision]:
    first = authorize_retrieval(policy, **request)
    if not first.refresh_required:
        return [first]
    retry = dict(request)
    retry["cached_version_id"] = request["current_version_id"]
    return [first, authorize_retrieval(policy, **retry)]

def audit_event(decision: RetrievalDecision) -> dict:
    event = asdict(decision)
    event.pop("allowed", None)
    event.pop("refresh_required", None)
    return event


def application_retrieval_pattern(policy: dict, environment: str) -> dict:
    return {
        "environment": environment,
        "secret_name": expected_secret_name(policy, environment),
        "version_stage": policy["secrets"]["retrieval_stage"],
        "cache_ttl_seconds": policy["secrets"]["cache_ttl_seconds"],
        "required_permissions": ["secretsmanager:GetSecretValue", "kms:Decrypt"],
        "rotation_behavior": policy["rotation"]["stale_cache_policy"],
        "secret_value_in_logs": False,
    }


def build_audit_report(policy: dict, decisions: list[RetrievalDecision]) -> dict:
    events = [audit_event(item) for item in decisions]
    return {
        "part": 35,
        "events": events,
        "allow_count": sum(item.status == "ALLOW" for item in decisions),
        "deny_count": sum(item.status == "DENY" for item in decisions),
        "retry_count": sum(item.status == "RETRY" for item in decisions),
        "secret_values_recorded": False,
        "long_lived_credentials_recorded": False,
        "passed": all("secret_value" not in event for event in events),
    }
