from pathlib import Path
import json

from src.warehouse.workload import (
    MaterializedViewState,
    compare_workload,
    evaluate_mv_state,
    is_mv_candidate,
    mv_candidate_score,
    query_guard,
    refresh_mv,
    simulate_queue,
    tuning_outcome,
)

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config" / "redshift_workload.json").read_text(encoding="utf-8"))


def test_part27_config_contract():
    assert CFG["part"] == 27
    assert CFG["query_monitoring"]["action"] == "ABORT"
    assert CFG["slower_result_rule"] == "retain_and_report_do_not_hide"


def test_fresh_and_stale_mv_states():
    assert evaluate_mv_state(2, 2) == "FRESH"
    assert evaluate_mv_state(3, 2) == "STALE"


def test_refresh_failure_does_not_fake_freshness():
    state = refresh_mv(MaterializedViewState(3, 2), fail=True)
    assert not state.is_fresh
    assert evaluate_mv_state(3, 2, "FAILED") == "REFRESH_FAILED"


def test_successful_refresh_marks_fresh():
    state = refresh_mv(MaterializedViewState(3, 2))
    assert state.is_fresh
    assert state.refreshed_version == 3


def test_expensive_scan_is_aborted():
    assert query_guard(5_000_001, 1.0, max_rows=5_000_000, max_seconds=60) == "ABORT_MAX_SCAN_ROWS"


def test_long_query_is_aborted():
    assert query_guard(100, 60.1, max_rows=5_000_000, max_seconds=60) == "ABORT_MAX_EXECUTION_SECONDS"


def test_normal_query_is_allowed():
    assert query_guard(100, 1.0, max_rows=5_000_000, max_seconds=60) == "ALLOW"


def test_mv_candidate_score_rewards_repeat_high_scan_low_result():
    assert mv_candidate_score(frequency_per_day=20, rows_scanned=1_000_000, result_rows=100) == 200000.0
    assert is_mv_candidate(frequency_per_day=20, rows_scanned=1_000_000, result_rows=100)


def test_non_candidate_low_value_query():
    assert not is_mv_candidate(frequency_per_day=1, rows_scanned=100, result_rows=100)


def test_concurrency_spike_queues_when_slots_saturated():
    result = simulate_queue([250] * 16, 4)
    assert result["p95_queue_ms"] == 750.0
    assert result["max_queue_ms"] > 0


def test_concurrency_scaling_capacity_reduces_queue_time():
    result = compare_workload([250] * 16, 4, 4)
    assert result["queue_reduction_ms"] == 500.0
    assert result["with_concurrency_scaling_capacity"]["p95_queue_ms"] < result["primary_only"]["p95_queue_ms"]


def test_slower_tuning_result_is_retained():
    assert tuning_outcome(10.0, 12.0) == "SLOWER_RETAIN_RESULT"


def test_equal_tuning_result_is_retained():
    assert tuning_outcome(10.0, 10.0) == "EQUAL_RETAIN_RESULT"


def test_redshift_mv_sql_contains_refresh_and_auto_refresh_policy():
    sql = (ROOT / "sql" / "part-27" / "00_materialized_views.sql").read_text(encoding="utf-8").lower()
    assert "create materialized view" in sql
    assert "auto refresh no" in sql
    assert "refresh materialized view" in sql


def test_monitoring_sql_separates_queue_and_execution_time():
    sql = (ROOT / "sql" / "part-27" / "01_workload_monitoring.sql").read_text(encoding="utf-8").lower()
    assert "sys_query_history" in sql
    assert "queue_time" in sql
    assert "execution_time" in sql


def test_query_plan_comparison_uses_explain_and_mv_metadata():
    sql = (ROOT / "sql" / "part-27" / "02_query_plan_comparison.sql").read_text(encoding="utf-8").lower()
    assert sql.count("explain") >= 2
    assert "stv_mv_info" in sql


def test_runtime_evidence_passed():
    report = json.loads((ROOT / "evidence" / "part-27" / "duckdb_runtime.json").read_text(encoding="utf-8"))
    assert report["passed"] is True
    assert report["refresh_failure_rolled_back"] is True
    assert report["concurrency_spike"]["queue_reduction_ms"] > 0
