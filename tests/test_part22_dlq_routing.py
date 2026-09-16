from pathlib import Path
import json

from src.operations.dlq_router import (
    MessageEnvelope,
    RoutingLedger,
    build_dlq_record,
    classify_failure,
    controlled_redrive,
    payload_checksum,
    redrive_eligible,
    route_message,
    zero_loss_reconciliation,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "dlq_routing.json").read_text(encoding="utf-8-sig"))
TF = (ROOT / "infra" / "terraform" / "modules" / "dlq_operations" / "main.tf").read_text(encoding="utf-8-sig")
WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")


def envelope(message_id: str = "m-1", payload: dict | None = None) -> MessageEnvelope:
    return MessageEnvelope(message_id, payload or {"order_id": "O-1"}, "corr-1", "p09-dev-ingestion", "2026-09-15T01:00:00Z")


def test_contract_has_required_operational_controls():
    assert CONTRACT["max_receive_count"] == 5
    assert CONTRACT["redrive_rate_per_second"] <= CONTRACT["redrive_rate_limit_max"] == 500
    assert set(CONTRACT["redrive_requires"]) == {"correction_applied", "validation_passed", "owner_approved"}


def test_permanent_invalid_event_goes_directly_to_dlq():
    decision = classify_failure("INVALID_SCHEMA", 1)
    assert decision.status == "DLQ"
    assert decision.failure_class == "PERMANENT_INVALID"
    assert decision.owner == "data-platform-oncall"


def test_transient_error_retries_before_boundary():
    decision = classify_failure("TIMEOUT", 2, max_receive_count=5)
    assert decision.status == "RETRY"
    assert decision.alert_route is None


def test_repeated_transient_becomes_poison_dlq():
    decision = classify_failure("TIMEOUT", 5, max_receive_count=5)
    assert decision.status == "DLQ"
    assert decision.failure_class == "TRANSIENT_EXHAUSTED"
    assert decision.reason == "POISON_REPEATED"


def test_dlq_record_preserves_operational_metadata():
    env = envelope()
    decision = classify_failure("CONTRACT_VIOLATION", 1)
    record = build_dlq_record(env, decision, 1)
    assert record["original_message_id"] == env.message_id
    assert record["correlation_id"] == env.correlation_id
    assert record["source_queue"] == env.source_queue
    assert record["owner"] == "data-platform-oncall"
    assert record["alert_route"] == "sns:p09-dlq-alerts"
    assert record["payload_checksum"] == payload_checksum(env.payload)


def test_redrive_is_blocked_without_all_three_criteria():
    record = build_dlq_record(envelope(), classify_failure("INVALID_SCHEMA", 1), 1)
    assert redrive_eligible(record, correction_applied=True, validation_passed=True, owner_approved=False) is False
    assert redrive_eligible(record, correction_applied=True, validation_passed=False, owner_approved=True) is False
    assert redrive_eligible(record, correction_applied=False, validation_passed=True, owner_approved=True) is False


def test_corrected_message_can_be_controlled_redrive():
    ledger = RoutingLedger()
    env = envelope()
    routed = route_message(env, "INVALID_SCHEMA", 1, ledger)
    result = controlled_redrive(
        routed["dlq_record"], {"order_id": "O-1", "status": "PAID"}, ledger,
        correction_applied=True, validation_passed=True, owner_approved=True,
    )
    assert result["status"] == "REDRIVE_READY"
    assert result["envelope"].redrive_count == 1
    assert ledger.states[env.message_id] == "RETRYING"


def test_redriven_message_processes_without_loss():
    ledger = RoutingLedger()
    env = envelope()
    routed = route_message(env, "INVALID_SCHEMA", 1, ledger)
    redrive = controlled_redrive(
        routed["dlq_record"], {"order_id": "O-1", "status": "PAID"}, ledger,
        correction_applied=True, validation_passed=True, owner_approved=True,
    )
    route_message(redrive["envelope"], None, 1, ledger)
    report = zero_loss_reconciliation(ledger)
    assert ledger.states[env.message_id] == "PROCESSED"
    assert report["passed"] is True
    assert report["received"] == report["processed"] == 1


def test_zero_loss_accounts_for_processed_retrying_and_dlq():
    ledger = RoutingLedger()
    route_message(envelope("m-ok"), None, 1, ledger)
    route_message(envelope("m-retry"), "TIMEOUT", 1, ledger)
    route_message(envelope("m-dlq"), "INVALID_SCHEMA", 1, ledger)
    report = zero_loss_reconciliation(ledger)
    assert report == {"received": 3, "processed": 1, "retrying": 1, "dlq": 1, "accounted": 3, "passed": True}


def test_unknown_failure_fails_closed_to_dlq():
    decision = classify_failure("MYSTERY", 1)
    assert decision.status == "DLQ"
    assert decision.reason == "UNKNOWN_FAILURE"


def test_terraform_has_dlq_retry_alarm_and_restricted_redrive():
    assert 'resource "aws_sqs_queue" "source"' in TF
    assert 'resource "aws_sqs_queue" "dlq"' in TF
    assert 'maxReceiveCount' in TF
    assert 'redrivePermission = "byQueue"' in TF
    assert 'ApproximateNumberOfMessagesVisible' in TF
    assert 'alarm_actions' in TF


def test_terraform_has_audit_table_and_encryption():
    assert 'resource "aws_dynamodb_table" "audit"' in TF
    assert 'billing_mode                = "PAY_PER_REQUEST"' in TF
    assert 'deletion_protection_enabled = true' in TF
    assert 'kms_master_key_id' in TF


def test_ci_contains_part22_gate():
    assert "dlq-operational-policy:" in WORKFLOW
    assert "tests/test_part22_dlq_routing.py" in WORKFLOW
    assert "scripts/run_part22_failure_lab.py" in WORKFLOW
    assert "scripts/validate_part22_dlq.py" in WORKFLOW


def test_contract_truth_boundary_has_no_aws_runtime_claim():
    assert CONTRACT["persistent_resources_created"] is False
    assert CONTRACT["aws_runtime_status"] == "NOT_RUN_SESSION_EXPIRED_COST_NOT_APPROVED"
