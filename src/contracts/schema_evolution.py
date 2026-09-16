from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json

COMPATIBILITY_MODES = {
    "NONE", "DISABLED", "BACKWARD", "BACKWARD_ALL",
    "FORWARD", "FORWARD_ALL", "FULL", "FULL_ALL",
}


def load_schema(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def type_set(field: dict) -> set[str]:
    value = field.get("type")
    if isinstance(value, str):
        return {value}
    if isinstance(value, list):
        return set(value)
    return set()


def schema_shape(schema: dict) -> tuple[set[str], dict[str, set[str]]]:
    required = set(schema.get("required", []))
    properties = {
        name: type_set(spec) for name, spec in schema.get("properties", {}).items()
    }
    return required, properties


def backward_errors(old: dict, new: dict) -> list[str]:
    old_required, old_props = schema_shape(old)
    new_required, new_props = schema_shape(new)
    errors: list[str] = []
    for field in sorted(old_required):
        if field not in new_required or field not in new_props:
            errors.append(f"required_field_removed:{field}")
    for field in sorted(set(old_props) & set(new_props)):
        if old_props[field] != new_props[field]:
            errors.append(f"type_changed:{field}")
    for field in sorted(new_required - set(old_props)):
        errors.append(f"new_required_field:{field}")
    return errors


def forward_errors(old: dict, new: dict) -> list[str]:
    old_required, old_props = schema_shape(old)
    new_required, new_props = schema_shape(new)
    errors: list[str] = []
    for field in sorted(old_required):
        if field not in new_required or field not in new_props:
            errors.append(f"producer_stopped_required_field:{field}")
    for field in sorted(set(old_props) & set(new_props)):
        if old_props[field] != new_props[field]:
            errors.append(f"type_changed:{field}")
    if old.get("additionalProperties") is False:
        for field in sorted(set(new_props) - set(old_props)):
            errors.append(f"unknown_field_not_forward_compatible:{field}")
    return errors


def compatibility_errors(history: list[dict], candidate: dict, mode: str) -> list[str]:
    if mode not in COMPATIBILITY_MODES:
        return [f"unknown_compatibility_mode:{mode}"]
    if mode == "NONE":
        return []
    if mode == "DISABLED":
        return ["versioning_disabled"]
    baselines = history if mode.endswith("_ALL") else history[-1:]
    errors: list[str] = []
    for index, old in enumerate(baselines, start=1):
        if mode.startswith("BACKWARD") or mode.startswith("FULL"):
            errors.extend(f"v{index}:{e}" for e in backward_errors(old, candidate))
        if mode.startswith("FORWARD") or mode.startswith("FULL"):
            errors.extend(f"v{index}:{e}" for e in forward_errors(old, candidate))
    return sorted(set(errors))


def classify_change(old: dict, new: dict) -> dict:
    old_required, old_props = schema_shape(old)
    new_required, new_props = schema_shape(new)
    added = sorted(set(new_props) - set(old_props))
    removed = sorted(set(old_props) - set(new_props))
    type_changes = sorted(
        f for f in set(old_props) & set(new_props) if old_props[f] != new_props[f]
    )
    return {
        "added_fields": added,
        "removed_fields": removed,
        "new_optional_fields": sorted(f for f in added if f not in new_required),
        "required_removed": sorted(old_required - new_required),
        "type_changes": type_changes,
    }


def _matches_type(value, allowed: set[str]) -> bool:
    checks = {
        "string": lambda v: isinstance(v, str),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "null": lambda v: v is None,
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
    }
    return any(checks.get(kind, lambda _: False)(value) for kind in allowed)


def validate_record(record: dict, schema: dict, ignore_unknown: bool = True) -> list[str]:
    required, properties = schema_shape(schema)
    errors: list[str] = []
    for field in sorted(required):
        if field not in record:
            errors.append(f"missing_required:{field}")
    for field, value in record.items():
        if field not in properties:
            if not ignore_unknown:
                errors.append(f"unknown_field:{field}")
            continue
        if not _matches_type(value, properties[field]):
            errors.append(f"invalid_type:{field}")
    return errors


def registration_decision(history: list[dict], candidate: dict, mode: str) -> dict:
    errors = compatibility_errors(history, candidate, mode)
    current_version = len(history)
    if errors:
        return {
            "accepted": False,
            "registered_version": None,
            "rollback_to_version": current_version,
            "errors": errors,
        }
    return {
        "accepted": True,
        "registered_version": current_version + 1,
        "rollback_to_version": None,
        "errors": [],
    }
