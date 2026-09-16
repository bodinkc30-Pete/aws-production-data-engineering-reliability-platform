from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / "evidence" / "part-08"
D = ROOT / "docs" / "part-08"


def _json(name):
    return json.loads((E / name).read_text(encoding="utf-8-sig"))


def test_runbook_contains_full_recovery_chain():
    text = (D / "RUNBOOK.md").read_text(encoding="utf-8-sig")
    required = ["Triage", "Retry decision", "Recovery", "Verification after recovery", "Prevention update", "Closure evidence"]
    assert all(item in text for item in required)


def test_retry_matrix_distinguishes_transient_and_deterministic():
    text = (D / "RETRY_CLASSIFICATION_MATRIX.md").read_text(encoding="utf-8-sig")
    assert "API_TIMEOUT | Yes | 3" in text
    assert "REQUIRED_FIELD_MISSING | No | 0" in text
    assert "IAM_ACCESS_DENIED | No | 0" in text


def test_cloudwatch_incident_alarm_and_recovery_ok():
    runtime = _json("cloudwatch_runtime.json")
    assert runtime["authenticated"] is True
    assert runtime["incident_alarm"]["observed"] is True
    assert runtime["recovery_alarm"]["observed"] is True
    assert runtime["incident_alarm"]["expected"] == "ALARM"
    assert runtime["recovery_alarm"]["expected"] == "OK"
    assert runtime["compute_resources_created"] == 0


def test_cloudwatch_logs_retain_incident_and_recovery():
    events = _json("cloudwatch_runtime.json")["log_events"]
    names = {item["event"] for item in events}
    assert {"INCIDENT_DETECTED", "RECOVERY_VERIFIED"}.issubset(names)


def test_cloudwatch_teardown_is_zero():
    teardown = _json("cloudwatch_teardown.json")
    assert teardown["passed"] is True
    assert teardown["alarms_remaining"] == 0
    assert teardown["log_groups_remaining"] == 0
    assert teardown["cleanup_errors"] == []
