from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / "evidence" / "part-06"

def load(name):
    return json.loads((E / name).read_text(encoding="utf-8-sig"))

def test_s3_incremental_runtime_evidence():
    d = load("s3_incremental_source_evidence.json")
    assert d["passed"] is True
    assert len(d["objects"]) == 4

def test_stepfunctions_execution_succeeded():
    d = load("orchestration_execution.json")
    assert d["status"] == "SUCCEEDED"
    assert d["output"]["publication"] == "PUBLISHED"

def test_eventbridge_schedule_wired_safely():
    d = load("schedule_evidence.json")
    assert d["schedule_expression"] == "rate(1 day)"
    assert d["target_count"] == 1
    assert d["state"] == "DISABLED"

def test_kinesis_streaming_validation():
    d = load("streaming_evidence.json")
    assert d["passed"] is True
    assert d["records_put"] == 3
    assert d["records_read"] == 3
    assert d["explicit_zero_event_count"] == 1

def test_aws_runtime_summary_passed():
    d = load("part6_aws_runtime_summary.json")
    assert d["passed"] is True
    assert d["orchestration_succeeded"] is True
    assert d["stream_records_validated"] is True

def test_authenticated_teardown_evidence_clean():
    d = load("aws_teardown_final.json")
    assert d["passed"] is True
    assert d["state_machine_remaining"] == 0
    assert d["event_rules_remaining"] == 0
    assert d["kinesis_stream_remaining"] == 0
    assert d["iam_roles_remaining"] == []
    assert d["part6_s3_temp_objects_remaining"] == []
    assert d["cleanup_errors"] == []
