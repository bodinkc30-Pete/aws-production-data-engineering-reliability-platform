from __future__ import annotations

from pathlib import Path
import json
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
ENGINE_PATH = ROOT / "src" / "recovery" / "backup_restore_dr.py"
POLICY_PATH = ROOT / "config" / "backup_restore_dr.json"


def engine():
    if not ENGINE_PATH.exists():
        pytest.fail("Part 36 recovery engine is not implemented")
    from src.recovery import backup_restore_dr
    return backup_restore_dr


def policy() -> dict:
    if not POLICY_PATH.exists():
        pytest.fail("Part 36 backup/restore policy is not implemented")
    return json.loads(POLICY_PATH.read_text(encoding="utf-8-sig"))


def test_phase2_marks_part36_current_or_later():
    text = (ROOT / "config" / "phase2.yaml").read_text(encoding="utf-8-sig")
    match = re.search(r"current_extended_part:\s*(\d+)", text)
    assert match and int(match.group(1)) >= 36


def test_policy_is_structurally_valid():
    mod = engine()
    assert mod.validate_policy(policy()) == []


def test_recovery_objectives_are_explicit_and_bounded():
    p = policy()
    assert p["objectives"]["rpo_minutes"] == 60
    assert p["objectives"]["rto_minutes"] == 120


def test_backup_inventory_covers_critical_assets():
    mod = engine()
    assets = {item["asset"] for item in mod.backup_inventory(policy())}
    assert {
        "s3_data",
        "catalog_metadata",
        "terraform_state",
        "pipeline_configuration",
    }.issubset(assets)


def test_restore_sequence_protects_truth_before_resume():
    mod = engine()
    steps = mod.restore_sequence(policy())
    assert steps.index("FREEZE_WRITES") < steps.index("RESTORE_DATA")
    assert steps.index("RESTORE_METADATA") < steps.index("RECONCILE")
    assert steps[-1] == "RESUME_WRITES"


def test_deleted_object_recovers_from_valid_backup():
    mod = engine()
    result = mod.simulate_restore(policy(), incident="DELETED_OBJECT")
    assert result.recovered is True
    assert result.reconciliation_passed is True
    assert result.status == "RECOVERED"


def test_corrupted_state_requires_control_state_backup():
    mod = engine()
    result = mod.simulate_restore(
        policy(),
        incident="CORRUPTED_STATE",
        metadata_backup_available=False,
    )
    assert result.recovered is False
    assert result.reason == "CONTROL_STATE_BACKUP_MISSING"


def test_primary_path_unavailable_uses_recovery_region():
    mod = engine()
    result = mod.simulate_restore(
        policy(),
        incident="PRIMARY_PATH_UNAVAILABLE",
        primary_available=False,
        recovery_region_available=True,
    )
    assert result.recovered is True
    assert result.recovery_region_used is True
    assert result.status == "RECOVERED"


def test_primary_path_unavailable_blocks_without_recovery_region():
    mod = engine()
    result = mod.simulate_restore(
        policy(),
        incident="PRIMARY_PATH_UNAVAILABLE",
        primary_available=False,
        recovery_region_available=False,
    )
    assert result.recovered is False
    assert result.reason == "RECOVERY_REGION_UNAVAILABLE"


def test_incomplete_restore_is_blocked_by_reconciliation():
    mod = engine()
    result = mod.simulate_restore(
        policy(),
        incident="INCOMPLETE_RESTORE",
        expected_rows=100,
        restored_rows=98,
        checksum_match=False,
    )
    assert result.recovered is False
    assert result.reconciliation_passed is False
    assert result.reason == "RESTORE_RECONCILIATION_FAILED"


def test_backup_older_than_rpo_is_rejected():
    mod = engine()
    result = mod.simulate_restore(
        policy(),
        incident="DELETED_TABLE",
        backup_age_minutes=61,
    )
    assert result.recovered is False
    assert result.rpo_met is False
    assert result.reason == "RPO_VIOLATION"


def test_restore_after_rto_is_recovered_but_slo_breached():
    mod = engine()
    result = mod.simulate_restore(
        policy(),
        incident="DELETED_TABLE",
        elapsed_minutes=121,
    )
    assert result.recovered is True
    assert result.rto_met is False
    assert result.status == "RECOVERED_SLO_BREACH"


def test_reconciliation_report_is_truth_preserving():
    mod = engine()
    report = mod.reconcile_restore(100, 100, True, True)
    assert report == {
        "row_count_match": True,
        "checksum_match": True,
        "metadata_match": True,
        "passed": True,
    }


def test_part36_scripts_exist():
    for name in (
        "run_part36_restore_drill.py",
        "run_part36_failure_lab.py",
        "validate_part36_backup_restore_dr.py",
    ):
        assert (ROOT / "scripts" / name).exists()


def test_terraform_design_has_backup_and_versioning_controls():
    tf = ROOT / "infra" / "terraform" / "modules" / "backup_restore_dr" / "main.tf"
    assert tf.exists()
    text = tf.read_text(encoding="utf-8-sig")
    for token in (
        "aws_s3_bucket_versioning",
        "aws_backup_vault",
        "aws_backup_plan",
        "aws_backup_selection",
    ):
        assert token in text


def test_ci_has_part36_backup_restore_gate():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    assert "backup-restore-dr-policy:" in ci
    assert "run_part36_restore_drill.py" in ci
    assert "run_part36_failure_lab.py" in ci
    assert "validate_part36_backup_restore_dr.py" in ci


def test_runtime_boundary_does_not_overclaim_aws():
    p = policy()
    assert p["authenticated_aws_runtime"] is False
    assert p["persistent_resources_created"] is False
    assert p["incremental_aws_resource_cost"] == 0


def test_regional_strategy_is_explicit():
    p = policy()
    strategy = p["regional_strategy"]
    assert strategy["primary_region"] == "ap-southeast-1"
    assert strategy["recovery_region"] == "ap-southeast-2"
    assert strategy["manual_promotion"] is True


def test_verification_requires_data_and_metadata_truth():
    p = policy()
    verification = p["verification"]
    assert verification["require_row_count_match"] is True
    assert verification["require_checksum_match"] is True
    assert verification["require_metadata_match"] is True
