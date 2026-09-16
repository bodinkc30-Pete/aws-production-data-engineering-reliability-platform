from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class Change:
    change_id: str
    lsn: int
    operation: str
    key: str
    after: dict[str, Any] | None = None
    schema_version: int = 1


def initial_state(rows: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "rows": deepcopy(rows or {}),
        "processed_change_ids": set(),
        "checkpoint": 0,
        "schema_version": 1,
    }

def _validate_insert_image(row: dict[str, Any], required_columns: dict[str, str]) -> list[str]:
    errors: list[str] = []
    for column, expected_type in required_columns.items():
        if column not in row or row[column] is None:
            errors.append(f"missing_required:{column}")
            continue
        value = row[column]
        if expected_type == "string" and not isinstance(value, str):
            errors.append(f"type_mismatch:{column}")
        if expected_type == "number" and not isinstance(value, (int, float, Decimal)):
            errors.append(f"type_mismatch:{column}")
    return errors


def apply_change(state: dict[str, Any], change: Change, required_columns: dict[str, str]) -> dict[str, Any]:
    next_state = deepcopy(state)
    if change.change_id in next_state["processed_change_ids"]:
        return {"status": "DUPLICATE_IGNORED", "state": next_state, "change": change}

    op = change.operation.upper()
    if op not in {"INSERT", "UPDATE", "DELETE"}:
        return {"status": "REJECTED", "reason": "unsupported_operation", "state": next_state, "change": change}

    if op == "INSERT":
        row = deepcopy(change.after or {})
        errors = _validate_insert_image(row, required_columns)
        if errors:
            return {"status": "REJECTED", "reason": errors, "state": next_state, "change": change}
        next_state["rows"][change.key] = row
    elif op == "UPDATE":
        if change.key not in next_state["rows"]:
            return {"status": "REJECTED", "reason": "update_target_missing", "state": next_state, "change": change}
        next_state["rows"][change.key].update(deepcopy(change.after or {}))
    else:
        next_state["rows"].pop(change.key, None)

    next_state["processed_change_ids"].add(change.change_id)
    next_state["schema_version"] = max(next_state["schema_version"], change.schema_version)
    return {"status": "APPLIED", "state": next_state, "change": change}

def run_changes(
    changes: list[Change],
    state: dict[str, Any],
    required_columns: dict[str, str],
    *,
    connection_lost: bool = False,
    fail_after_apply_index: int | None = None,
) -> dict[str, Any]:
    if connection_lost:
        return {"status": "CONNECTION_LOST", "state": deepcopy(state), "results": []}

    working = deepcopy(state)
    original_checkpoint = state["checkpoint"]
    results: list[dict[str, Any]] = []
    max_lsn = original_checkpoint

    for index, change in enumerate(changes):
        result = apply_change(working, change, required_columns)
        working = result["state"]
        results.append({"change_id": change.change_id, "lsn": change.lsn, "status": result["status"]})
        if result["status"] == "APPLIED":
            max_lsn = max(max_lsn, change.lsn)
            if fail_after_apply_index == index:
                working["checkpoint"] = original_checkpoint
                return {"status": "FAILED_AFTER_APPLY_BEFORE_CHECKPOINT", "state": working, "results": results}
        elif result["status"] == "REJECTED":
            working["checkpoint"] = original_checkpoint
            return {"status": "REJECTED", "state": working, "results": results, "reason": result.get("reason")}

    working["checkpoint"] = max(max_lsn, max((c.lsn for c in changes), default=original_checkpoint))
    return {"status": "COMMITTED", "state": working, "results": results}


def evaluate_schema_change(old_schema: dict[str, str], new_schema: dict[str, str], required: set[str]) -> dict[str, Any]:
    removed = sorted(set(old_schema) - set(new_schema))
    type_changes = sorted(k for k in old_schema.keys() & new_schema.keys() if old_schema[k] != new_schema[k])
    required_removed = sorted(required & set(removed))
    added = sorted(set(new_schema) - set(old_schema))
    compatible = not removed and not type_changes and not required_removed
    return {
        "compatible": compatible,
        "added_columns": added,
        "removed_columns": removed,
        "type_changes": type_changes,
        "required_removed": required_removed,
    }

def reconcile(source_rows: dict[str, dict[str, Any]], target_rows: dict[str, dict[str, Any]]) -> dict[str, Any]:
    source_keys = set(source_rows)
    target_keys = set(target_rows)
    missing_on_target = sorted(source_keys - target_keys)
    extra_on_target = sorted(target_keys - source_keys)

    def total(rows: dict[str, dict[str, Any]]) -> Decimal:
        return sum((Decimal(str(row.get("amount", 0))) for row in rows.values()), Decimal("0"))

    source_amount = total(source_rows)
    target_amount = total(target_rows)
    mismatched_rows = sorted(
        key for key in source_keys & target_keys if source_rows[key] != target_rows[key]
    )
    report = {
        "source_row_count": len(source_rows),
        "target_row_count": len(target_rows),
        "missing_on_target": missing_on_target,
        "extra_on_target": extra_on_target,
        "missed_delete_keys": extra_on_target,
        "mismatched_rows": mismatched_rows,
        "source_amount": str(source_amount),
        "target_amount": str(target_amount),
    }
    report["passed"] = not any(
        [missing_on_target, extra_on_target, mismatched_rows, source_amount != target_amount]
    )
    return report
