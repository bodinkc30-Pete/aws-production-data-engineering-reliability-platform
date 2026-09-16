from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Any

SEVERITY_ORDER = {"SEV1": 1, "SEV2": 2, "SEV3": 3, "SEV4": 4}
SAFE_AUTO_ACTIONS = {
    "RETRY_HEALTH_CHECK",
    "REFRESH_METADATA_CACHE",
    "OPEN_INCIDENT_TICKET",
}
APPROVAL_REQUIRED_ACTIONS = {
    "REPLAY_PRODUCTION_DATA",
    "REDRIVE_DLQ",
    "ALTER_SCHEMA",
    "DELETE_DATA",
    "APPLY_TERRAFORM",
    "DISABLE_SECURITY_CONTROL",
}
OWNER_BY_CATEGORY = {
    "data_quality": "data-platform-oncall",
    "freshness": "data-platform-oncall",
    "pipeline": "platform-oncall",
    "infrastructure": "platform-oncall",
    "security": "security-oncall",
}
RUNBOOK_BY_CATEGORY = {
    "data_quality": "runbooks/data-quality-incident.md",
    "freshness": "runbooks/freshness-breach.md",
    "pipeline": "runbooks/pipeline-failure.md",
    "infrastructure": "runbooks/platform-dependency.md",
    "security": "runbooks/security-escalation.md",
}

@dataclass(frozen=True)
class IncidentEvent:
    event_id: str
    category: str
    signal: str
    resource: str
    environment: str
    observed_value: float | None = None
    threshold: float | None = None
    breach_detected: bool = False
    data_loss: bool = False
    customer_impact: bool = False
    security_impact: bool = False
    pipeline_down: bool = False
    repeated_count: int = 1
    asserted_severity: str | None = None
    requested_action: str | None = None


@dataclass(frozen=True)
class RouteResult:
    status: str
    severity: str
    owner: str
    runbook: str
    topic: str | None
    fingerprint: str
    remediation_status: str
    reason: str | None = None


@dataclass
class IncidentLedger:
    last_notified_at: dict[str, int] = field(default_factory=dict)
    retry_counts: dict[str, int] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)

def classify_severity(event: IncidentEvent) -> str:
    if event.security_impact or event.data_loss:
        return "SEV1"
    if event.customer_impact or event.pipeline_down:
        return "SEV2"
    if event.breach_detected or event.repeated_count >= 3:
        return "SEV3"
    return "SEV4"


def owner_for(event: IncidentEvent) -> str:
    return OWNER_BY_CATEGORY.get(event.category, "platform-oncall")


def runbook_for(event: IncidentEvent) -> str:
    return RUNBOOK_BY_CATEGORY.get(event.category, "runbooks/general-incident.md")


def topic_for(severity: str) -> str:
    if severity in {"SEV1", "SEV2"}:
        return "sns:p09-incidents-critical"
    if severity == "SEV3":
        return "sns:p09-incidents-warning"
    return "sns:p09-incidents-info"


