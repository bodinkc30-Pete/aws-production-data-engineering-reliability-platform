import json
from pathlib import Path

from src.iac.terraform_governance import (
    classify_plan_exit_code,
    recovery_action,
    review_plan,
    validate_state_target,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "terraform_state.json").read_text(encoding="utf-8"))


def test_detailed_exit_code_two_is_drift_or_change():
    assert classify_plan_exit_code(2) == "drift_or_change_detected"
    assert recovery_action(2) == "REVIEW_AND_RECONCILE"


def test_state_mismatch_is_rejected():
    errors = validate_state_target(CONTRACT, "prod", "project-09/dev/terraform.tfstate")
    assert "state_key_environment_mismatch" in errors


def test_valid_environment_state_key_passes():
    assert validate_state_target(CONTRACT, "test", "project-09/test/terraform.tfstate") == []


def test_destructive_delete_is_blocked():
    plan = {
        "resource_changes": [
            {"address": "aws_s3_bucket.example", "change": {"actions": ["delete"]}}
        ]
    }
    review = review_plan(plan)
    assert review["destructive_change_detected"] is True
    assert review["approved_for_automatic_apply"] is False
    assert recovery_action(2, review) == "BLOCK_AND_REVIEW"


def test_replacement_is_treated_as_destructive():
    plan = {
        "resource_changes": [
            {"address": "aws_iam_role.example", "change": {"actions": ["delete", "create"]}}
        ]
    }
    review = review_plan(plan)
    assert review["counts"]["replace"] == 1
    assert "aws_iam_role.example" in review["destructive_resources"]


def test_non_destructive_change_requires_review_not_auto_apply():
    plan = {
        "resource_changes": [
            {"address": "aws_s3_object.marker", "change": {"actions": ["update"]}}
        ]
    }
    review = review_plan(plan)
    assert review["destructive_change_detected"] is False
    assert review["approved_for_automatic_apply"] is False
    assert recovery_action(2, review) == "REVIEW_AND_RECONCILE"
