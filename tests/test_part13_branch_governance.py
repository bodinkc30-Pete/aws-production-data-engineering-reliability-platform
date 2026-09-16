from pathlib import Path

from src.release.branch_governance import REQUIRED_CHECKS, merge_allowed, policy_structure

ROOT = Path(__file__).resolve().parents[1]


def test_part13_policy_structure_passes():
    result = policy_structure(ROOT)
    assert result["passed"] is True


def test_all_required_checks_allow_merge():
    checks = {name: True for name in REQUIRED_CHECKS}
    assert merge_allowed(checks) is True


def test_regression_failure_blocks_merge():
    checks = {name: True for name in REQUIRED_CHECKS}
    checks["regression"] = False
    assert merge_allowed(checks) is False


def test_sensitive_hygiene_failure_blocks_merge():
    checks = {name: True for name in REQUIRED_CHECKS}
    checks["repository-hygiene"] = False
    assert merge_allowed(checks) is False


def test_malformed_iac_failure_blocks_merge():
    checks = {name: True for name in REQUIRED_CHECKS}
    checks["terraform-validate"] = False
    assert merge_allowed(checks) is False
