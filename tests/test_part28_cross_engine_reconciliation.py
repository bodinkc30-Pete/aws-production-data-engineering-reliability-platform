from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path

from src.reconciliation.cross_engine import (
    build_snapshot,
    canonical_hash,
    reconcile_engines,
    reconcile_pair,
)

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "config" / "cross_engine_reconciliation.json").read_text(encoding="utf-8"))
PARTITIONS = ["2026-09-01", "2026-09-02"]
BASE = [
    {"transaction_id": "T001", "business_date": "2026-09-01", "amount": Decimal("10.00"), "semantic_state": "SYNTHETIC", "status": "SETTLED", "is_synthetic": True},
    {"transaction_id": "T002", "business_date": "2026-09-01", "amount": Decimal("0.00"), "semantic_state": "ZERO", "status": "SETTLED", "is_synthetic": True},
    {"transaction_id": "T003", "business_date": "2026-09-02", "amount": None, "semantic_state": "MISSING", "status": "PENDING", "is_synthetic": True},
]


def changed(key, **updates):
    rows = deepcopy(BASE)
    for row in rows:
        if row["transaction_id"] == key:
            row.update(updates)
    return rows


def test_contract_contains_required_controls():
    assert POLICY["reference_engine"] == "s3_parquet"
    assert POLICY["amount_abs_tolerance"] == "0.01"
    assert POLICY["null_zero_policy"] == "DISTINCT_SEMANTIC_STATES"


def test_snapshot_tracks_rows_keys_amount_hash_and_semantics():
    snap = build_snapshot(BASE, POLICY, PARTITIONS)
    assert snap["row_count"] == 3
    assert snap["distinct_key_count"] == 3
    assert snap["amount_sum"] == "10.00"
    assert snap["semantic_state_counts"]["ZERO"] == 1
    assert len(snap["hashes"]) == 3


def test_canonical_hash_is_stable_across_decimal_representations():
    left = deepcopy(BASE[0])
    right = deepcopy(BASE[0])
    right["amount"] = "10.000"
    assert canonical_hash(left, POLICY) == canonical_hash(right, POLICY)


def test_subcent_representation_drift_normalizes_to_currency_scale():
    candidate = changed("T001", amount=Decimal("10.004"))
    assert reconcile_pair(BASE, candidate, POLICY, PARTITIONS, PARTITIONS)["passed"]


def test_exact_pair_passes():
    result = reconcile_pair(BASE, deepcopy(BASE), POLICY, PARTITIONS, PARTITIONS)
    assert result["passed"]
    assert result["drilldown"] == []


def test_missing_partition_blocks_reconciliation():
    result = reconcile_pair(BASE, deepcopy(BASE), POLICY, PARTITIONS, ["2026-09-01"])
    assert not result["passed"]
    assert result["missing_partitions"] == ["2026-09-02"]


def test_duplicate_warehouse_row_is_detected():
    result = reconcile_pair(BASE, deepcopy(BASE) + [deepcopy(BASE[0])], POLICY, PARTITIONS, PARTITIONS)
    assert not result["passed"]
    assert result["candidate"]["duplicate_keys"] == ["T001"]


def test_amount_mismatch_is_detected():
    result = reconcile_pair(BASE, changed("T001", amount=Decimal("10.50")), POLICY, PARTITIONS, PARTITIONS)
    assert not result["passed"]
    assert "T001" in result["amount_mismatches"]
    assert "T001" in result["hash_mismatches"]


def test_null_vs_zero_mismatch_is_not_tolerated():
    candidate = changed("T003", amount=Decimal("0.00"), semantic_state="ZERO")
    result = reconcile_pair(BASE, candidate, POLICY, PARTITIONS, PARTITIONS)
    assert not result["passed"]
    assert result["null_zero_mismatches"] == ["T003"]


def test_semantic_state_mismatch_fails_even_when_amount_matches():
    candidate = changed("T002", semantic_state="UNKNOWN")
    result = reconcile_pair(BASE, candidate, POLICY, PARTITIONS, PARTITIONS)
    assert not result["passed"]
    assert result["semantic_mismatches"] == ["T002"]


def test_missing_key_is_drilled_down():
    candidate = [row for row in deepcopy(BASE) if row["transaction_id"] != "T001"]
    result = reconcile_pair(BASE, candidate, POLICY, PARTITIONS, PARTITIONS)
    assert not result["passed"]
    assert result["missing_keys"] == ["T001"]


def test_extra_key_is_drilled_down():
    extra = deepcopy(BASE[0])
    extra["transaction_id"] = "T999"
    result = reconcile_pair(BASE, deepcopy(BASE) + [extra], POLICY, PARTITIONS, PARTITIONS)
    assert not result["passed"]
    assert result["extra_keys"] == ["T999"]


def test_status_change_is_hash_mismatch_even_if_amount_same():
    result = reconcile_pair(BASE, changed("T001", status="REVERSED"), POLICY, PARTITIONS, PARTITIONS)
    assert not result["passed"]
    assert result["hash_mismatches"] == ["T001"]


def test_three_engine_matrix_passes_when_truth_matches():
    rows = {"s3_parquet": deepcopy(BASE), "athena_equivalent": deepcopy(BASE), "redshift_equivalent": deepcopy(BASE)}
    manifests = {engine: PARTITIONS for engine in rows}
    result = reconcile_engines(rows, POLICY, manifests)
    assert result["passed"]
    assert set(result["matrix"]) == set(rows)


def test_three_engine_matrix_fails_on_redshift_duplicate():
    rows = {"s3_parquet": deepcopy(BASE), "athena_equivalent": deepcopy(BASE), "redshift_equivalent": deepcopy(BASE) + [deepcopy(BASE[0])]}
    manifests = {engine: PARTITIONS for engine in rows}
    result = reconcile_engines(rows, POLICY, manifests)
    assert not result["passed"]
    assert not result["comparisons"]["redshift_equivalent"]["passed"]


def test_recovery_to_reference_truth_clears_drilldown():
    broken = changed("T003", amount=Decimal("0.00"), semantic_state="ZERO")
    assert not reconcile_pair(BASE, broken, POLICY, PARTITIONS, PARTITIONS)["passed"]
    fixed = reconcile_pair(BASE, deepcopy(BASE), POLICY, PARTITIONS, PARTITIONS)
    assert fixed["passed"] and fixed["drilldown"] == []


def test_runtime_script_uses_pyarrow_and_duckdb_paths():
    text = (ROOT / "scripts" / "run_part28_cross_engine_runtime.py").read_text(encoding="utf-8")
    assert "pyarrow.parquet" in text
    assert "read_parquet" in text
    assert "redshift_fact_transaction" in text


def test_athena_sql_has_row_key_amount_and_hash_evidence():
    text = (ROOT / "sql" / "part-28" / "athena_reconciliation.sql").read_text(encoding="utf-8").lower()
    assert "count(distinct transaction_id)" in text
    assert "sum(amount)" in text
    assert "sha256" in text


def test_redshift_sql_uses_sha2_256_and_preserves_null():
    text = (ROOT / "sql" / "part-28" / "redshift_reconciliation.sql").read_text(encoding="utf-8").lower()
    assert "sha2(" in text and "256" in text
    assert "when amount is null then '<null>'" in text


def test_contract_does_not_claim_authenticated_aws_runtime():
    assert POLICY["aws_runtime_status"] == "NOT_RUN_SESSION_EXPIRED_COST_NOT_APPROVED"
    assert POLICY["persistent_resources_created"] is False
