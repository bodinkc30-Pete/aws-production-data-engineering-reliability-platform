from datetime import date
from pathlib import Path

from src.orchestration.policy import (
    TaskPolicy,
    downstream_status,
    missed_schedules,
    pool_waves,
    simulate_task,
    validate_backfill_window,
)

ROOT = Path(__file__).resolve().parents[1]


def test_phase2_has_progressed_through_part29():
    text = (ROOT / "config" / "phase2.yaml").read_text(encoding="utf-8-sig")
    line = next(line for line in text.splitlines() if line.startswith("current_extended_part:"))
    assert int(line.split(":", 1)[1].strip()) >= 29


def test_config_targets_mwaa_airflow_331():
    text = (ROOT / "config" / "airflow_orchestration.json").read_text(encoding="utf-8-sig")
    assert '"airflow_version": "3.3.1"' in text
    assert '"mwaa_amazon_provider_version": "9.34.0"' in text


def test_dag_has_required_dependency_tasks():
    text = (ROOT / "dags" / "part29_p09_pipeline.py").read_text(encoding="utf-8-sig")
    for task_id in ["validate_params", "source_ready", "ingest", "transform", "data_quality", "reconcile", "publish"]:
        assert f'task_id="{task_id}"' in text


def test_dag_has_schedule_and_concurrency_limits():
    text = (ROOT / "dags" / "part29_p09_pipeline.py").read_text(encoding="utf-8-sig")
    assert 'schedule="0 2 * * *"' in text
    assert "max_active_runs=1" in text
    assert "max_active_tasks=4" in text
    assert 'pool=POOL' in text


def test_requirements_pin_mwaa_compatible_versions():
    text = (ROOT / "requirements" / "part29-mwaa.txt").read_text(encoding="utf-8-sig")
    assert "constraints-3.3.1/constraints-3.12.txt" in text
    assert "apache-airflow==3.3.1" in text
    assert "apache-airflow-providers-amazon[aiobotocore]==9.34.0" in text


def test_transient_failure_retries_then_recovers():
    result = simulate_task(TaskPolicy("ingest", retries=2), "TIMEOUT", recover_on_attempt=2)
    assert result.status == "SUCCESS"
    assert result.attempts == 2
    assert result.retryable is True


def test_transient_failure_exhausts_retry_budget():
    result = simulate_task(TaskPolicy("ingest", retries=2), "THROTTLED")
    assert result.status == "FAILED"
    assert result.attempts == 3
    assert result.retryable is True


def test_deterministic_data_failure_does_not_retry():
    result = simulate_task(TaskPolicy("data_quality", retries=2), "DQ_FAILED")
    assert result.status == "FAILED"
    assert result.attempts == 1
    assert result.retryable is False


def test_upstream_failure_blocks_downstream():
    assert downstream_status("FAILED") == "UPSTREAM_BLOCKED"
    assert downstream_status("SUCCESS") == "READY"


def test_missed_schedule_detected():
    missing = missed_schedules(
        date(2026, 9, 10),
        date(2026, 9, 12),
        [date(2026, 9, 10), date(2026, 9, 12)],
    )
    assert missing == [date(2026, 9, 11)]


def test_backfill_overlap_rejected():
    status = validate_backfill_window(
        date(2026, 9, 10),
        date(2026, 9, 12),
        [(date(2026, 9, 11), date(2026, 9, 13))],
    )
    assert status == "REJECT_OVERLAP"


def test_non_overlapping_backfill_is_accepted():
    status = validate_backfill_window(
        date(2026, 9, 1),
        date(2026, 9, 3),
        [(date(2026, 9, 10), date(2026, 9, 12))],
    )
    assert status == "ACCEPTED"


def test_invalid_backfill_range_rejected():
    assert validate_backfill_window(date(2026, 9, 3), date(2026, 9, 1), []) == "INVALID_RANGE"


def test_pool_capacity_creates_bounded_waves():
    waves = pool_waves([1, 2, 1, 2], capacity=2)
    assert waves == [[1], [2], [1], [2]]


def test_pool_allows_parallel_light_tasks():
    waves = pool_waves([1, 1, 1], capacity=2)
    assert waves == [[1, 1], [1]]


def test_aws_operator_contract_lists_required_services():
    text = (ROOT / "src" / "orchestration" / "mwaa_compat.py").read_text(encoding="utf-8-sig")
    for token in ["S3KeySensor", "GlueJobOperator", "AthenaOperator", "RedshiftDataOperator"]:
        assert token in text


def test_runtime_claim_does_not_overclaim_mwaa():
    import json

    config = json.loads((ROOT / "config" / "airflow_orchestration.json").read_text(encoding="utf-8-sig"))
    assert config["mwaa_runtime_status"].startswith("NOT_RUN")
    assert config["persistent_resources_created"] is False
    assert "authenticated" not in config["portfolio_claim"].lower()
