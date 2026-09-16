from pathlib import Path
import json

from src.cdc.engine import Change, initial_state, run_changes, evaluate_schema_change, reconcile

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "cdc_contract.json").read_text(encoding="utf-8-sig"))
MODULE = (ROOT / "infra" / "terraform" / "modules" / "dms_cdc" / "main.tf").read_text(encoding="utf-8-sig")
REQ = CONTRACT["required_columns"]


def base_rows():
    return {
        "o1": {"order_id": "o1", "status": "NEW", "amount": 100},
        "o2": {"order_id": "o2", "status": "NEW", "amount": 50},
    }


def changes():
    return [
        Change("c1", 101, "INSERT", "o3", {"order_id": "o3", "status": "NEW", "amount": 25}),
        Change("c2", 102, "UPDATE", "o1", {"status": "PAID"}),
        Change("c3", 103, "DELETE", "o2"),
    ]


def test_contract_is_true_cdc_not_batch_extract():
    assert CONTRACT["migration_type"] == "cdc"
    assert CONTRACT["operations"] == ["INSERT", "UPDATE", "DELETE"]
    assert CONTRACT["target_table_prep_mode"] == "DO_NOTHING"


def test_insert_update_delete_apply_and_checkpoint():
    result = run_changes(changes(), initial_state(base_rows()), REQ)
    assert result["status"] == "COMMITTED"
    assert result["state"]["checkpoint"] == 103
    assert result["state"]["rows"]["o1"]["status"] == "PAID"
    assert "o2" not in result["state"]["rows"] and "o3" in result["state"]["rows"]


def test_duplicate_change_is_idempotent():
    first = run_changes([changes()[0]], initial_state(base_rows()), REQ)
    replay = run_changes([changes()[0]], first["state"], REQ)
    assert replay["results"][0]["status"] == "DUPLICATE_IGNORED"
    assert len(replay["state"]["rows"]) == 3


def test_connection_loss_preserves_checkpoint_and_rows():
    state = initial_state(base_rows())
    result = run_changes(changes(), state, REQ, connection_lost=True)
    assert result["status"] == "CONNECTION_LOST"
    assert result["state"] == state


def test_restart_from_checkpoint_after_crash_avoids_duplicate_side_effect():
    state = initial_state(base_rows())
    failed = run_changes(changes(), state, REQ, fail_after_apply_index=0)
    assert failed["status"] == "FAILED_AFTER_APPLY_BEFORE_CHECKPOINT"
    assert failed["state"]["checkpoint"] == 0
    resumed = run_changes(changes(), failed["state"], REQ)
    assert resumed["status"] == "COMMITTED"
    assert resumed["results"][0]["status"] == "DUPLICATE_IGNORED"
    assert resumed["state"]["checkpoint"] == 103


def test_missed_delete_is_caught_by_reconciliation():
    source = {"o1": base_rows()["o1"]}
    target = base_rows()
    report = reconcile(source, target)
    assert report["passed"] is False
    assert report["missed_delete_keys"] == ["o2"]


def test_reconciliation_passes_after_correct_cdc_state():
    result = run_changes(changes(), initial_state(base_rows()), REQ)
    expected = {
        "o1": {"order_id": "o1", "status": "PAID", "amount": 100},
        "o3": {"order_id": "o3", "status": "NEW", "amount": 25},
    }
    assert reconcile(expected, result["state"]["rows"])["passed"] is True


def test_additive_schema_change_is_compatible():
    old = {"order_id": "string", "status": "string", "amount": "number"}
    new = {**old, "channel": "string"}
    report = evaluate_schema_change(old, new, {"order_id", "status", "amount"})
    assert report["compatible"] is True and report["added_columns"] == ["channel"]


def test_breaking_schema_change_is_rejected():
    old = {"order_id": "string", "status": "string", "amount": "number"}
    new = {"order_id": "string", "status": "number"}
    report = evaluate_schema_change(old, new, {"order_id", "status", "amount"})
    assert report["compatible"] is False
    assert "amount" in report["required_removed"]
    assert "status" in report["type_changes"]


def test_invalid_insert_missing_required_field_is_rejected_without_checkpoint_advance():
    bad = Change("bad1", 110, "INSERT", "o9", {"order_id": "o9", "status": "NEW"})
    state = initial_state(base_rows())
    result = run_changes([bad], state, REQ)
    assert result["status"] == "REJECTED"
    assert result["state"]["checkpoint"] == 0


def test_dms_design_uses_cdc_recovery_and_validation():
    assert 'migration_type           = "cdc"' in MODULE
    assert 'TargetTablePrepMode = "DO_NOTHING"' in MODULE
    assert 'TaskRecoveryTableEnabled = true' in MODULE
    assert 'EnableValidation = true' in MODULE
    assert 'EnableLogging = true' in MODULE


def test_dms_endpoints_use_secret_references_not_embedded_passwords():
    assert 'secrets_manager_arn' in MODULE
    assert 'secrets_manager_access_role_arn' in MODULE
    assert 'password' not in MODULE.lower()
    assert 'publicly_accessible' in MODULE and '= false' in MODULE


def test_contract_truth_boundary_is_explicit():
    assert CONTRACT["aws_runtime_status"] == "NOT_RUN_SESSION_EXPIRED_COST_NOT_APPROVED"
    assert CONTRACT["persistent_resources_created"] is False
    assert "Local-compatible" in CONTRACT["portfolio_claim"]
