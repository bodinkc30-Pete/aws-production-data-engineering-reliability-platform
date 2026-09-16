from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.monitoring.incident_ops import build_part8_scenario, classify_retry


def _scenario():
    return build_part8_scenario(ROOT)


def test_technical_and_data_status_are_separate():
    incident = _scenario()["incident_run"]
    assert incident["technical_status"] == "SUCCEEDED"
    assert incident["data_status"] == "FAIL"
    assert incident["publication_status"] == "BLOCKED"


def test_monitoring_metrics_cover_master_requirements():
    incident = _scenario()["incident_run"]
    expected = {
        "duration_seconds", "rows_read", "rows_written", "rows_rejected",
        "dq_pass_rate", "freshness_seconds", "retry_count", "failure_step",
        "error_type", "last_success_run_id",
    }
    assert expected.issubset(incident)


def test_missing_rate_drift_is_detected():
    scenario = _scenario()
    assert scenario["baseline_profile"]["missing_rate"] == 0.0
    assert scenario["baseline_profile"]["empty_rate"] == 0.0
    assert scenario["incident_profile"]["missing_rate"] > 0.0
    assert scenario["incident_profile"]["empty_rate"] > 0.0
    metrics = {item["metric"] for item in scenario["anomalies"]}
    assert {"missing_rate", "empty_rate"}.issubset(metrics)
    assert all(item["severity"] == "CRITICAL" for item in scenario["anomalies"])


def test_required_missing_field_is_no_retry():
    decision = classify_retry("REQUIRED_FIELD_MISSING")
    assert decision["retryable"] is False
    assert decision["max_retries"] == 0


def test_transient_failures_use_bounded_retry():
    for error_type in ["API_TIMEOUT", "HTTP_5XX", "DB_UNAVAILABLE", "THROTTLING"]:
        decision = classify_retry(error_type)
        assert decision["retryable"] is True
        assert decision["max_retries"] == 3


def test_recovery_does_not_infer_missing_business_fact():
    scenario = _scenario()
    assert "explicit corrected synthetic source record" in scenario["fix"]
    assert scenario["recovery_profile"]["missing_amount_count"] == 0


def test_recovery_reconciliation_passes():
    reconciliation = _scenario()["reconciliation"]
    assert reconciliation["passed"] is True
    assert reconciliation["source_rows"] == reconciliation["target_rows"] == 3
    assert reconciliation["source_amount"] == reconciliation["target_amount"] == "350.00"
    assert reconciliation["distinct_source_keys"] == reconciliation["distinct_target_keys"] == 3


def test_recovery_returns_to_publishable_state():
    recovery = _scenario()["recovery_run"]
    assert recovery["technical_status"] == "SUCCEEDED"
    assert recovery["data_status"] == "PASS"
    assert recovery["publication_status"] == "PUBLISHED"
    assert recovery["rows_rejected"] == 0
    assert recovery["dq_pass_rate"] == 1.0
