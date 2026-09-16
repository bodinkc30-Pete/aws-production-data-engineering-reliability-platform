from pathlib import Path
import json

from src.streaming.kinesis_reliability import (
    detect_hot_shard,
    initial_state,
    lag_risk,
    partition_distribution,
    process_batch,
    recover_after_checkpoint_loss,
    recover_after_crash,
    replay_window_available,
    stable_partition_key,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "streaming_reliability.json").read_text(encoding="utf-8-sig"))
MODULE = (ROOT / "infra" / "terraform" / "modules" / "kinesis_reliability" / "main.tf").read_text(encoding="utf-8-sig")
VARS = (ROOT / "infra" / "terraform" / "modules" / "kinesis_reliability" / "variables.tf").read_text(encoding="utf-8-sig")


def record(event_id, sequence, event_time, entity="order-1", shard="shard-000"):
    return {"event_id": event_id, "sequence_number": sequence, "event_time": event_time,
            "tenant_id": "tenant-a", "entity_id": entity, "shard_id": shard}


def test_contract_covers_required_reliability_controls():
    assert CONTRACT["checkpoint_scope"] == "per_shard"
    assert CONTRACT["checkpoint_commit"] == "after_successful_batch"
    assert CONTRACT["retention_hours"] == 24
    assert CONTRACT["persistent_resources_created"] is False


def test_partition_key_is_stable_and_high_cardinality_by_entity():
    a = record("e1", 1, "2026-09-14T10:00:00Z", entity="order-1")
    b = record("e2", 2, "2026-09-14T10:00:01Z", entity="order-1")
    c = record("e3", 3, "2026-09-14T10:00:02Z", entity="order-2")
    assert stable_partition_key(a) == stable_partition_key(b)
    assert stable_partition_key(a) != stable_partition_key(c)


def test_duplicate_event_has_no_second_side_effect():
    batch = [record("e1", 1, "2026-09-14T10:00:00Z")]
    first = process_batch(batch, initial_state())
    replay = process_batch(batch, first["state"])
    assert replay["processed"] == []
    assert replay["duplicates"] == ["e1"]
    assert replay["state"]["side_effect_count"] == 1


def test_late_event_is_accepted_but_classified():
    state = process_batch([record("e1", 1, "2026-09-14T10:10:00Z")], initial_state())["state"]
    late = process_batch([record("e2", 2, "2026-09-14T10:00:00Z")], state, allowed_lateness_seconds=300)
    assert late["processed"] == ["e2"]
    assert late["late"] == [{"event_id": "e2", "late_by_seconds": 600}]


def test_consumer_crash_does_not_advance_checkpoint():
    records = [record("e1", 1, "2026-09-14T10:00:00Z"), record("e2", 2, "2026-09-14T10:00:01Z")]
    crashed = process_batch(records, initial_state(), crash_after=1)
    assert crashed["status"] == "CRASHED_BEFORE_CHECKPOINT"
    assert crashed["committed_checkpoints"] == {}
    assert crashed["state"]["side_effect_count"] == 1


def test_recovery_replays_from_checkpoint_without_duplicate_side_effect():
    records = [record("e1", 1, "2026-09-14T10:00:00Z"), record("e2", 2, "2026-09-14T10:00:01Z")]
    crashed = process_batch(records, initial_state(), crash_after=1)
    recovered = recover_after_crash(crashed, records)
    assert recovered["duplicates"] == ["e1"]
    assert recovered["processed"] == ["e2"]
    assert recovered["state"]["side_effect_count"] == 2
    assert recovered["state"]["checkpoints"]["shard-000"] == 2


def test_checkpoint_loss_rebuilds_position_with_dedup_intact():
    records = [record("e1", 1, "2026-09-14T10:00:00Z"), record("e2", 2, "2026-09-14T10:00:01Z")]
    committed = process_batch(records, initial_state())["state"]
    recovered = recover_after_checkpoint_loss(committed, records)
    assert recovered["processed"] == []
    assert recovered["duplicates"] == ["e1", "e2"]
    assert recovered["state"]["side_effect_count"] == 2
    assert recovered["state"]["checkpoints"]["shard-000"] == 2


def test_replay_window_is_bounded_by_retention():
    assert replay_window_available(23.9, 24) is True
    assert replay_window_available(24.1, 24) is False


def test_hot_partition_is_detected():
    records = [record(f"e{i}", i, "2026-09-14T10:00:00Z", entity="same-key") for i in range(1, 1202)]
    result = detect_hot_shard(records, shard_count=2)
    assert result["hot"] is True
    assert result["hot_shards"][0]["records_per_second"] > 1000


def test_balanced_partition_set_is_not_hot_by_share():
    records = [record(f"e{i}", i, "2026-09-14T10:00:00Z", entity=f"entity-{i}") for i in range(1, 101)]
    result = detect_hot_shard(records, shard_count=2, record_rate_threshold=1000, share_threshold=0.60)
    assert result["hot"] is False


def test_lag_risk_uses_half_retention_boundary():
    assert lag_risk(11 * 60 * 60 * 1000, 24)["at_risk"] is False
    assert lag_risk(12 * 60 * 60 * 1000, 24)["at_risk"] is True


def test_partition_distribution_preserves_total():
    records = [record(f"e{i}", i, "2026-09-14T10:00:00Z", entity=f"entity-{i}") for i in range(1, 21)]
    distribution = partition_distribution(records, shard_count=2)
    assert distribution["total"] == 20
    assert sum(distribution["counts"].values()) == 20


def test_terraform_stream_is_bounded_encrypted_and_observable():
    assert 'stream_mode = "PROVISIONED"' in MODULE
    assert 'encryption_type' in MODULE and '"KMS"' in MODULE
    assert 'retention_period' in MODULE and 'var.retention_hours' in MODULE
    assert 'shard_level_metrics' in MODULE and 'var.shard_level_metrics' in MODULE
    assert 'GetRecords.IteratorAgeMilliseconds' in MODULE
    assert 'WriteProvisionedThroughputExceeded' in MODULE


def test_terraform_has_checkpoint_and_dedup_state_tables():
    assert 'resource "aws_dynamodb_table" "checkpoints"' in MODULE
    assert 'resource "aws_dynamodb_table" "dedup"' in MODULE
    assert 'billing_mode = "PAY_PER_REQUEST"' in MODULE
    assert 'attribute_name = "expires_at"' in MODULE


def test_terraform_inputs_bound_cost_and_replay_window():
    assert 'default     = 24' in VARS
    assert 'var.retention_hours >= 24 && var.retention_hours <= 168' in VARS
    assert 'var.shard_count >= 2 && var.shard_count <= 10' in VARS
    assert 'default     = "alias/aws/kinesis"' in VARS


def test_contract_declares_no_authenticated_runtime():
    assert CONTRACT["aws_runtime_status"] == "NOT_RUN_SESSION_EXPIRED"
    assert CONTRACT["portfolio_claim"] == "Local-compatible reliability runtime plus Terraform design"
