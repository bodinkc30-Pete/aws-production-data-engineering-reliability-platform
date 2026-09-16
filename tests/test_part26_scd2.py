from dataclasses import replace
from pathlib import Path
import json

from src.warehouse.scd2 import (
    DimensionChange,
    SCD2Dimension,
    stable_surrogate,
)

ROOT = Path(__file__).resolve().parents[1]


def upsert(event_id, customer_id, ts, segment="RETAIL", kyc="PENDING", profile="ACTIVE", synthetic=False):
    return DimensionChange.build(
        event_id,
        customer_id,
        ts,
        "UPSERT",
        customer_segment=segment,
        kyc_status=kyc,
        profile_status=profile,
        is_synthetic=synthetic,
    )


def base_dimension():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00"))
    dim.apply(upsert("e2", "C001", "2026-03-01T00:00:00", "PREMIUM", "VERIFIED"))
    return dim


def test_contract_has_required_scd2_controls():
    contract = json.loads((ROOT / "config/redshift_scd2.json").read_text())
    assert contract["validity_model"] == "[effective_from,effective_to)"
    assert contract["delete_rule"] == "tombstone_history_row"
    assert contract["late_change_rule"] == "rebuild_affected_natural_key_timeline"


def test_forward_change_creates_two_versions():
    dim = base_dimension()
    rows = dim.history("C001")
    assert len(rows) == 2
    assert rows[0].effective_to == rows[1].effective_from
    assert rows[1].is_current


def test_late_change_splits_interval_without_changing_existing_surrogate_keys():
    dim = base_dimension()
    before = {r.source_event_id: r.customer_sk for r in dim.history("C001")}
    result = dim.apply(upsert("e3", "C001", "2026-02-01T00:00:00", "RETAIL", "VERIFIED"))
    after = {r.source_event_id: r.customer_sk for r in dim.history("C001")}
    assert result.status == "APPLIED_LATE_CHANGE"
    assert after["e1"] == before["e1"]
    assert after["e2"] == before["e2"]
    assert len(after) == 3


def test_duplicate_event_is_idempotent():
    dim = base_dimension()
    result = dim.apply(upsert("e2", "C001", "2026-03-01T00:00:00", "PREMIUM", "VERIFIED"))
    assert result.status == "DUPLICATE_EVENT_IGNORED"
    assert len(dim.history("C001")) == 2


def test_duplicate_logical_change_with_new_event_id_is_ignored():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00"))
    result = dim.apply(upsert("e2", "C001", "2026-01-01T00:00:00"))
    assert result.status == "DUPLICATE_CHANGE_IGNORED"
    assert len(dim.history("C001")) == 1


def test_same_effective_time_conflict_is_rejected():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00", "RETAIL"))
    result = dim.apply(upsert("e2", "C001", "2026-01-01T00:00:00", "PREMIUM"))
    assert result.status == "REJECTED"
    assert result.reason == "same_effective_time_conflict"


def test_event_id_payload_conflict_is_rejected():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00", "RETAIL"))
    result = dim.apply(upsert("e1", "C001", "2026-02-01T00:00:00", "PREMIUM"))
    assert result.status == "REJECTED"
    assert result.reason == "event_id_payload_conflict"


def test_no_change_event_is_ignored():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00", "RETAIL"))
    result = dim.apply(upsert("e2", "C001", "2026-02-01T00:00:00", "RETAIL"))
    assert result.status == "NO_CHANGE_IGNORED"
    assert len(dim.history("C001")) == 1


def test_delete_creates_current_tombstone_and_preserves_prior_attributes():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00", "RETAIL", "VERIFIED"))
    result = dim.apply(DimensionChange.build("e2", "C001", "2026-02-01T00:00:00", "DELETE"))
    rows = dim.history("C001")
    assert result.status == "APPLIED"
    assert rows[-1].is_current and rows[-1].is_deleted
    assert rows[-1].customer_segment == "RETAIL"
    assert dim.current_rows(include_deleted=False) == []


from datetime import timedelta


def test_overlap_detector_catches_malformed_history():
    dim = base_dimension()
    rows = dim.history("C001")
    malformed = [replace(rows[0], effective_to=rows[1].effective_from + timedelta(days=1)), rows[1]]
    assert dim.find_overlaps(malformed)


def test_normalized_history_has_no_overlap_and_one_current():
    dim = base_dimension()
    dim.apply(upsert("e3", "C001", "2026-02-01T00:00:00", "RETAIL", "VERIFIED"))
    result = dim.validate_history()
    assert result["passed"]
    assert len(dim.current_rows()) == 1


def test_null_attribute_is_preserved_not_converted_to_zero():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00", None, "VERIFIED"))
    row = dim.current_rows()[0]
    assert row.customer_segment is None


def test_upsert_requires_full_snapshot():
    dim = SCD2Dimension()
    change = DimensionChange.build("e1", "C001", "2026-01-01T00:00:00", "UPSERT", customer_segment="RETAIL")
    result = dim.apply(change)
    assert result.status == "REJECTED"
    assert result.reason == "upsert_requires_full_snapshot"


def test_stable_surrogate_is_deterministic_and_event_specific():
    assert stable_surrogate("C001", "e1") == stable_surrogate("C001", "e1")
    assert stable_surrogate("C001", "e1") != stable_surrogate("C001", "e2")


def test_repeated_delete_is_noop():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00"))
    dim.apply(DimensionChange.build("e2", "C001", "2026-02-01T00:00:00", "DELETE"))
    result = dim.apply(DimensionChange.build("e3", "C001", "2026-03-01T00:00:00", "DELETE"))
    assert result.status == "NO_CHANGE_IGNORED"
    assert len(dim.history("C001")) == 2


def test_source_to_target_reconciliation_accounts_for_duplicate():
    dim = base_dimension()
    dim.apply(upsert("e2", "C001", "2026-03-01T00:00:00", "PREMIUM", "VERIFIED"))
    recon = dim.reconciliation()
    assert recon["source_events_received"] == 3
    assert recon["canonical_events"] == recon["target_history_rows"] == 2
    assert recon["duplicate_or_noop_events"] == 1
    assert recon["passed"]


def test_redshift_sql_uses_transaction_dedup_merge_and_stable_bigint_hash():
    sql = (ROOT / "sql/part-26/01_apply_scd2_redshift.sql").read_text().lower()
    for token in ("begin transaction", "row_number()", "merge into", "fnv_hash", "lead(effective_at)", "end transaction"):
        assert token in sql


def test_redshift_sql_preserves_null_semantics_without_numeric_zero_coalesce():
    sql = "\n".join(p.read_text().lower() for p in (ROOT / "sql/part-26").glob("*.sql"))
    assert "coalesce(customer_segment, '<null>')" in sql
    assert "coalesce(kyc_status, '<null>')" in sql
    assert "coalesce(customer_segment, 0)" not in sql
    assert "coalesce(kyc_status, 0)" not in sql


def test_validation_sql_contains_overlap_current_and_reconciliation_checks():
    sql = (ROOT / "sql/part-26/02_validation_and_reconciliation.sql").read_text().lower()
    assert "overlap" in sql
    assert "current_count" in sql
    assert "canonical_source_events" in sql
    assert "active_current_rows" in sql
