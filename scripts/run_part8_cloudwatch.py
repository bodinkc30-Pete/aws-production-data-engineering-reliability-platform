from __future__ import annotations
from pathlib import Path
import json, subprocess, time

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / "evidence" / "part-08"
PROFILE = "project06-deployer"
REGION = "ap-southeast-1"
LOG_GROUP = "/p09/part8/incident-lifecycle"
LOG_STREAM = "silent-data-failure"
ALARM = "p09-part8-data-success"
NAMESPACE = "Project09/Part8"


def run(*args, check=True):
    cmd = ["aws", *args, "--profile", PROFILE, "--region", REGION, "--no-cli-pager"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    return p


def awsj(*args, check=True):
    p = run(*args, check=check)
    return json.loads(p.stdout or "{}") if p.returncode == 0 else {"error": p.stderr, "returncode": p.returncode}


def put_log(message: dict[str, object]) -> None:
    payload = json.dumps([{"timestamp": int(time.time() * 1000), "message": json.dumps(message)}])
    run("logs", "put-log-events", "--log-group-name", LOG_GROUP, "--log-stream-name", LOG_STREAM, "--log-events", payload)


def put_data_success(value: int) -> None:
    metric = json.dumps([{
        "MetricName": "DataSuccess",
        "Value": value,
        "Unit": "Count",
        "StorageResolution": 1,
    }])
    run("cloudwatch", "put-metric-data", "--namespace", NAMESPACE, "--metric-data", metric)


def alarm_state() -> str:
    data = awsj("cloudwatch", "describe-alarms", "--alarm-names", ALARM)
    alarms = data.get("MetricAlarms", [])
    return alarms[0].get("StateValue", "MISSING") if alarms else "MISSING"


def wait_state(expected: str, timeout: int = 70) -> dict[str, object]:
    deadline = time.time() + timeout
    history = []
    while time.time() < deadline:
        state = alarm_state()
        history.append({"state": state, "observed_at_epoch": int(time.time())})
        if state == expected:
            return {"expected": expected, "observed": True, "history": history}
        time.sleep(5)
    return {"expected": expected, "observed": False, "history": history}


def cleanup() -> dict[str, object]:
    errors = []
    run("cloudwatch", "delete-alarms", "--alarm-names", ALARM, check=False)
    p = run("logs", "delete-log-group", "--log-group-name", LOG_GROUP, check=False)
    if p.returncode not in (0, 254):
        errors.append(p.stderr.strip())
    alarms = awsj("cloudwatch", "describe-alarms", "--alarm-name-prefix", "p09-part8")
    groups = awsj("logs", "describe-log-groups", "--log-group-name-prefix", "/p09/part8")
    return {
        "alarms_remaining": len(alarms.get("MetricAlarms", [])),
        "log_groups_remaining": len(groups.get("logGroups", [])),
        "cleanup_errors": errors,
    }


def main() -> int:
    EVID.mkdir(parents=True, exist_ok=True)
    sts = run("sts", "get-caller-identity", "--output", "json")
    if sts.returncode != 0:
        raise SystemExit("AWS authentication required")
    cleanup()
    created = {"log_group": False, "alarm": False}
    evidence: dict[str, object] = {"authenticated": True, "compute_resources_created": 0}
    try:
        run("logs", "create-log-group", "--log-group-name", LOG_GROUP)
        created["log_group"] = True
        run("logs", "put-retention-policy", "--log-group-name", LOG_GROUP, "--retention-in-days", "1")
        run("logs", "create-log-stream", "--log-group-name", LOG_GROUP, "--log-stream-name", LOG_STREAM)
        run(
            "cloudwatch", "put-metric-alarm",
            "--alarm-name", ALARM,
            "--namespace", NAMESPACE,
            "--metric-name", "DataSuccess",
            "--statistic", "Minimum",
            "--period", "10",
            "--evaluation-periods", "1",
            "--datapoints-to-alarm", "1",
            "--threshold", "1",
            "--comparison-operator", "LessThanThreshold",
            "--treat-missing-data", "notBreaching",
        )
        created["alarm"] = True
        incident_event = {
            "event": "INCIDENT_DETECTED",
            "technical_status": "SUCCEEDED",
            "data_status": "FAIL",
            "publication_status": "BLOCKED",
            "failure_step": "DATA_QUALITY_GATE",
            "error_type": "REQUIRED_FIELD_MISSING",
        }
        put_log(incident_event)
        put_data_success(0)
        alarm_evidence = wait_state("ALARM")
        evidence["incident_alarm"] = alarm_evidence
        recovery_event = {
            "event": "RECOVERY_VERIFIED",
            "technical_status": "SUCCEEDED",
            "data_status": "PASS",
            "publication_status": "PUBLISHED",
            "reconciliation": "PASS",
            "prevention_control": "REQUIRED_FIELD_DQ_GATE",
        }
        put_log(recovery_event)
        put_data_success(1)
        recovery_alarm = wait_state("OK")
        evidence["recovery_alarm"] = recovery_alarm
        logs = awsj("logs", "get-log-events", "--log-group-name", LOG_GROUP, "--log-stream-name", LOG_STREAM, "--start-from-head")
        evidence["log_events"] = [json.loads(item["message"]) for item in logs.get("events", [])]
        evidence["cloudwatch_metric"] = {"namespace": NAMESPACE, "metric": "DataSuccess", "high_resolution": True}
        evidence["alarm_name"] = ALARM
        evidence["passed"] = alarm_evidence["observed"] and recovery_alarm["observed"] and len(evidence["log_events"]) >= 2
        (EVID / "cloudwatch_runtime.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    finally:
        final = cleanup()
        final["passed"] = final["alarms_remaining"] == 0 and final["log_groups_remaining"] == 0 and not final["cleanup_errors"]
        (EVID / "cloudwatch_teardown.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
    print(json.dumps({"runtime_passed": evidence.get("passed"), "teardown": final}, indent=2))
    return 0 if evidence.get("passed") and final["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
