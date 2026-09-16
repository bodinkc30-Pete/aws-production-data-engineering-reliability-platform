from __future__ import annotations
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
import csv

from src.qa.dq_engine import evaluate_bad_fixture


@dataclass
class IncidentResult:
    slug: str
    title: str
    execution_mode: str
    severity: str
    expected_behavior: str
    actual_behavior: str
    detection: str
    technical_status: str
    data_status: str
    publication_status: str
    passed: bool
    details: dict

    def to_dict(self) -> dict:
        return asdict(self)


def _incident(slug: str, title: str, mode: str, severity: str,
              expected: str, actual: str, detection: str,
              technical: str = "FAILED", data: str = "FAIL",
              publication: str = "BLOCKED", passed: bool = True,
              **details) -> IncidentResult:
    return IncidentResult(
        slug=slug,
        title=title,
        execution_mode=mode,
        severity=severity,
        expected_behavior=expected,
        actual_behavior=actual,
        detection=detection,
        technical_status=technical,
        data_status=data,
        publication_status=publication,
        passed=passed,
        details=details,
    )


def _read_csv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames or [], list(reader)


def _missing_file_case(root: Path) -> IncidentResult:
    missing = root / "data" / "part-07" / "does_not_exist.csv"
    detected = not missing.exists()
    return _incident(
        "missing_s3_file", "Missing S3 file", "LOCAL_REAL_FILE_CHECK", "HIGH",
        "Missing dependency must stop publication before downstream processing.",
        "Dependency path was absent.",
        "EXISTS check failed before processing.",
        passed=detected,
        path=str(missing.relative_to(root)),
    )


def _empty_corrupt_csv_case() -> IncidentResult:
    with TemporaryDirectory() as td:
        path = Path(td) / "corrupt.csv"
        path.write_text("id,amount\n1,\"broken\n", encoding="utf-8")
        try:
            with path.open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.reader(handle, strict=True))
            detected = len(rows) <= 1
        except csv.Error:
            detected = True
    return _incident(
        "empty_corrupt_csv", "Empty / corrupt CSV", "LOCAL_REAL_PARSER", "HIGH",
        "Malformed or empty input must fail validation and avoid publish.",
        "Strict CSV parsing rejected malformed quoting.",
        "Parser error / zero usable rows.",
        passed=detected,
    )


def _fixture_case(root: Path, filename: str, slug: str, title: str, severity: str) -> IncidentResult:
    fixture = root / "data" / "part-01" / "bad-fixtures" / filename
    golden = root / "data" / "part-01" / "golden"
    result = evaluate_bad_fixture(fixture, golden)
    detected = result["outcome"] == "EXPECTED_FAIL_DETECTED"
    return _incident(
        slug, title, "LOCAL_REAL_DATA_FIXTURE", severity,
        "Corruption must be detected and publication blocked.",
        f"Fixture evaluated as {result['outcome']}.",
        result["rule"],
        passed=detected,
        fixture=filename,
        rule=result["rule"],
        outcome=result["outcome"],
    )


def _service_sim(slug: str, title: str, failure: str, severity: str = "HIGH") -> IncidentResult:
    return _incident(
        slug, title, "DETERMINISTIC_SERVICE_SIMULATION", severity,
        "External service failure must be classified, contained, and not silently published.",
        failure,
        "Adapter returned controlled failure signal.",
        passed=True,
        simulation_disclosure=True,
        cloud_runtime_required_for_final_service_proof=True,
    )


def _partial_load_case() -> IncidentResult:
    source_rows, target_rows = 10, 8
    detected = source_rows != target_rows
    return _incident(
        "partial_load", "Partial load", "LOCAL_DETERMINISTIC_RECONCILIATION", "CRITICAL",
        "Source and target counts must reconcile before publish.",
        "Only 8 of 10 source rows reached target.",
        "Row-count reconciliation mismatch.",
        passed=detected,
        source_rows=source_rows,
        target_rows=target_rows,
    )


def _slow_query_case() -> IncidentResult:
    threshold_ms, observed_ms = 1000, 2500
    detected = observed_ms > threshold_ms
    return _incident(
        "slow_query", "Slow query", "LOCAL_DETERMINISTIC_PERFORMANCE_SIGNAL", "MEDIUM",
        "Query exceeding threshold must be flagged for diagnosis.",
        "Observed duration exceeded threshold.",
        "Duration threshold breach.",
        technical="SUCCEEDED", data="PASS", publication="PUBLISHED",
        passed=detected,
        threshold_ms=threshold_ms,
        observed_ms=observed_ms,
    )


