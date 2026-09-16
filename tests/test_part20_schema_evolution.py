from copy import deepcopy
from pathlib import Path
import json

from src.contracts.schema_evolution import (
    COMPATIBILITY_MODES,
    classify_change,
    compatibility_errors,
    load_schema,
    registration_decision,
    validate_record,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_DIR = ROOT / "contracts" / "order_event"
CONFIG = json.loads((ROOT / "config" / "schema_registry.json").read_text(encoding="utf-8-sig"))
V1 = load_schema(CONTRACT_DIR / "v1.json")
V2 = load_schema(CONTRACT_DIR / "v2.json")
REMOVED = load_schema(CONTRACT_DIR / "breaking_remove_required.json")
TYPE_CHANGE = load_schema(CONTRACT_DIR / "breaking_type_change.json")
MODULE = (ROOT / "infra" / "terraform" / "modules" / "schema_registry" / "main.tf").read_text(encoding="utf-8-sig")
VARIABLES = (ROOT / "infra" / "terraform" / "modules" / "schema_registry" / "variables.tf").read_text(encoding="utf-8-sig")


def test_contract_declares_all_glue_compatibility_modes():
    assert set(CONFIG["allowed_compatibility_modes"]) == COMPATIBILITY_MODES
    assert CONFIG["compatibility"] == "BACKWARD_ALL"


def test_additive_optional_v2_is_backward_all_compatible():
    assert compatibility_errors([V1], V2, "BACKWARD_ALL") == []
    change = classify_change(V1, V2)
    assert change["new_optional_fields"] == ["currency"]
    assert change["required_removed"] == []
    assert change["type_changes"] == []


def test_removed_required_field_is_breaking():
    errors = compatibility_errors([V1], REMOVED, "BACKWARD_ALL")
    assert any("required_field_removed:amount" in e for e in errors)


def test_incompatible_type_change_is_breaking():
    errors = compatibility_errors([V1], TYPE_CHANGE, "BACKWARD_ALL")
    assert any("type_changed:amount" in e for e in errors)


def test_reordered_fields_do_not_change_contract_semantics():
    reordered = deepcopy(V1)
    reordered["required"] = list(reversed(reordered["required"]))
    reordered["properties"] = dict(reversed(list(reordered["properties"].items())))
    assert compatibility_errors([V1], reordered, "BACKWARD_ALL") == []


def test_tolerant_consumer_ignores_unknown_new_field():
    record = {
        "event_id": "evt-1", "order_id": "ord-1", "event_type": "CREATED",
        "event_time": "2026-09-14T00:00:00Z", "amount": 10.5, "future_field": "x",
    }
    assert validate_record(record, V1, ignore_unknown=True) == []
    assert validate_record(record, V1, ignore_unknown=False) == ["unknown_field:future_field"]


def test_consumer_rejects_missing_required_field():
    record = {"event_id": "evt-1", "order_id": "ord-1", "event_type": "CREATED", "event_time": "t"}
    assert "missing_required:amount" in validate_record(record, V1)


def test_consumer_rejects_wrong_type():
    record = {
        "event_id": "evt-1", "order_id": "ord-1", "event_type": "CREATED",
        "event_time": "t", "amount": "10.5",
    }
    assert validate_record(record, V1) == ["invalid_type:amount"]


def test_registration_accepts_additive_version():
    decision = registration_decision([V1], V2, "BACKWARD_ALL")
    assert decision == {"accepted": True, "registered_version": 2, "rollback_to_version": None, "errors": []}


def test_registration_rejects_breaking_change_and_rolls_back():
    decision = registration_decision([V1], TYPE_CHANGE, "BACKWARD_ALL")
    assert decision["accepted"] is False
    assert decision["registered_version"] is None
    assert decision["rollback_to_version"] == 1


def test_backward_all_checks_entire_history():
    v3 = deepcopy(V2)
    del v3["properties"]["event_type"]
    v3["required"].remove("event_type")
    errors = compatibility_errors([V1, V2], v3, "BACKWARD_ALL")
    assert any("required_field_removed:event_type" in e for e in errors)


def test_none_and_disabled_modes_are_explicit():
    assert compatibility_errors([V1], TYPE_CHANGE, "NONE") == []
    assert compatibility_errors([V1], V2, "DISABLED") == ["versioning_disabled"]


def test_full_mode_accepts_optional_addition_for_tolerant_json_contract():
    assert compatibility_errors([V1], V2, "FULL") == []


def test_terraform_uses_glue_registry_json_and_compatibility_variable():
    assert 'resource "aws_glue_registry" "this"' in MODULE
    assert 'resource "aws_glue_schema" "this"' in MODULE
    assert 'data_format       = "JSON"' in MODULE
    assert "compatibility     = var.compatibility" in MODULE
    assert "schema_definition = var.schema_definition" in MODULE


def test_terraform_compatibility_validation_contains_all_modes():
    for mode in COMPATIBILITY_MODES:
        assert f'"{mode}"' in VARIABLES


def test_rollback_rule_and_unknown_field_policy_are_explicit():
    assert "last_accepted_schema_version" in CONFIG["rollback_rule"]
    assert CONFIG["consumer_unknown_field_policy"] == "IGNORE"


def test_part20_does_not_claim_authenticated_aws_runtime():
    assert CONFIG["aws_runtime_status"].startswith("NOT_RUN_SESSION_EXPIRED")
    assert CONFIG["persistent_resources_created"] is False
