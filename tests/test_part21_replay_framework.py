
from pathlib import Path
import json

from src.replay.framework import (
    ReplayRequest,
    filter_scope,
    initial_state,
    reconcile_exact,
    run_replay,
    scopes_overlap,
    validate_request,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "replay_framework.json").read_text(encoding="utf-8-sig"))
MODULE = (ROOT / "infra" / "terraform" / "modules" / "replay_control" / "main.tf").read_text(encoding="utf-8-sig")


def source_rows():
    return [
        {"business_key": "A", "event_date": "2026-09-01", "amount": 10, "status": "PAID"},
        {"business_key": "B", "event_date": "2026-09-02", "amount": 20, "status": "PAID"},
        {"business_key": "C", "event_date": "2026-09-03", "amount": 0, "status": "VOID"},
        {"business_key": "D", "event_date": "2026-09-10", "amount": 40, "status": "PAID"},
    ]


def request(**kw):
    base = dict(replay_id="r-001", start_date="2026-09-01", end_date="2026-09-03", expected_checkpoint=100)
    base.update(kw)
    return ReplayRequest(**base)


def test_contract_covers_roadmap_controls():
    assert CONTRACT["scope_fields"] == ["start_date", "end_date", "keys"]
    assert CONTRACT["idempotency_key"] == "business_key"
    assert CONTRACT["checkpoint_policy"] == "compare_and_swap"
    assert "exact_rows" in CONTRACT["reconciliation"]


def test_wrong_date_range_is_rejected():
    errors = validate_request(request(start_date="2026-09-05", end_date="2026-09-01"))
    assert "wrong_date_range" in errors


def test_scope_filters_date_and_key():
    rows = filter_scope(source_rows(), request(keys=("B",)))
    assert [r["business_key"] for r in rows] == ["B"]


def test_overlapping_replay_is_rejected():
    ledger = [{"replay_id": "active-1", "start_date": "2026-09-02", "end_date": "2026-09-04", "keys": [], "status": "STARTED"}]
    state = initial_state(checkpoint=100, audit_ledger=ledger)
    out = run_replay(source_rows(), state, request())
    assert out["status"] == "REJECTED"
    assert "overlapping_replay" in out["reason"]


def test_disjoint_key_scopes_do_not_overlap():
    a = request(keys=("A",))
    b = request(replay_id="r-2", keys=("B",))
    assert scopes_overlap(a, b) is False


def test_replay_is_idempotent_by_business_key():
    state = initial_state({"A": {"business_key": "A", "event_date": "2026-09-01", "amount": 5, "status": "OLD"}}, checkpoint=100)
    first = run_replay(source_rows(), state, request())
    second = run_replay(source_rows(), first["state"], request(replay_id="r-002"))
    assert first["status"] == second["status"] == "COMMITTED"
    assert second["state"]["target_rows"] == first["state"]["target_rows"]
    assert len(second["state"]["target_rows"]) == 3


def test_partial_backfill_does_not_commit_target_or_checkpoint():
    state = initial_state(checkpoint=100)
    out = run_replay(source_rows(), state, request(), fail_after=1)
    assert out["status"] == "FAILED_PARTIAL"
    assert out["state"]["target_rows"] == {}
    assert out["state"]["checkpoint"] == 100
    assert out["state"]["audit_ledger"][-1]["status"] == "FAILED"


def test_stale_checkpoint_is_rejected():
    state = initial_state(checkpoint=101)
    out = run_replay(source_rows(), state, request(expected_checkpoint=100))
    assert out["status"] == "REJECTED"
    assert out["reason"] == ["stale_checkpoint"]


def test_checkpoint_override_never_rewinds_normal_checkpoint():
    state = initial_state(checkpoint=100)
    out = run_replay(source_rows(), state, request(checkpoint_override=20))
    assert out["status"] == "COMMITTED"
    assert out["state"]["checkpoint"] == 100
    assert out["state"]["audit_ledger"][-1]["checkpoint_after"] == 100


def test_exact_reconciliation_preserves_zero_as_observed_value():
    rows = {"C": {"business_key": "C", "event_date": "2026-09-03", "amount": 0, "status": "VOID"}}
    report = reconcile_exact(rows, rows)
    assert report["passed"] is True
    assert report["expected_amount"] == "0"


def test_reconciliation_detects_duplicate_or_extra_output():
    expected = {"A": {"amount": 10}}
    actual = {"A": {"amount": 10}, "A-copy": {"amount": 10}}
    report = reconcile_exact(expected, actual)
    assert report["passed"] is False
    assert report["extra_keys"] == ["A-copy"]


def test_success_audit_contains_exact_reconciliation_and_scope():
    out = run_replay(source_rows(), initial_state(checkpoint=100), request(keys=("A", "C")))
    audit = out["state"]["audit_ledger"][-1]
    assert audit["status"] == "COMMITTED"
    assert audit["selected_count"] == 2
    assert audit["reconciliation_passed"] is True


def test_replay_window_is_bounded():
    errors = validate_request(request(start_date="2026-01-01", end_date="2026-09-01"), max_replay_days=31)
    assert "replay_window_too_large" in errors


def test_terraform_has_audit_and_overlap_lock_tables():
    assert 'resource "aws_dynamodb_table" "audit"' in MODULE
    assert 'resource "aws_dynamodb_table" "locks"' in MODULE
    assert 'billing_mode                = "PAY_PER_REQUEST"' in MODULE
    assert "point_in_time_recovery" in MODULE


def test_terraform_has_bounded_protection_and_no_runtime_claim():
    assert 'deletion_protection_enabled = var.deletion_protection_enabled' in MODULE
    assert CONTRACT["persistent_resources_created"] is False
    assert CONTRACT["aws_runtime_status"].startswith("NOT_RUN")
