import json
from pathlib import Path

import pytest

from src.lakehouse.iceberg_model import (
    CommitConflict,
    DataFile,
    IcebergTable,
    InvalidEvolution,
    default_order_schema,
    reconcile_rows,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "iceberg_lakehouse.json").read_text(encoding="utf-8-sig"))
MODULE = (ROOT / "infra" / "terraform" / "modules" / "iceberg_lakehouse" / "main.tf").read_text(encoding="utf-8")


def make_table():
    return IcebergTable.create(default_order_schema(), ("days(event_ts)",))


def sample_rows():
    return [
        {"order_id": "o1", "tenant_id": "t1", "event_ts": "2026-09-01T00:00:00Z", "amount": 10.0},
        {"order_id": "o2", "tenant_id": "t1", "event_ts": "2026-09-01T01:00:00Z", "amount": 20.0},
        {"order_id": "o3", "tenant_id": "t2", "event_ts": "2026-09-02T00:00:00Z", "amount": 30.0},
    ]


def small_files():
    return [
        DataFile(f"data/f{i}.parquet", "2026-09-01", 32 * 1024 * 1024, (f"o{i}",))
        for i in range(1, 7)
    ]


def test_contract_covers_iceberg_requirements():
    assert CONTRACT["table_format"] == "apache_iceberg"
    assert CONTRACT["format_version"] == 2
    assert CONTRACT["catalog"] == "aws_glue_data_catalog"
    assert CONTRACT["compaction_strategy"] == "binpack"
    assert CONTRACT["schema_evolution_policy"] == "additive_nullable_only"
    assert CONTRACT["commit_model"] == "optimistic_concurrency_base_snapshot"


def test_create_has_initial_snapshot():
    table = make_table()
    assert table.current.snapshot_id == 1
    assert table.current.operation == "create"
    assert table.query_snapshot() == []


def test_append_creates_snapshot_and_time_travel():
    table = make_table()
    before = table.current.snapshot_id
    row = sample_rows()[0]
    table.append([row], [DataFile("data/o1.parquet", "2026-09-01", 10, ("o1",))], base_snapshot_id=before)
    assert table.query_snapshot(before) == []
    assert table.query_snapshot() == [row]


def test_conflicting_write_is_rejected():
    table = make_table()
    base = table.current.snapshot_id
    table.append([sample_rows()[0]], [DataFile("data/a.parquet", "p", 10, ("o1",))], base_snapshot_id=base)
    with pytest.raises(CommitConflict):
        table.append([sample_rows()[1]], [DataFile("data/b.parquet", "p", 10, ("o2",))], base_snapshot_id=base)


def test_additive_nullable_schema_evolution_is_allowed():
    table = make_table()
    new_schema = default_order_schema()
    new_schema["currency"] = {"type": "string", "required": False}
    snap = table.evolve_schema(new_schema, base_snapshot_id=table.current.snapshot_id)
    assert snap.schema_id == 2
    assert "currency" in table.schemas[2]


def test_bad_type_change_is_rejected():
    table = make_table()
    new_schema = default_order_schema()
    new_schema["amount"] = {"type": "string", "required": True}
    with pytest.raises(InvalidEvolution):
        table.evolve_schema(new_schema, base_snapshot_id=table.current.snapshot_id)


def test_removed_field_is_rejected():
    table = make_table()
    new_schema = default_order_schema()
    del new_schema["amount"]
    with pytest.raises(InvalidEvolution):
        table.evolve_schema(new_schema, base_snapshot_id=table.current.snapshot_id)


def test_added_required_field_is_rejected():
    table = make_table()
    new_schema = default_order_schema()
    new_schema["currency"] = {"type": "string", "required": True}
    with pytest.raises(InvalidEvolution):
        table.evolve_schema(new_schema, base_snapshot_id=table.current.snapshot_id)


def test_partition_evolution_creates_new_spec_without_rewriting_old_snapshot():
    table = make_table()
    old_snapshot = table.current.snapshot_id
    snap = table.evolve_partition_spec(
        ("days(event_ts)", "bucket(16, tenant_id)"),
        base_snapshot_id=old_snapshot,
    )
    assert snap.partition_spec_id == 2
    assert table.snapshots[old_snapshot].partition_spec_id == 1
    assert table.partition_specs[2] == ("days(event_ts)", "bucket(16, tenant_id)")


