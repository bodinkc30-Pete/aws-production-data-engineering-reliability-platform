from pathlib import Path
import json, sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.reliability.failure_lab import run_failure_lab


EXPECTED = {
    "missing_s3_file",
    "empty_corrupt_csv",
    "missing_column",
    "schema_drift",
    "duplicate_payment",
    "duplicate_event",
    "late_event",
    "api_timeout_5xx",
    "db_unavailable",
    "iam_access_denied",
    "glue_job_failure",
    "spark_skew_oom",
    "redshift_failure",
    "partial_load",
    "slow_query",
    "reconciliation_mismatch",
    "silent_data_failure",
}


def _report():
    return run_failure_lab(ROOT)


def test_all_17_incident_classes_present():
    report = _report()
    assert report["incident_count"] == 17
    assert {x["slug"] for x in report["incidents"]} == EXPECTED


def test_all_incidents_detected():
    report = _report()
    assert report["all_incidents_detected"] is True
    assert report["passed"] is True


def test_signature_silent_failure_blocks_publication():
    report = _report()
    incident = next(x for x in report["incidents"] if x["slug"] == "silent_data_failure")
    assert incident["technical_status"] == "SUCCEEDED"
    assert incident["data_status"] == "FAIL"
    assert incident["publication_status"] == "BLOCKED"
    assert report["signature_silent_failure_passed"] is True


def test_missingness_coverage_15_cases():
    report = _report()
    assert report["missingness_fixture_count"] == 15
    assert report["missingness_coverage_passed"] is True


def test_service_simulations_are_disclosed():
    report = _report()
    sims = [x for x in report["incidents"] if x["execution_mode"] == "DETERMINISTIC_SERVICE_SIMULATION"]
    assert len(sims) == 6
    assert all(x["details"].get("simulation_disclosure") is True for x in sims)
    assert report["cloud_runtime_service_proof_pending"] is True


def test_slow_query_is_performance_incident_not_data_corruption():
    report = _report()
    incident = next(x for x in report["incidents"] if x["slug"] == "slow_query")
    assert incident["technical_status"] == "SUCCEEDED"
    assert incident["data_status"] == "PASS"
    assert incident["publication_status"] == "PUBLISHED"


def test_optional_null_fixture_not_false_positive():
    report = _report()
    item = next(x for x in report["missingness_coverage"] if x["fixture"].startswith("06_"))
    assert item["outcome"] == "PASS_VALID_OPTIONAL"
    assert item["detected"] is False
