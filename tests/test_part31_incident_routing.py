from __future__ import annotations

import json
import re
from pathlib import Path

from src.operations.incident_router import (
    IncidentEvent,
    IncidentLedger,
    build_alert_to_owner_timeline,
    classify_severity,
    controlled_remediation_proof,
    eventbridge_envelope,
    owner_for,
    record_retry_attempt,
    remediation_decision,
    route_incident,
    runbook_for,
    simulate_target_delivery,
)

ROOT = Path(__file__).resolve().parents[1]


def event(**kwargs):
    base = dict(
        event_id="evt-1", category="freshness", signal="FRESHNESS_BREACH",
        resource="orders", environment="prod",
    )
    base.update(kwargs)
    return IncidentEvent(**base)

def test_phase2_has_reached_part31_or_beyond():
    text = (ROOT / "config" / "phase2.yaml").read_text(encoding="utf-8-sig")
    match = re.search(r"current_extended_part:\s*(\d+)", text)
    assert match is not None
    assert int(match.group(1)) >= 31


def test_config_has_routing_and_remediation_boundaries():
    cfg = json.loads((ROOT / "config" / "incident_routing.json").read_text(encoding="utf-8-sig"))
    assert cfg["target_retry_attempts"] == 3
    assert "RETRY_HEALTH_CHECK" in cfg["safe_auto_actions"]
    assert "DELETE_DATA" in cfg["approval_required_actions"]
    assert cfg["persistent_resources_created"] is False


def test_security_incident_is_sev1():
    assert classify_severity(event(category="security", security_impact=True)) == "SEV1"


def test_data_loss_is_sev1():
    assert classify_severity(event(data_loss=True)) == "SEV1"


def test_pipeline_down_is_sev2():
    assert classify_severity(event(category="pipeline", pipeline_down=True)) == "SEV2"


def test_threshold_breach_is_sev3():
    assert classify_severity(event(observed_value=90.0, threshold=60.0, breach_detected=True)) == "SEV3"


def test_normal_event_is_sev4():
    assert classify_severity(event()) == "SEV4"

def test_owner_and_runbook_mapping():
    e = event(category="data_quality")
    assert owner_for(e) == "data-platform-oncall"
    assert runbook_for(e) == "runbooks/data-quality-incident.md"


def test_wrong_asserted_severity_is_blocked():
    ledger = IncidentLedger()
    result = route_incident(
        event(data_loss=True, asserted_severity="SEV4"), ledger, now_seconds=0,
    )
    assert result.status == "SEVERITY_MISMATCH_BLOCKED"
    assert result.severity == "SEV1"
    assert result.topic is None


def test_sev1_routes_to_critical_topic():
    result = route_incident(event(data_loss=True), IncidentLedger(), now_seconds=0)
    assert result.status == "ROUTED"
    assert result.topic == "sns:p09-incidents-critical"


def test_duplicate_alert_is_suppressed_within_cooldown():
    ledger = IncidentLedger()
    first = route_incident(event(observed_value=90, threshold=60, breach_detected=True), ledger, now_seconds=0)
    second = route_incident(event(event_id="evt-2", observed_value=90, threshold=60, breach_detected=True), ledger, now_seconds=30)
    assert first.status == "ROUTED"
    assert second.status == "SUPPRESSED_DUPLICATE"


def test_duplicate_can_route_after_cooldown():
    ledger = IncidentLedger()
    route_incident(event(observed_value=90, threshold=60, breach_detected=True), ledger, now_seconds=0)
    later = route_incident(event(event_id="evt-2", observed_value=90, threshold=60, breach_detected=True), ledger, now_seconds=301)
    assert later.status == "ROUTED"

def test_safe_action_can_auto_remediate():
    assert remediation_decision("RETRY_HEALTH_CHECK") == "AUTO_REMEDIATION_ALLOWED"


def test_risky_action_requires_human_approval():
    assert remediation_decision("DELETE_DATA") == "HUMAN_APPROVAL_REQUIRED"


def test_risky_action_with_approval_is_manual_not_auto():
    proof = controlled_remediation_proof("DELETE_DATA", human_approved=True)
    assert proof["decision"] == "APPROVED_MANUAL_EXECUTION"
    assert proof["auto_executed"] is False
    assert proof["risky_action_never_auto_executed"] is True


def test_unknown_action_is_blocked():
    assert remediation_decision("RUN_RANDOM_COMMAND") == "BLOCKED_UNKNOWN_ACTION"


def test_retry_storm_is_quarantined_at_threshold():
    ledger = IncidentLedger()
    fp = "abc"
    statuses = [record_retry_attempt(fp, ledger, retry_storm_threshold=4) for _ in range(4)]
    assert statuses[:3] == ["RETRY_ALLOWED"] * 3
    assert statuses[3] == "RETRY_STORM_QUARANTINED"


def test_target_delivery_succeeds_within_retry_budget():
    result = simulate_target_delivery(failures_before_success=2, max_attempts=3)
    assert result == {"status": "DELIVERED", "attempts": 3, "dlq": False}


def test_target_delivery_exhaustion_goes_to_dlq():
    result = simulate_target_delivery(failures_before_success=9, max_attempts=3)
    assert result == {"status": "TARGET_DELIVERY_EXHAUSTED", "attempts": 3, "dlq": True}

def test_eventbridge_envelope_contains_routing_metadata():
    e = event(data_loss=True)
    envelope = eventbridge_envelope(e, classify_severity(e))
    assert envelope["detail-type"] == "P09 Data Platform Incident"
    assert envelope["detail"]["severity"] == "SEV1"
    assert envelope["detail"]["owner"] == "data-platform-oncall"


def test_alert_to_owner_timeline_reaches_route_ready():
    e = event(observed_value=90, threshold=60, breach_detected=True)
    result = route_incident(e, IncidentLedger(), now_seconds=0)
    timeline = build_alert_to_owner_timeline(e, result)
    assert [item["state"] for item in timeline] == [
        "EVENT_ACCEPTED",
        "SEVERITY_CLASSIFIED",
        "OWNER_ASSIGNED",
        "RUNBOOK_ATTACHED",
        "SNS_ROUTE_READY",
    ]
    assert timeline[-1]["at_ms"] == 80


def test_terraform_design_has_eventbridge_sns_retry_and_dlq():
    text = (ROOT / "infra" / "terraform" / "modules" / "incident_routing" / "main.tf").read_text(encoding="utf-8-sig")
    for token in [
        "aws_cloudwatch_event_bus", "aws_cloudwatch_event_rule",
        "aws_cloudwatch_event_target", "aws_sns_topic", "retry_policy",
        "dead_letter_config", "aws_sqs_queue", "events.amazonaws.com",
    ]:
        assert token in text


def test_ci_contains_part31_gate():
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    assert "incident-routing-policy:" in text
    assert "tests/test_part31_incident_routing.py" in text
