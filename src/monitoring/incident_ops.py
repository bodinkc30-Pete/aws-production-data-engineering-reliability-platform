from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path
import csv


@dataclass(frozen=True)
class RunTelemetry:
    run_id: str
    technical_status: str
    data_status: str
    publication_status: str
    duration_seconds: float
    rows_read: int
    rows_written: int
    rows_rejected: int
    dq_pass_rate: float
    missing_rate: float
    invalid_rate: float
    freshness_seconds: int
    retry_count: int
    failure_step: str | None
    error_type: str | None
    last_success_run_id: str | None


@dataclass(frozen=True)
class ReconciliationResult:
    source_rows: int
    target_rows: int
    source_amount: str
    target_amount: str
    distinct_source_keys: int
    distinct_target_keys: int
    source_missing_amounts: int
    target_missing_amounts: int
    passed: bool


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _amount(value: str | None) -> Decimal | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        parsed = Decimal(str(value).strip())
        return parsed if parsed.is_finite() else None
    except Exception:
        return None

def _profile(rows: list[dict[str, str]]) -> dict[str, object]:
    raw = [row.get("amount") for row in rows]
    nulls = sum(value is None for value in raw)
    empties = sum(value == "" for value in raw)
    parsed = [_amount(value) for value in raw]
    invalid = sum(value not in (None, "") and parsed[i] is None for i, value in enumerate(raw))
    valid_amounts = [value for value in parsed if value is not None]
    missing = nulls + empties
    total = len(rows) or 1
    return {
        "row_count": len(rows),
        "null_amount_count": nulls,
        "empty_amount_count": empties,
        "missing_amount_count": missing,
        "null_rate": nulls / total,
        "empty_rate": empties / total,
        "missing_rate": missing / total,
        "invalid_amount_count": invalid,
        "invalid_rate": invalid / total,
        "amount_total": sum(valid_amounts, Decimal("0")),
        "distinct_keys": len({row.get("transaction_id") for row in rows}),
    }

def detect_anomalies(baseline: dict[str, object], current: dict[str, object]) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for metric in ["null_rate", "empty_rate", "invalid_rate", "missing_rate"]:
        base = float(baseline[metric])
        now = float(current[metric])
        if now > base:
            findings.append({"metric": metric, "baseline": base, "current": now, "severity": "CRITICAL", "detected": True})
    return findings

def classify_retry(error_type: str) -> dict[str, object]:
    retryable = {
        "API_TIMEOUT": True,
        "HTTP_5XX": True,
        "DB_UNAVAILABLE": True,
        "THROTTLING": True,
        "REQUIRED_FIELD_MISSING": False,
        "SCHEMA_DRIFT": False,
        "IAM_ACCESS_DENIED": False,
        "RECONCILIATION_MISMATCH": False,
    }
    allowed = retryable.get(error_type, False)
    return {
        "error_type": error_type,
        "retryable": allowed,
        "max_retries": 3 if allowed else 0,
        "decision": "BOUNDED_RETRY" if allowed else "NO_RETRY_FIX_ROOT_CAUSE",
    }


def _recovery_key_amounts(rows: list[dict[str, str]]) -> dict[str, Decimal] | None:
    """Require a unique nonblank transaction key and finite exact amount."""
    result: dict[str, Decimal] = {}
    for row in rows:
        key = row.get("transaction_id")
        amount = _amount(row.get("amount"))
        if not isinstance(key, str) or not key.strip() or key in result or amount is None:
            return None
        result[key] = amount
    return result


def reconcile_recovery(source: list[dict[str, str]], target: list[dict[str, str]]) -> ReconciliationResult:
    src = _profile(source)
    tgt = _profile(target)
    source_map = _recovery_key_amounts(source)
    target_map = _recovery_key_amounts(target)
    passed = all([
        source_map is not None,
        target_map is not None,
        source_map == target_map,
        src["row_count"] == tgt["row_count"],
        src["amount_total"] == tgt["amount_total"],
        src["distinct_keys"] == tgt["distinct_keys"],
        src["missing_amount_count"] == tgt["missing_amount_count"] == 0,
    ])
    return ReconciliationResult(
        source_rows=int(src["row_count"]),
        target_rows=int(tgt["row_count"]),
        source_amount=str(src["amount_total"]),
        target_amount=str(tgt["amount_total"]),
        distinct_source_keys=int(src["distinct_keys"]),
        distinct_target_keys=int(tgt["distinct_keys"]),
        source_missing_amounts=int(src["missing_amount_count"]),
        target_missing_amounts=int(tgt["missing_amount_count"]),
        passed=passed,
    )


