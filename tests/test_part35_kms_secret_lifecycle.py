from __future__ import annotations

from pathlib import Path
import json
import re

from src.security.kms_secret_lifecycle import (
    application_retrieval_pattern,
    authorize_retrieval,
    build_audit_report,
    load_policy,
    retrieval_with_rotation_refresh,
    validate_policy,
)

ROOT = Path(__file__).resolve().parents[1]
POLICY = load_policy(ROOT / "config" / "kms_secret_lifecycle.json")


def request(**overrides):
    data = {
        "principal": "role:app-runtime",
        "environment": "dev",
        "requested_secret_name": "p09/dev/app/runtime",
        "requested_version_stage": "AWSCURRENT",
        "cached_version_id": "v2",
        "current_version_id": "v2",
        "secret_read_allowed": True,
        "kms_grant_present": True,
        "encryption_context_matches": True,
    }
    data.update(overrides)
    return authorize_retrieval(POLICY, **data)


def test_phase2_marks_part35_current():
    text = (ROOT / "config" / "phase2.yaml").read_text(encoding="utf-8-sig")
    match = re.search(r"current_extended_part:\s*(\d+)", text)
    assert match and int(match.group(1)) >= 35


def test_policy_is_structurally_valid():
    assert validate_policy(POLICY) == []


def test_key_admin_is_separate_from_runtime_user():
    assert POLICY["kms"]["key_owner"] not in POLICY["kms"]["key_users"]


def test_secret_owner_is_separate_from_runtime_reader():
    assert POLICY["secrets"]["owner"] != POLICY["secrets"]["runtime_reader"]


def test_happy_path_reads_current_environment_secret():
    result = request()
    assert result.allowed is True
    assert result.status == "ALLOW"
    assert result.reason == "CURRENT_SECRET_VERSION_AUTHORIZED"


def test_denied_secret_read_is_blocked():
    result = request(secret_read_allowed=False)
    assert result.allowed is False
    assert result.reason == "SECRET_READ_DENIED"


def test_missing_kms_grant_blocks_decrypt():
    result = request(kms_grant_present=False)
    assert result.allowed is False
    assert result.reason == "KMS_DECRYPT_MISSING_GRANT"


def test_wrong_encryption_context_blocks_decrypt():
    result = request(encryption_context_matches=False)
    assert result.allowed is False
    assert result.reason == "KMS_ENCRYPTION_CONTEXT_MISMATCH"


def test_wrong_environment_secret_is_blocked():
    result = request(requested_secret_name="p09/prod/app/runtime")
    assert result.allowed is False
    assert result.reason == "WRONG_ENVIRONMENT_SECRET"


def test_noncurrent_stage_is_blocked():
    result = request(requested_version_stage="AWSPREVIOUS")
    assert result.allowed is False
    assert result.reason == "NONCURRENT_STAGE_BLOCKED"


def test_rotated_secret_requires_refresh_then_allows_current():
    attempts = retrieval_with_rotation_refresh(
        POLICY,
        principal="role:app-runtime",
        environment="dev",
        requested_secret_name="p09/dev/app/runtime",
        requested_version_stage="AWSCURRENT",
        cached_version_id="v1",
        current_version_id="v2",
        secret_read_allowed=True,
        kms_grant_present=True,
        encryption_context_matches=True,
    )
    assert [a.status for a in attempts] == ["RETRY", "ALLOW"]
    assert attempts[0].reason == "ROTATION_REFRESH_REQUIRED"
    assert attempts[1].version_id == "v2"


def test_application_retrieval_pattern_requires_both_permissions():
    pattern = application_retrieval_pattern(POLICY, "prod")
    assert pattern["required_permissions"] == ["secretsmanager:GetSecretValue", "kms:Decrypt"]
    assert pattern["secret_name"] == "p09/prod/app/runtime"


def test_audit_report_never_contains_secret_values():
    report = build_audit_report(POLICY, [request(), request(secret_read_allowed=False)])
    assert report["secret_values_recorded"] is False
    assert report["long_lived_credentials_recorded"] is False
    assert report["passed"] is True
    assert all("secret_value" not in event for event in report["events"])


def test_rotation_policy_uses_current_previous_pending_stages():
    assert POLICY["rotation"]["stages"] == ["AWSCURRENT", "AWSPREVIOUS", "AWSPENDING"]
    assert POLICY["rotation"]["stale_cache_policy"] == "REFRESH_AWSCURRENT_AND_RETRY_ONCE"


def test_kms_rotation_is_enabled_and_bounded():
    assert POLICY["kms"]["enable_key_rotation"] is True
    assert POLICY["kms"]["rotation_period_days"] == 90
    assert POLICY["secrets"]["rotation_days"] == 30


def test_terraform_design_has_customer_managed_key_and_grant():
    tf = (ROOT / "infra" / "terraform" / "modules" / "kms_secret_lifecycle" / "main.tf").read_text(encoding="utf-8-sig")
    for token in (
        "aws_kms_key",
        "enable_key_rotation",
        "aws_kms_grant",
        "encryption_context_subset",
        "aws_secretsmanager_secret",
        "aws_secretsmanager_secret_rotation",
        "secretsmanager:GetSecretValue",
        "kms:ViaService",
    ):
        assert token in tf


def test_terraform_never_creates_secret_value_resource():
    tf = (ROOT / "infra" / "terraform" / "modules" / "kms_secret_lifecycle" / "main.tf").read_text(encoding="utf-8-sig")
    assert "aws_secretsmanager_secret_version" not in tf
    assert "secret_string" not in tf.lower()


def test_ci_has_part35_security_lifecycle_gate():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    assert "kms-secret-lifecycle-policy:" in ci
    assert "run_part35_failure_lab.py" in ci
    assert "run_part35_retrieval_proof.py" in ci


def test_runtime_boundary_does_not_overclaim_aws():
    assert POLICY["authenticated_aws_runtime"] is False
    assert POLICY["persistent_resources_created"] is False
    assert POLICY["incremental_aws_resource_cost"] == 0
