from pathlib import Path
import json

from src.query.athena_optimizer import (
    GIB,
    MIB,
    QuerySpec,
    build_demo_dataset,
    compact_files,
    enforce_workgroup_cutoff,
    estimate_scan_bytes,
    estimated_scan_cost_usd,
    file_size_report,
)

ROOT = Path(__file__).resolve().parents[1]


def test_contract_declares_projection_pruning_and_cost_controls():
    cfg = json.loads((ROOT / "config" / "athena_optimization.json").read_text())
    assert cfg["projection_enabled"] is True
    assert cfg["predicate_pushdown"] is True
    assert cfg["column_pruning"] is True
    assert cfg["bytes_scanned_cutoff_per_query"] == GIB
    assert cfg["persistent_resources_created"] is False


def test_demo_dataset_represents_sixty_partitions_and_small_files():
    ds = build_demo_dataset()
    assert len(ds.existing_partitions()) == 60
    report = file_size_report(ds)
    assert report["file_count"] == 240
    assert report["average_file_mib"] == 32.0


def test_partition_projection_contains_in_range_partition():
    ds = build_demo_dataset()
    assert ("2026-08-15", "ap-southeast-1") in ds.projected_partitions()


def test_partition_predicate_limits_scan_to_one_partition():
    ds = build_demo_dataset()
    q = QuerySpec(selected_columns=ds.columns, event_date="2026-08-15", region="ap-southeast-1")
    result = estimate_scan_bytes(ds, q)
    assert result["status"] == "OK"
    assert result["raw_partition_bytes"] == 128 * MIB
    assert result["files_opened"] == 4


def test_column_pruning_reduces_bytes_scanned():
    ds = build_demo_dataset()
    all_cols = QuerySpec(selected_columns=ds.columns, event_date="2026-08-15", region="ap-southeast-1")
    narrow = QuerySpec(selected_columns=("amount", "status"), event_date="2026-08-15", region="ap-southeast-1")
    assert estimate_scan_bytes(ds, narrow)["bytes_scanned"] < estimate_scan_bytes(ds, all_cols)["bytes_scanned"]


def test_predicate_pushdown_reduces_bytes_scanned():
    ds = build_demo_dataset()
    base = QuerySpec(selected_columns=("amount", "status"), event_date="2026-08-15", region="ap-southeast-1")
    pushed = QuerySpec(selected_columns=("amount", "status"), event_date="2026-08-15", region="ap-southeast-1", predicate_column="amount", predicate_block_fraction=0.25)
    assert abs(estimate_scan_bytes(ds, pushed)["bytes_scanned"] * 4 - estimate_scan_bytes(ds, base)["bytes_scanned"]) <= 4


def test_full_scan_is_blocked_by_workgroup_cutoff():
    ds = build_demo_dataset()
    q = QuerySpec(selected_columns=ds.columns)
    result = enforce_workgroup_cutoff(ds, q)
    assert result["status"] == "BYTES_CUTOFF_BLOCKED"
    assert result["bytes_scanned"] > GIB


def test_narrow_full_scan_is_flagged_even_below_cutoff():
    ds = build_demo_dataset()
    q = QuerySpec(selected_columns=("status",))
    result = enforce_workgroup_cutoff(ds, q)
    assert result["status"] == "FULL_SCAN_FLAGGED"
    assert result["bytes_scanned"] < GIB


def test_missing_projected_partition_is_not_reported_as_zero_rows():
    ds = build_demo_dataset()
    q = QuerySpec(selected_columns=("amount",), event_date="2026-09-01", region="ap-southeast-1")
    result = estimate_scan_bytes(ds, q)
    assert result["status"] == "MISSING_PARTITION"
    assert result["rows"] is None
    assert result["bytes_scanned"] == 0


def test_partition_outside_projection_range_is_explicit():
    ds = build_demo_dataset()
    q = QuerySpec(selected_columns=("amount",), event_date="2026-10-01", region="ap-southeast-1")
    result = estimate_scan_bytes(ds, q)
    assert result["status"] == "OUTSIDE_PROJECTION_RANGE"
    assert result["rows"] is None


def test_malformed_parquet_fails_instead_of_returning_zero():
    ds = build_demo_dataset(malformed_partition=("2026-08-15", "ap-southeast-1"))
    q = QuerySpec(selected_columns=("amount",), event_date="2026-08-15", region="ap-southeast-1")
    result = estimate_scan_bytes(ds, q)
    assert result["status"] == "MALFORMED_PARQUET"
    assert result["rows"] is None


def test_stale_catalog_metadata_blocks_query():
    ds = build_demo_dataset()
    q = QuerySpec(selected_columns=("amount",), event_date="2026-08-15", region="ap-southeast-1", expected_catalog_version=0)
    result = estimate_scan_bytes(ds, q)
    assert result["status"] == "STALE_CATALOG"


def test_catalog_refresh_version_can_be_required_explicitly():
    ds = build_demo_dataset()
    new_version = ds.refresh_catalog()
    q = QuerySpec(selected_columns=("amount",), event_date="2026-08-15", region="ap-southeast-1", expected_catalog_version=new_version)
    assert estimate_scan_bytes(ds, q)["status"] == "OK"


def test_compaction_reduces_file_count_to_target_strategy():
    ds = build_demo_dataset()
    compacted = compact_files(ds, target_mib=128)
    before = file_size_report(ds)
    after = file_size_report(compacted)
    assert before["file_count"] == 240
    assert after["file_count"] == 60
    assert after["average_file_mib"] == 128.0


def test_compaction_preserves_scan_bytes_but_reduces_duration_overhead():
    ds = build_demo_dataset()
    compacted = compact_files(ds, target_mib=128)
    q1 = QuerySpec(selected_columns=("amount", "status"), event_date="2026-08-15", region="ap-southeast-1", predicate_column="amount", predicate_block_fraction=0.25, expected_catalog_version=1)
    q2 = QuerySpec(selected_columns=("amount", "status"), event_date="2026-08-15", region="ap-southeast-1", predicate_column="amount", predicate_block_fraction=0.25, expected_catalog_version=2)
    before = estimate_scan_bytes(ds, q1)
    after = estimate_scan_bytes(compacted, q2)
    assert before["bytes_scanned"] == after["bytes_scanned"]
    assert before["files_opened"] == 4
    assert after["files_opened"] == 1
    assert after["estimated_duration_ms"] < before["estimated_duration_ms"]


def test_optimized_scan_cost_is_lower_than_full_scan_cost():
    ds = build_demo_dataset()
    full = estimate_scan_bytes(ds, QuerySpec(selected_columns=ds.columns))
    optimized = estimate_scan_bytes(ds, QuerySpec(selected_columns=("amount", "status"), event_date="2026-08-15", region="ap-southeast-1", predicate_column="amount", predicate_block_fraction=0.25))
    assert estimated_scan_cost_usd(optimized["bytes_scanned"]) < estimated_scan_cost_usd(full["bytes_scanned"])


def test_terraform_declares_projection_and_workgroup_cost_cutoff():
    tf = (ROOT / "infra" / "terraform" / "modules" / "athena_optimization" / "main.tf").read_text()
    assert '"projection.enabled"' in tf
    assert '"storage.location.template"' in tf
    assert "bytes_scanned_cutoff_per_query" in tf
    assert 'encryption_option = "SSE_KMS"' in tf


def test_ci_has_dedicated_part24_gate():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert "athena-optimization-policy:" in ci
    assert "tests/test_part24_athena_optimization.py" in ci