def test_small_file_growth_is_detected():
    table = make_table()
    rows = [
        {"order_id": f"o{i}", "tenant_id": "t1", "event_ts": "2026-09-01T00:00:00Z", "amount": float(i)}
        for i in range(1, 7)
    ]
    table.append(rows, small_files(), base_snapshot_id=table.current.snapshot_id)
    metrics = table.file_metrics(512 * 1024 * 1024)
    assert metrics["file_count"] == 6
    assert metrics["small_file_count"] == 6
    assert metrics["small_file_ratio"] == 1.0


def test_compaction_reduces_files_and_preserves_query_results():
    table = make_table()
    rows = [
        {"order_id": f"o{i}", "tenant_id": "t1", "event_ts": "2026-09-01T00:00:00Z", "amount": float(i)}
        for i in range(1, 7)
    ]
    table.append(rows, small_files(), base_snapshot_id=table.current.snapshot_id)
    before = table.query_snapshot()
    before_files = len(table.current.files)
    table.compact(
        base_snapshot_id=table.current.snapshot_id,
        target_file_size_bytes=128 * 1024 * 1024,
        min_input_files=5,
    )
    assert len(table.current.files) < before_files
    assert reconcile_rows(before, table.query_snapshot())["passed"] is True


def test_compaction_threshold_prevents_false_success():
    table = make_table()
    row = sample_rows()[0]
    table.append([row], [DataFile("data/a.parquet", "p", 10, ("o1",))], base_snapshot_id=table.current.snapshot_id)
    with pytest.raises(InvalidEvolution):
        table.compact(
            base_snapshot_id=table.current.snapshot_id,
            target_file_size_bytes=128 * 1024 * 1024,
            min_input_files=5,
        )


def test_rollback_creates_new_snapshot_and_restores_prior_query_state():
    table = make_table()
    row1, row2 = sample_rows()[:2]
    s2 = table.append([row1], [DataFile("data/1.parquet", "p", 10, ("o1",))], base_snapshot_id=table.current.snapshot_id)
    table.append([row2], [DataFile("data/2.parquet", "p", 10, ("o2",))], base_snapshot_id=table.current.snapshot_id)
    rolled = table.rollback(s2.snapshot_id, base_snapshot_id=table.current.snapshot_id)
    assert rolled.snapshot_id > s2.snapshot_id
    assert rolled.operation == f"rollback_to_{s2.snapshot_id}"
    assert table.query_snapshot() == table.query_snapshot(s2.snapshot_id)


def test_snapshot_history_is_monotonic_and_auditable():
    table = make_table()
    table.append([sample_rows()[0]], [DataFile("data/1.parquet", "p", 10, ("o1",))], base_snapshot_id=table.current.snapshot_id)
    table.evolve_partition_spec(("days(event_ts)", "bucket(16, tenant_id)"), base_snapshot_id=table.current.snapshot_id)
    history = table.history()
    assert [h["snapshot_id"] for h in history] == [1, 2, 3]
    assert history[-1]["parent_snapshot_id"] == 2


def test_time_travel_is_immutable_after_later_commits():
    table = make_table()
    s2 = table.append([sample_rows()[0]], [DataFile("data/1.parquet", "p", 10, ("o1",))], base_snapshot_id=table.current.snapshot_id)
    old_rows = table.query_snapshot(s2.snapshot_id)
    table.append([sample_rows()[1]], [DataFile("data/2.parquet", "p", 10, ("o2",))], base_snapshot_id=table.current.snapshot_id)
    assert table.query_snapshot(s2.snapshot_id) == old_rows
    assert len(table.query_snapshot()) == 2


def test_terraform_declares_glue_iceberg_v2_catalog_table():
    for token in [
        'resource "aws_glue_catalog_database" "lakehouse"',
        'resource "aws_glue_catalog_table" "orders"',
        'open_table_format_input',
        'iceberg_input',
        'metadata_operation = "CREATE"',
        'version            = 2',
        'write.target-file-size-bytes',
    ]:
        assert token in MODULE


def test_terraform_declares_binpack_and_snapshot_retention_optimizers():
    assert 'resource "aws_glue_catalog_table_optimizer" "compaction"' in MODULE
    assert 'strategy        = "binpack"' in MODULE
    assert 'resource "aws_glue_catalog_table_optimizer" "retention"' in MODULE
    assert 'number_of_snapshots_to_retain' in MODULE
    assert 'clean_expired_files               = true' in MODULE