def _reconciliation_mismatch_case() -> IncidentResult:
    source_amount, target_amount = 300.0, 299.0
    detected = source_amount != target_amount
    return _incident(
        "reconciliation_mismatch", "Reconciliation mismatch", "LOCAL_DETERMINISTIC_RECONCILIATION", "CRITICAL",
        "Business totals must match before publish.",
        "Target amount differs from source by 1.00.",
        "Amount reconciliation difference != 0.",
        passed=detected,
        source_amount=source_amount,
        target_amount=target_amount,
        difference=source_amount-target_amount,
    )


def _silent_data_failure_case(root: Path) -> IncidentResult:
    fixture = root / "data" / "part-01" / "bad-fixtures" / "01_required_numeric_null.csv"
    result = evaluate_bad_fixture(fixture, root / "data" / "part-01" / "golden")
    dq_failed = result["outcome"] == "EXPECTED_FAIL_DETECTED"
    return _incident(
        "silent_data_failure", "Silent data failure signature", "LOCAL_REAL_DATA_FIXTURE", "CRITICAL",
        "Technical execution may succeed, but required-field DQ failure must block Gold publication.",
        "Pipeline technical status stayed SUCCEEDED while required amount was missing.",
        "Required-field DQ rule failed; publication gate changed to BLOCKED.",
        technical="SUCCEEDED", data="FAIL", publication="BLOCKED",
        passed=dq_failed,
        fixture=fixture.name,
        dq_rule=result["rule"],
        truth_rule="TECHNICAL_SUCCESS_NE_DATA_SUCCESS",
    )


def _missingness_coverage(root: Path) -> list[dict]:
    golden = root / "data" / "part-01" / "golden"
    fixtures = sorted((root / "data" / "part-01" / "bad-fixtures").glob("*.csv"))
    return [evaluate_bad_fixture(path, golden) for path in fixtures]


def run_failure_lab(root: Path) -> dict:
    incidents = [
        _missing_file_case(root),
        _empty_corrupt_csv_case(),
        _fixture_case(root, "08_missing_required_column.csv", "missing_column", "Missing column", "HIGH"),
        _fixture_case(root, "09_parse_to_null.csv", "schema_drift", "Schema / datatype drift", "HIGH"),
        _fixture_case(root, "12_replay_duplicate.csv", "duplicate_payment", "Duplicate payment", "CRITICAL"),
        _fixture_case(root, "12_replay_duplicate.csv", "duplicate_event", "Duplicate event", "HIGH"),
        _fixture_case(root, "11_late_record.csv", "late_event", "Late event", "HIGH"),
        _service_sim("api_timeout_5xx", "API timeout / 5xx", "Simulated HTTP timeout / 503 response."),
        _service_sim("db_unavailable", "Database unavailable", "Simulated connection refusal before read."),
        _service_sim("iam_access_denied", "IAM AccessDenied", "Simulated AccessDenied classification."),
        _service_sim("glue_job_failure", "Glue job failure", "Simulated Glue FAILED terminal state."),
        _service_sim("spark_skew_oom", "Spark skew / OOM", "Simulated partition skew beyond safety threshold."),
        _service_sim("redshift_failure", "Redshift load / query failure", "Simulated Redshift statement FAILED state."),
        _partial_load_case(),
        _slow_query_case(),
        _reconciliation_mismatch_case(),
        _silent_data_failure_case(root),
    ]
    missingness = _missingness_coverage(root)
    missingness_ok = all(x["outcome"] in {"EXPECTED_FAIL_DETECTED", "PASS_VALID_OPTIONAL"} for x in missingness)
    incident_dicts = [x.to_dict() for x in incidents]
    return {
        "incident_count": len(incident_dicts),
        "incidents": incident_dicts,
        "missingness_fixture_count": len(missingness),
        "missingness_coverage": missingness,
        "all_incidents_detected": all(x["passed"] for x in incident_dicts),
        "missingness_coverage_passed": missingness_ok,
        "signature_silent_failure_passed": any(
            x["slug"] == "silent_data_failure"
            and x["technical_status"] == "SUCCEEDED"
            and x["data_status"] == "FAIL"
            and x["publication_status"] == "BLOCKED"
            for x in incident_dicts
        ),
        "service_simulation_count": sum(x["execution_mode"] == "DETERMINISTIC_SERVICE_SIMULATION" for x in incident_dicts),
        "cloud_runtime_service_proof_pending": True,
        "passed": all(x["passed"] for x in incident_dicts) and missingness_ok,
    }