def incident_fingerprint(event: IncidentEvent, severity: str) -> str:
    payload = {
        "category": event.category,
        "signal": event.signal,
        "resource": event.resource,
        "environment": event.environment,
        "severity": severity,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()

def remediation_decision(action: str | None, *, human_approved: bool = False) -> str:
    if action is None:
        return "NO_REMEDIATION_REQUESTED"
    if action in SAFE_AUTO_ACTIONS:
        return "AUTO_REMEDIATION_ALLOWED"
    if action in APPROVAL_REQUIRED_ACTIONS:
        if human_approved:
            return "APPROVED_MANUAL_EXECUTION"
        return "HUMAN_APPROVAL_REQUIRED"
    return "BLOCKED_UNKNOWN_ACTION"


def eventbridge_envelope(event: IncidentEvent, severity: str) -> dict[str, Any]:
    return {
        "source": "p09.data-platform",
        "detail-type": "P09 Data Platform Incident",
        "detail": {
            "event_id": event.event_id,
            "category": event.category,
            "signal": event.signal,
            "resource": event.resource,
            "environment": event.environment,
            "severity": severity,
            "owner": owner_for(event),
            "runbook": runbook_for(event),
        },
    }


def route_incident(
    event: IncidentEvent,
    ledger: IncidentLedger,
    *,
    now_seconds: int,
    duplicate_cooldown_seconds: int = 300,
    human_approved: bool = False,
) -> RouteResult:
    severity = classify_severity(event)
    owner = owner_for(event)
    runbook = runbook_for(event)
    fingerprint = incident_fingerprint(event, severity)
    remediation = remediation_decision(event.requested_action, human_approved=human_approved)
    if event.asserted_severity is not None and event.asserted_severity != severity:
        result = RouteResult(
            "SEVERITY_MISMATCH_BLOCKED", severity, owner, runbook, None,
            fingerprint, remediation,
            f"asserted={event.asserted_severity};computed={severity}",
        )
        ledger.history.append({"event_id": event.event_id, "status": result.status})
        return result

    previous = ledger.last_notified_at.get(fingerprint)
    if previous is not None and now_seconds - previous < duplicate_cooldown_seconds:
        result = RouteResult(
            "SUPPRESSED_DUPLICATE", severity, owner, runbook, None,
            fingerprint, remediation, "duplicate_within_cooldown",
        )
        ledger.history.append({"event_id": event.event_id, "status": result.status})
        return result

    ledger.last_notified_at[fingerprint] = now_seconds
    result = RouteResult(
        "ROUTED", severity, owner, runbook, topic_for(severity),
        fingerprint, remediation, None,
    )
    ledger.history.append({
        "event_id": event.event_id,
        "status": result.status,
        "severity": severity,
        "owner": owner,
        "topic": result.topic,
    })
    return result


def record_retry_attempt(
    fingerprint: str,
    ledger: IncidentLedger,
    *,
    retry_storm_threshold: int = 4,
) -> str:
    count = ledger.retry_counts.get(fingerprint, 0) + 1
    ledger.retry_counts[fingerprint] = count
    if count >= retry_storm_threshold:
        return "RETRY_STORM_QUARANTINED"
    return "RETRY_ALLOWED"

def simulate_target_delivery(
    *,
    failures_before_success: int,
    max_attempts: int = 3,
) -> dict[str, Any]:
    attempts = 0
    for attempt in range(1, max_attempts + 1):
        attempts = attempt
        if attempt > failures_before_success:
            return {
                "status": "DELIVERED",
                "attempts": attempts,
                "dlq": False,
            }
    return {
        "status": "TARGET_DELIVERY_EXHAUSTED",
        "attempts": attempts,
        "dlq": True,
    }


def build_alert_to_owner_timeline(event: IncidentEvent, result: RouteResult) -> list[dict[str, Any]]:
    timeline = [
        {"at_ms": 0, "state": "EVENT_ACCEPTED", "event_id": event.event_id},
        {"at_ms": 20, "state": "SEVERITY_CLASSIFIED", "severity": result.severity},
        {"at_ms": 40, "state": "OWNER_ASSIGNED", "owner": result.owner},
        {"at_ms": 60, "state": "RUNBOOK_ATTACHED", "runbook": result.runbook},
    ]
    if result.status == "ROUTED":
        timeline.append({"at_ms": 80, "state": "SNS_ROUTE_READY", "topic": result.topic})
    else:
        timeline.append({"at_ms": 80, "state": result.status, "reason": result.reason})
    return timeline


def controlled_remediation_proof(action: str, *, human_approved: bool = False) -> dict[str, Any]:
    decision = remediation_decision(action, human_approved=human_approved)
    return {
        "action": action,
        "decision": decision,
        "auto_executed": decision == "AUTO_REMEDIATION_ALLOWED",
        "human_approval_recorded": human_approved,
        "risky_action_never_auto_executed": action not in APPROVAL_REQUIRED_ACTIONS or decision != "AUTO_REMEDIATION_ALLOWED",
    }
