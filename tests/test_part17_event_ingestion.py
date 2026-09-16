from pathlib import Path
import json

from src.ingestion.event_consumer import (
    MemoryIdempotencyStore,
    TransientConsumerError,
    consume_event,
    dedup_key,
    parse_s3_event,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "event_ingestion.json").read_text(encoding="utf-8-sig"))
MODULE = (ROOT / "infra" / "terraform" / "modules" / "event_ingestion" / "main.tf").read_text(encoding="utf-8-sig")


def event(seq: str = "0a", key: str = "raw/orders.csv", event_id: str = "evt-1") -> dict:
    return {
        "version": "0", "id": event_id, "source": "aws.s3",
        "detail-type": "Object Created", "detail": {
            "bucket": {"name": "p09-dev-data"},
            "object": {"key": key, "version-id": "v1", "sequencer": seq},
        },
    }


def test_contract_declares_at_least_once_and_unordered_delivery():
    assert CONTRACT["delivery_semantics"] == "at_least_once"
    assert CONTRACT["ordering_semantics"] == "not_guaranteed"
    assert CONTRACT["persistent_resources_created"] is False


def test_duplicate_event_is_idempotently_ignored():
    store = MemoryIdempotencyStore()
    processed = []
    first = consume_event(event(), store, lambda e: processed.append(e.key), 1)
    second = consume_event(event(event_id="different-envelope-id"), store, lambda e: processed.append(e.key), 1)
    assert first.status == "PROCESSED"
    assert second.status == "DUPLICATE_IGNORED"
    assert processed == ["raw/orders.csv"]


def test_out_of_order_event_is_ignored_for_same_object():
    store = MemoryIdempotencyStore()
    consume_event(event("0b"), store, lambda _: None, 1)
    stale = consume_event(event("0a", event_id="late"), store, lambda _: None, 1)
    assert stale.status == "STALE_IGNORED"


def test_newer_event_for_same_object_is_processed():
    store = MemoryIdempotencyStore()
    consume_event(event("0a"), store, lambda _: None, 1)
    newer = consume_event(event("0f", event_id="new"), store, lambda _: None, 1)
    assert newer.status == "PROCESSED"


def test_transient_failure_retries_without_committing_idempotency():
    store = MemoryIdempotencyStore()
    attempts = {"count": 0}

    def flaky(_):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise TransientConsumerError("temporary_downstream_failure")

    first = consume_event(event(), store, flaky, 1)
    second = consume_event(event(), store, flaky, 2)
    assert first.status == "RETRY"
    assert second.status == "PROCESSED"
    assert attempts["count"] == 2


def test_poison_event_moves_to_dlq_at_receive_limit():
    bad = event()
    del bad["detail"]["object"]["sequencer"]
    retry = consume_event(bad, MemoryIdempotencyStore(), lambda _: None, 1)
    dlq = consume_event(bad, MemoryIdempotencyStore(), lambda _: None, 5)
    assert retry.status == "RETRY"
    assert dlq.status == "DLQ"
    assert dlq.reason == "bucket_key_sequencer_required"


def test_dedup_key_ignores_eventbridge_envelope_id():
    a = parse_s3_event(event(event_id="a"))
    b = parse_s3_event(event(event_id="b"))
    assert dedup_key(a) == dedup_key(b)


def test_non_raw_prefix_is_retried_then_dlq_not_processed():
    result = consume_event(event(key="gold/orders.csv"), MemoryIdempotencyStore(), lambda _: None, 5)
    assert result.status == "DLQ"
    assert result.reason == "object_outside_raw_prefix"


def test_terraform_declares_eventbridge_sqs_and_two_dlq_layers():
    required = [
        'eventbridge = true',
        '"detail-type" = ["Object Created"]',
        'resource "aws_cloudwatch_event_target" "processing_queue"',
        'resource "aws_sqs_queue" "consumer_dlq"',
        'resource "aws_sqs_queue" "eventbridge_dlq"',
        'redrive_policy = jsonencode({',
        'dead_letter_config {',
        'maximum_retry_attempts',
    ]
    for token in required:
        assert token in MODULE


def test_terraform_queues_require_customer_managed_kms_key():
    assert MODULE.count("kms_master_key_id") == 3
    assert "queue_kms_key_arn" in MODULE
    assert "sqs_managed_sse_enabled" not in MODULE


def test_eventbridge_queue_policies_are_rule_scoped():
    assert MODULE.count('identifiers = ["events.amazonaws.com"]') == 2
    assert MODULE.count('variable = "aws:SourceArn"') == 2
    assert MODULE.count("aws_cloudwatch_event_rule.s3_object_created.arn") == 2


def test_idempotency_ledger_is_pay_per_request_with_ttl():
    assert 'resource "aws_dynamodb_table" "idempotency"' in MODULE
    assert 'billing_mode = "PAY_PER_REQUEST"' in MODULE
    assert 'hash_key     = "event_key"' in MODULE
    assert 'attribute_name = "expires_at"' in MODULE


def test_retry_and_visibility_are_bounded():
    assert CONTRACT["main_queue"]["visibility_timeout_seconds"] == 120
    assert CONTRACT["consumer_dlq"]["max_receive_count"] == 5
    assert CONTRACT["eventbridge_delivery"]["maximum_retry_attempts"] == 8
    assert CONTRACT["eventbridge_delivery"]["maximum_event_age_seconds"] == 3600


def test_remote_ci_has_dedicated_part17_gate():
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    assert "event-ingestion-policy:" in workflow
    assert "tests/test_part17_event_ingestion.py" in workflow
    assert "scripts/validate_part17_event_ingestion.py" in workflow
    assert "scripts/run_part17_failure_lab.py" in workflow
