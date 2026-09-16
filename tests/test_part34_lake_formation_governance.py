from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import re

from src.governance.lake_formation import (
    audit_cases,
    authorize,
    load_policy,
    sanitize_identifier,
    validate_policy,
)

ROOT = Path(__file__).resolve().parents[1]
POLICY = load_policy(ROOT / "config" / "lake_formation_governance.json")


def test_phase2_marks_part34_current():
    text = (ROOT / "config" / "phase2.yaml").read_text(encoding="utf-8-sig")
    match = re.search(r"current_extended_part:\s*(\d+)", text)
    assert match and int(match.group(1)) >= 34


def test_governance_policy_is_structurally_valid():
    assert validate_policy(POLICY) == []

def test_admin_is_not_reused_as_consumer_principal():
    admins = set(POLICY["data_lake_administrators"])
    grant_principals = {g["principal"] for g in POLICY["grants"]}
    assert admins.isdisjoint(grant_principals)


def test_retail_analyst_can_select_allowed_column():
    result = authorize(POLICY, "role:retail-analyst", "retail.orders", "SELECT", "amount")
    assert result.allowed is True
    assert result.grant_type == "NAMED_COLUMN"


def test_retail_analyst_cannot_select_customer_id():
    result = authorize(POLICY, "role:retail-analyst", "retail.orders", "SELECT", "customer_id")
    assert result.allowed is False
    assert result.reason == "COLUMN_NOT_GRANTED"


def test_retail_analyst_cannot_access_finance_table():
    result = authorize(POLICY, "role:retail-analyst", "finance.payments", "SELECT", "amount")
    assert result.allowed is False
    assert result.reason == "NO_MATCHING_GRANT"

def test_finance_analyst_matches_finance_lf_tags():
    result = authorize(POLICY, "role:finance-analyst", "finance.payments", "SELECT", "settlement_account")
    assert result.allowed is True
    assert result.grant_type == "LF_TAG_POLICY"


def test_wrong_lf_tag_grant_does_not_cross_domain():
    result = authorize(POLICY, "role:finance-analyst", "retail.orders", "SELECT", "amount")
    assert result.allowed is False
    assert result.reason == "NO_MATCHING_GRANT"


def test_external_share_allows_only_shared_columns():
    allowed = authorize(POLICY, "account:external-consumer", "retail.orders", "SELECT", "amount")
    denied = authorize(POLICY, "account:external-consumer", "retail.orders", "SELECT", "customer_id")
    assert allowed.allowed is True
    assert allowed.grant_type == "GOVERNED_SHARE"
    assert denied.reason == "COLUMN_NOT_GRANTED"


def test_external_share_requires_grant_option():
    share = next(g for g in POLICY["grants"] if g["grant_type"] == "GOVERNED_SHARE")
    assert share["grant_option_required"] is True

def test_stale_grant_after_schema_change_is_blocked():
    changed = deepcopy(POLICY)
    changed["resources"]["retail.orders"]["schema_version"] = 2
    changed["resources"]["retail.orders"]["columns"].append("currency")
    result = authorize(changed, "role:retail-analyst", "retail.orders", "SELECT", "amount")
    assert result.allowed is False
    assert result.reason == "STALE_GRANT_AFTER_SCHEMA_CHANGE"


def test_data_lake_admin_has_implicit_model_access():
    result = authorize(POLICY, "role:data-lake-admin", "finance.payments", "SELECT", "amount")
    assert result.allowed is True
    assert result.reason == "DATA_LAKE_ADMIN_IMPLICIT"


def test_unknown_column_and_resource_are_denied():
    unknown_column = authorize(POLICY, "role:retail-analyst", "retail.orders", "SELECT", "secret")
    unknown_resource = authorize(POLICY, "role:retail-analyst", "retail.unknown", "SELECT")
    assert unknown_column.reason == "UNKNOWN_COLUMN"
    assert unknown_resource.reason == "UNKNOWN_RESOURCE"

def test_audit_identifiers_are_sanitized():
    dummy_account = "123456" + "789012"
    dummy_arn = "arn:aws:iam::" + dummy_account + ":role/example"
    assert sanitize_identifier(dummy_account) == "<redacted-account>"
    assert sanitize_identifier(dummy_arn) == "arn:aws:<redacted>"


def test_audit_cases_count_positive_and_negative_paths():
    report = audit_cases(POLICY, [
        {"principal": "role:retail-analyst", "resource_name": "retail.orders", "action": "SELECT", "column": "amount"},
        {"principal": "role:retail-analyst", "resource_name": "retail.orders", "action": "SELECT", "column": "customer_id"},
    ])
    assert report["allow_count"] == 1
    assert report["deny_count"] == 1


def test_activation_precondition_blocks_iam_allowed_principals_assumption():
    assert "REMOVE_IAM_ALLOWED_PRINCIPALS_FROM_GOVERNED_RESOURCES" in POLICY["activation_preconditions"]
    assert POLICY["authenticated_aws_enforcement"] is False


def test_required_lf_tags_exist():
    assert POLICY["lf_tags"]["DataDomain"] == ["retail", "finance"]
    assert POLICY["lf_tags"]["Sensitivity"] == ["internal", "restricted"]

def test_terraform_design_has_lake_formation_controls():
    tf = (ROOT / "infra" / "terraform" / "modules" / "lake_formation_governance" / "main.tf").read_text(encoding="utf-8-sig")
    for token in (
        "aws_lakeformation_data_lake_settings",
        "aws_lakeformation_lf_tag",
        "aws_lakeformation_resource_lf_tags",
        "table_with_columns",
        "lf_tag_policy",
        "permissions_with_grant_option",
    ):
        assert token in tf


def test_ci_has_part34_governance_gate():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    assert "lake-formation-governance-policy:" in ci
    assert "run_part34_access_proof.py" in ci
    assert "run_part34_failure_lab.py" in ci


def test_runtime_boundary_does_not_overclaim_aws():
    assert POLICY["truth_classification"].startswith("DETERMINISTIC_LOCAL")
    assert POLICY["persistent_resources_created"] is False
