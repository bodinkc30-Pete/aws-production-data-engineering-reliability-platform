
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Iterable


@dataclass(frozen=True)
class ReplayRequest:
    replay_id: str
    start_date: str
    end_date: str
    keys: tuple[str, ...] = ()
    expected_checkpoint: int | None = None
    checkpoint_override: int | None = None


def _day(value: str) -> date:
    return date.fromisoformat(value[:10])


def validate_request(request: ReplayRequest, *, max_replay_days: int = 31) -> list[str]:
    errors: list[str] = []
    if not request.replay_id.strip():
        errors.append("replay_id_required")
    try:
        start = _day(request.start_date)
        end = _day(request.end_date)
    except ValueError:
        return errors + ["invalid_date"]
    if start > end:
        errors.append("wrong_date_range")
    elif (end - start).days + 1 > max_replay_days:
        errors.append("replay_window_too_large")
    if len(set(request.keys)) != len(request.keys):
        errors.append("duplicate_scope_key")
    if request.checkpoint_override is not None and request.checkpoint_override < 0:
        errors.append("invalid_checkpoint_override")
    return errors


def scopes_overlap(a: ReplayRequest, b: ReplayRequest) -> bool:
    date_overlap = not (_day(a.end_date) < _day(b.start_date) or _day(b.end_date) < _day(a.start_date))
    if not date_overlap:
        return False
    if not a.keys or not b.keys:
        return True
    return bool(set(a.keys) & set(b.keys))


def active_overlap(request: ReplayRequest, audit_ledger: Iterable[dict[str, Any]]) -> str | None:
    for entry in audit_ledger:
        if entry.get("status") not in {"STARTED", "RUNNING"}:
            continue
        other = ReplayRequest(
            replay_id=entry["replay_id"],
            start_date=entry["start_date"],
            end_date=entry["end_date"],
            keys=tuple(entry.get("keys", [])),
        )
        if scopes_overlap(request, other):
            return entry["replay_id"]
    return None


def filter_scope(records: Iterable[dict[str, Any]], request: ReplayRequest) -> list[dict[str, Any]]:
    start, end = _day(request.start_date), _day(request.end_date)
    keys = set(request.keys)
    selected = []
    for row in records:
        row_day = _day(str(row["event_date"]))
        if start <= row_day <= end and (not keys or str(row["business_key"]) in keys):
            selected.append(deepcopy(row))
    return selected


def initial_state(
    target_rows: dict[str, dict[str, Any]] | None = None,
    *,
    checkpoint: int = 0,
    audit_ledger: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "target_rows": deepcopy(target_rows or {}),
        "checkpoint": checkpoint,
        "audit_ledger": deepcopy(audit_ledger or []),
    }


def reconcile_exact(
    expected_rows: dict[str, dict[str, Any]],
    actual_rows: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    expected_keys, actual_keys = set(expected_rows), set(actual_rows)
    missing = sorted(expected_keys - actual_keys)
    extra = sorted(actual_keys - expected_keys)
    mismatched = sorted(
        key for key in expected_keys & actual_keys if expected_rows[key] != actual_rows[key]
    )

    def amount(rows: dict[str, dict[str, Any]]) -> Decimal:
        return sum((Decimal(str(row.get("amount", 0))) for row in rows.values()), Decimal("0"))

    expected_amount, actual_amount = amount(expected_rows), amount(actual_rows)
    report = {
        "expected_row_count": len(expected_rows),
        "actual_row_count": len(actual_rows),
        "missing_keys": missing,
        "extra_keys": extra,
        "mismatched_rows": mismatched,
        "expected_amount": str(expected_amount),
        "actual_amount": str(actual_amount),
    }
    report["passed"] = not any(
        [missing, extra, mismatched, expected_amount != actual_amount]
    )
    return report


def _audit_entry(request: ReplayRequest, status: str, **extra: Any) -> dict[str, Any]:
    return {
        "replay_id": request.replay_id,
        "start_date": request.start_date,
        "end_date": request.end_date,
        "keys": list(request.keys),
        "status": status,
        **extra,
    }


def run_replay(
    source_records: list[dict[str, Any]],
    state: dict[str, Any],
    request: ReplayRequest,
    *,
    fail_after: int | None = None,
    max_replay_days: int = 31,
) -> dict[str, Any]:
    errors = validate_request(request, max_replay_days=max_replay_days)
    if errors:
        return {"status": "REJECTED", "reason": errors, "state": deepcopy(state)}

    overlap_id = active_overlap(request, state["audit_ledger"])
    if overlap_id:
        return {
            "status": "REJECTED",
            "reason": ["overlapping_replay", overlap_id],
            "state": deepcopy(state),
        }

    current_checkpoint = int(state["checkpoint"])
    if (
        request.expected_checkpoint is not None
        and request.expected_checkpoint != current_checkpoint
    ):
        return {
            "status": "REJECTED",
            "reason": ["stale_checkpoint"],
            "state": deepcopy(state),
        }

    selected = filter_scope(source_records, request)
    working = deepcopy(state)
    working["audit_ledger"].append(
        _audit_entry(
            request,
            "STARTED",
            checkpoint_before=current_checkpoint,
            selected_count=len(selected),
        )
    )
    original_target = deepcopy(state["target_rows"])
    output = deepcopy(state["target_rows"])

    applied = 0
    for row in selected:
        key = str(row["business_key"])
        output[key] = deepcopy(row)
        applied += 1
        if fail_after is not None and applied >= fail_after:
            failed = deepcopy(state)
            failed["audit_ledger"].append(
                _audit_entry(
                    request,
                    "FAILED",
                    checkpoint_before=current_checkpoint,
                    applied_before_failure=applied,
                    reason="partial_backfill",
                )
            )
            return {
                "status": "FAILED_PARTIAL",
                "state": failed,
                "partial_output": output,
                "checkpoint_restored": current_checkpoint,
            }

    expected_scope = {str(row["business_key"]): deepcopy(row) for row in selected}
    actual_scope = {key: deepcopy(output[key]) for key in expected_scope if key in output}
    reconciliation = reconcile_exact(expected_scope, actual_scope)
    if not reconciliation["passed"]:
        failed = deepcopy(state)
        failed["audit_ledger"].append(
            _audit_entry(
                request,
                "FAILED",
                reason="reconciliation_failed",
                checkpoint_before=current_checkpoint,
            )
        )
        return {
            "status": "FAILED_RECONCILIATION",
            "state": failed,
            "reconciliation": reconciliation,
        }

    working["target_rows"] = output
    working["checkpoint"] = current_checkpoint
    working["audit_ledger"][-1] = _audit_entry(
        request,
        "COMMITTED",
        checkpoint_before=current_checkpoint,
        checkpoint_after=current_checkpoint,
        selected_count=len(selected),
        applied_count=applied,
        reconciliation_passed=True,
        output_delta_keys=sorted(
            key for key in output if output.get(key) != original_target.get(key)
        ),
    )
    return {
        "status": "COMMITTED",
        "state": working,
        "selected": selected,
        "reconciliation": reconciliation,
    }
