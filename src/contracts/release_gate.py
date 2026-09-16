from __future__ import annotations

from datetime import date
from pathlib import Path
import json
from typing import Any

from src.contracts.schema_evolution import classify_change, compatibility_errors, load_schema


def load_release_contract(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def deprecation_window_days(candidate: dict[str, Any]) -> int | None:
    plan = candidate.get("prior_version_deprecation")
    if not isinstance(plan, dict):
        return None
    return (_parse_date(plan["sunset_date"]) - _parse_date(plan["notice_date"])).days


def _schema(root: Path, contract: dict[str, Any]) -> dict[str, Any]:
    return load_schema(root / contract["schema_path"])


def ownership_errors(candidate: dict[str, Any], require_consumer_owner: bool = True) -> list[str]:
    errors: list[str] = []
    producer = candidate.get("producer") or {}
    if not producer.get("name"):
        errors.append("producer_name_missing")
    if not producer.get("owner"):
        errors.append("producer_owner_missing")
    if require_consumer_owner:
        for consumer in candidate.get("consumers", []):
            if not consumer.get("owner"):
                errors.append(f"consumer_owner_missing:{consumer.get('name', 'unknown')}")
    return errors


def semantic_state_errors(history: list[dict[str, Any]], candidate: dict[str, Any], required: set[str]) -> list[str]:
    errors: list[str] = []
    candidate_states = set(candidate.get("semantic_states", []))
    for state in sorted(required - candidate_states):
        errors.append(f"required_semantic_state_missing:{state}")
    if history:
        previous_states = set(history[-1].get("semantic_states", []))
        for state in sorted(previous_states - candidate_states):
            errors.append(f"semantic_state_removed:{state}")
    aliases = candidate.get("semantic_state_aliases") or {}
    for source, target in sorted(aliases.items()):
        if source != target and source in candidate_states and target in candidate_states:
            errors.append(f"semantic_state_collapsed:{source}->{target}")
    return errors


def producer_change_errors(previous: dict[str, Any], candidate: dict[str, Any], documentation_required: bool) -> list[str]:
    old_name = (previous.get("producer") or {}).get("name")
    new_name = (candidate.get("producer") or {}).get("name")
    if old_name == new_name or not documentation_required:
        return []
    doc = candidate.get("producer_change_documentation")
    if not isinstance(doc, dict) or not all(doc.get(key) for key in ("reason", "ticket", "approved_by")):
        return [f"undocumented_producer_change:{old_name}->{new_name}"]
    return []


def deprecation_errors(previous: dict[str, Any], candidate: dict[str, Any], minimum_days: int) -> list[str]:
    plan = candidate.get("prior_version_deprecation")
    if not isinstance(plan, dict):
        return ["prior_version_deprecation_missing"]
    errors: list[str] = []
    if plan.get("version") != previous.get("contract_version"):
        errors.append("deprecation_version_mismatch")
    try:
        days = deprecation_window_days(candidate)
    except (KeyError, ValueError):
        return errors + ["deprecation_dates_invalid"]
    if days is None or days < minimum_days:
        errors.append(f"deprecation_window_too_short:{days}")
    if days is not None and days < 0:
        errors.append("deprecation_sunset_before_notice")
    return errors


def release_sequence_errors(history: list[dict[str, Any]], candidate: dict[str, Any]) -> list[str]:
    if not history:
        return []
    previous = history[-1]
    errors: list[str] = []
    expected = int(previous["contract_version"]) + 1
    if candidate.get("contract_version") != expected:
        errors.append(f"contract_version_not_sequential:expected_{expected}")
    if candidate.get("supersedes") != previous.get("contract_version"):
        errors.append("supersedes_mismatch")
    if candidate.get("contract_name") != previous.get("contract_name"):
        errors.append("contract_name_changed")
    return errors


def evaluate_release(root: Path, history: list[dict[str, Any]], candidate: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    errors.extend(release_sequence_errors(history, candidate))
    errors.extend(ownership_errors(candidate, bool(policy.get("consumer_owner_required", True))))
    errors.extend(semantic_state_errors(history, candidate, set(policy.get("required_semantic_states", []))))
    if history:
        previous = history[-1]
        errors.extend(producer_change_errors(previous, candidate, bool(policy.get("producer_change_documentation_required", True))))
        errors.extend(deprecation_errors(previous, candidate, int(policy.get("minimum_deprecation_days", 0))))
    schemas = [_schema(root, contract) for contract in history]
    candidate_schema = _schema(root, candidate)
    compatibility = compatibility_errors(schemas, candidate_schema, policy["compatibility_mode"])
    errors.extend(f"schema:{item}" for item in compatibility)
    latest_schema = schemas[-1] if schemas else candidate_schema
    return {
        "contract_name": candidate.get("contract_name"),
        "candidate_version": candidate.get("contract_version"),
        "status": "PASS" if not errors else "BLOCK",
        "merge_allowed": not errors,
        "errors": sorted(set(errors)),
        "schema_change": classify_change(latest_schema, candidate_schema),
        "deprecation_window_days": deprecation_window_days(candidate),
    }
