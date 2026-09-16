from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class RestoreResult:
    status: str
    reason: str
    incident: str
    recovered: bool
    reconciliation_passed: bool
    recovery_region_used: bool
    rpo_met: bool
    rto_met: bool
    backup_age_minutes: int
    elapsed_minutes: int


def load_policy(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def backup_inventory(policy: dict) -> list[dict]:
    return sorted(
        policy.get("backup_inventory", []),
        key=lambda item: int(item.get("recovery_order", 999)),
    )


def restore_sequence(policy: dict) -> list[str]:
    return list(policy.get("restore_sequence", []))


def validate_policy(policy: dict) -> list[str]:
    errors: list[str] = []
    if policy.get("part") != 36:
        errors.append("part_mismatch")
    objectives = policy.get("objectives", {})
    if int(objectives.get("rpo_minutes", 0)) <= 0:
        errors.append("rpo_invalid")
    if int(objectives.get("rto_minutes", 0)) <= 0:
        errors.append("rto_invalid")

    required_assets = {
        "s3_data",
        "catalog_metadata",
        "terraform_state",
        "pipeline_configuration",
    }
    assets = {item.get("asset") for item in backup_inventory(policy)}
    if not required_assets.issubset(assets):
        errors.append("backup_inventory_incomplete")

    steps = restore_sequence(policy)
    required_steps = {
        "FREEZE_WRITES",
        "RESTORE_CONTROL_STATE",
        "RESTORE_METADATA",
        "RESTORE_DATA",
        "RECONCILE",
        "RESUME_WRITES",
    }
    if not required_steps.issubset(set(steps)):
        errors.append("restore_sequence_incomplete")

    regional = policy.get("regional_strategy", {})
    if not regional.get("primary_region") or not regional.get("recovery_region"):
        errors.append("regional_strategy_missing")
    if regional.get("primary_region") == regional.get("recovery_region"):
        errors.append("recovery_region_must_differ")

    verification = policy.get("verification", {})
    for key in (
        "require_row_count_match",
        "require_checksum_match",
        "require_metadata_match",
        "resume_only_after_reconciliation",
    ):
        if verification.get(key) is not True:
            errors.append(f"verification_{key}_required")

    if policy.get("authenticated_aws_runtime") is not False:
        errors.append("aws_runtime_truth_boundary_invalid")
    if policy.get("persistent_resources_created") is not False:
        errors.append("persistent_resource_truth_boundary_invalid")
    return errors


def reconcile_restore(
    expected_rows: int,
    restored_rows: int,
    checksum_match: bool,
    metadata_match: bool,
) -> dict:
    row_count_match = expected_rows == restored_rows
    passed = row_count_match and checksum_match and metadata_match
    return {
        "row_count_match": row_count_match,
        "checksum_match": bool(checksum_match),
        "metadata_match": bool(metadata_match),
        "passed": passed,
    }


def _blocked_result(
    *,
    incident: str,
    reason: str,
    rpo_met: bool,
    rto_met: bool,
    backup_age_minutes: int,
    elapsed_minutes: int,
    recovery_region_used: bool = False,
    reconciliation_passed: bool = False,
) -> RestoreResult:
    return RestoreResult(
        status="BLOCKED",
        reason=reason,
        incident=incident,
        recovered=False,
        reconciliation_passed=reconciliation_passed,
        recovery_region_used=recovery_region_used,
        rpo_met=rpo_met,
        rto_met=rto_met,
        backup_age_minutes=backup_age_minutes,
        elapsed_minutes=elapsed_minutes,
    )


def simulate_restore(
    policy: dict,
    *,
    incident: str,
    backup_available: bool = True,
    backup_age_minutes: int = 15,
    expected_rows: int = 100,
    restored_rows: int = 100,
    checksum_match: bool = True,
    metadata_match: bool = True,
    primary_available: bool = True,
    metadata_backup_available: bool = True,
    recovery_region_available: bool = True,
    elapsed_minutes: int = 30,
) -> RestoreResult:
    objectives = policy["objectives"]
    rpo_met = backup_age_minutes <= int(objectives["rpo_minutes"])
    rto_met = elapsed_minutes <= int(objectives["rto_minutes"])

    if not backup_available:
        return _blocked_result(
            incident=incident,
            reason="NO_VALID_BACKUP",
            rpo_met=rpo_met,
            rto_met=rto_met,
            backup_age_minutes=backup_age_minutes,
            elapsed_minutes=elapsed_minutes,
        )
    if not rpo_met:
        return _blocked_result(
            incident=incident,
            reason="RPO_VIOLATION",
            rpo_met=False,
            rto_met=rto_met,
            backup_age_minutes=backup_age_minutes,
            elapsed_minutes=elapsed_minutes,
        )
    if incident == "CORRUPTED_STATE" and not metadata_backup_available:
        return _blocked_result(
            incident=incident,
            reason="CONTROL_STATE_BACKUP_MISSING",
            rpo_met=rpo_met,
            rto_met=rto_met,
            backup_age_minutes=backup_age_minutes,
            elapsed_minutes=elapsed_minutes,
        )

    recovery_region_used = False
    if incident == "PRIMARY_PATH_UNAVAILABLE" or not primary_available:
        regional = policy["regional_strategy"]
        if not regional.get("failover_allowed") or not recovery_region_available:
            return _blocked_result(
                incident=incident,
                reason="RECOVERY_REGION_UNAVAILABLE",
                rpo_met=rpo_met,
                rto_met=rto_met,
                backup_age_minutes=backup_age_minutes,
                elapsed_minutes=elapsed_minutes,
            )
        recovery_region_used = True

    reconciliation = reconcile_restore(
        expected_rows,
        restored_rows,
        checksum_match,
        metadata_match,
    )
    if not reconciliation["passed"]:
        return _blocked_result(
            incident=incident,
            reason="RESTORE_RECONCILIATION_FAILED",
            rpo_met=rpo_met,
            rto_met=rto_met,
            backup_age_minutes=backup_age_minutes,
            elapsed_minutes=elapsed_minutes,
            recovery_region_used=recovery_region_used,
        )

    status = "RECOVERED" if rto_met else "RECOVERED_SLO_BREACH"
    reason = "RESTORE_VERIFIED" if rto_met else "RTO_EXCEEDED"
    return RestoreResult(
        status=status,
        reason=reason,
        incident=incident,
        recovered=True,
        reconciliation_passed=True,
        recovery_region_used=recovery_region_used,
        rpo_met=rpo_met,
        rto_met=rto_met,
        backup_age_minutes=backup_age_minutes,
        elapsed_minutes=elapsed_minutes,
    )


def result_record(result: RestoreResult) -> dict:
    return asdict(result)