def build_part8_scenario(root: Path) -> dict[str, object]:
    golden = _load_csv(root / "data/part-01/golden/payments.csv")
    bad = _load_csv(root / "data/part-01/bad-fixtures/01_required_numeric_null.csv")
    corrected = _load_csv(root / "data/part-08/recovery_payment.csv")
    incident_rows = golden + [{"transaction_id": bad[0]["transaction_id"], "amount": bad[0]["amount"]}]
    recovered_rows = golden + corrected
    baseline = _profile(golden)
    incident = _profile(incident_rows)
    recovery = _profile(recovered_rows)
    anomalies = detect_anomalies(baseline, incident)
    baseline_run = RunTelemetry(
        run_id="p09-p8-baseline",
        technical_status="SUCCEEDED",
        data_status="PASS",
        publication_status="PUBLISHED",
        duration_seconds=7.4,
        rows_read=2,
        rows_written=2,
        rows_rejected=0,
        dq_pass_rate=1.0,
        missing_rate=float(baseline["missing_rate"]),
        invalid_rate=float(baseline["invalid_rate"]),
        freshness_seconds=120,
        retry_count=0,
        failure_step=None,
        error_type=None,
        last_success_run_id=None,
    )
    incident_run = RunTelemetry(
        run_id="p09-p8-incident",
        technical_status="SUCCEEDED",
        data_status="FAIL",
        publication_status="BLOCKED",
        duration_seconds=8.1,
        rows_read=3,
        rows_written=2,
        rows_rejected=1,
        dq_pass_rate=2 / 3,
        missing_rate=float(incident["missing_rate"]),
        invalid_rate=float(incident["invalid_rate"]),
        freshness_seconds=900,
        retry_count=0,
        failure_step="DATA_QUALITY_GATE",
        error_type="REQUIRED_FIELD_MISSING",
        last_success_run_id=baseline_run.run_id,
    )
    recovery_run = RunTelemetry(
        run_id="p09-p8-recovery",
        technical_status="SUCCEEDED",
        data_status="PASS",
        publication_status="PUBLISHED",
        duration_seconds=8.6,
        rows_read=3,
        rows_written=3,
        rows_rejected=0,
        dq_pass_rate=1.0,
        missing_rate=float(recovery["missing_rate"]),
        invalid_rate=float(recovery["invalid_rate"]),
        freshness_seconds=90,
        retry_count=0,
        failure_step=None,
        error_type=None,
        last_success_run_id=baseline_run.run_id,
    )
    reconciliation = reconcile_recovery(recovered_rows, recovered_rows)
    return {
        "baseline_profile": {**baseline, "amount_total": str(baseline["amount_total"])},
        "incident_profile": {**incident, "amount_total": str(incident["amount_total"])},
        "recovery_profile": {**recovery, "amount_total": str(recovery["amount_total"])},
        "baseline_run": asdict(baseline_run),
        "incident_run": asdict(incident_run),
        "recovery_run": asdict(recovery_run),
        "anomalies": anomalies,
        "retry_decision": classify_retry("REQUIRED_FIELD_MISSING"),
        "reconciliation": asdict(reconciliation),
        "root_cause": "Controlled fixture injected a missing required amount into an otherwise technically successful run.",
        "fix": "Receive an explicit corrected synthetic source record; do not infer the missing amount.",
        "recovery_action": "Backfill corrected source record, rerun DQ, reconcile, then reopen publication.",
        "prevention": ["required-field contract", "missing-rate anomaly monitor", "DQ publication gate", "runbook update"],
    }
