from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Any


PERMANENT_CODES = {"INVALID_SCHEMA", "CONTRACT_VIOLATION", "UNSUPPORTED_EVENT"}
TRANSIENT_CODES = {"TIMEOUT", "DEPENDENCY_UNAVAILABLE", "THROTTLED"}


@dataclass(frozen=True)
class MessageEnvelope:
    message_id: str
    payload: dict[str, Any]
    correlation_id: str
    source_queue: str
    received_at: str
    redrive_count: int = 0


@dataclass(frozen=True)
class RouteDecision:
    status: str
    failure_class: str | None
    owner: str | None
    alert_route: str | None
    reason: str | None


def payload_checksum(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()


def classify_failure(
    error_code: str | None,
    receive_count: int,
    max_receive_count: int = 5,
) -> RouteDecision:
    if error_code is None:
        return RouteDecision("PROCESSED", None, None, None, None)
    if error_code in PERMANENT_CODES:
        return RouteDecision(
            "DLQ", "PERMANENT_INVALID", "data-platform-oncall",
            "sns:p09-dlq-alerts", error_code,
        )
    if error_code in TRANSIENT_CODES and receive_count < max_receive_count:
        return RouteDecision("RETRY", "TRANSIENT", "platform-oncall", None, error_code)
    if error_code in TRANSIENT_CODES:
        return RouteDecision(
            "DLQ", "TRANSIENT_EXHAUSTED", "platform-oncall",
            "sns:p09-dlq-alerts", "POISON_REPEATED",
        )
    return RouteDecision(
        "DLQ", "PERMANENT_INVALID", "data-platform-oncall",
        "sns:p09-dlq-alerts", "UNKNOWN_FAILURE",
    )


def build_dlq_record(
    envelope: MessageEnvelope,
    decision: RouteDecision,
    receive_count: int,
) -> dict[str, Any]:
    if decision.status != "DLQ":
        raise ValueError("dlq_record_requires_dlq_decision")
    return {
        "original_message_id": envelope.message_id,
        "correlation_id": envelope.correlation_id,
        "source_queue": envelope.source_queue,
        "received_at": envelope.received_at,
        "receive_count": receive_count,
        "failure_class": decision.failure_class,
        "failure_reason": decision.reason,
        "owner": decision.owner,
        "alert_route": decision.alert_route,
        "payload_checksum": payload_checksum(envelope.payload),
        "payload": envelope.payload,
        "redrive_count": envelope.redrive_count,
        "state": "DLQ",
    }


def redrive_eligible(
    record: dict[str, Any],
    *,
    correction_applied: bool,
    validation_passed: bool,
    owner_approved: bool,
) -> bool:
    return bool(
        record.get("state") == "DLQ"
        and correction_applied
        and validation_passed
        and owner_approved
    )


def redrive_message(record: dict[str, Any], corrected_payload: dict[str, Any]) -> MessageEnvelope:
    return MessageEnvelope(
        message_id=record["original_message_id"],
        payload=corrected_payload,
        correlation_id=record["correlation_id"],
        source_queue=record["source_queue"],
        received_at=record["received_at"],
        redrive_count=int(record.get("redrive_count", 0)) + 1,
    )


@dataclass
class RoutingLedger:
    states: dict[str, str] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)

    def receive(self, envelope: MessageEnvelope) -> None:
        self.states.setdefault(envelope.message_id, "RECEIVED")
        self.history.append({"message_id": envelope.message_id, "state": "RECEIVED"})

    def transition(self, message_id: str, state: str, **metadata: Any) -> None:
        if message_id not in self.states:
            raise ValueError("message_must_be_received_first")
        self.states[message_id] = state
        event = {"message_id": message_id, "state": state}
        event.update(metadata)
        self.history.append(event)

    def counts(self) -> dict[str, int]:
        return {
            state: sum(1 for value in self.states.values() if value == state)
            for state in {"PROCESSED", "RETRYING", "DLQ", "RECEIVED"}
        }


def zero_loss_reconciliation(ledger: RoutingLedger) -> dict[str, Any]:
    counts = ledger.counts()
    received = len(ledger.states)
    accounted = counts.get("PROCESSED", 0) + counts.get("RETRYING", 0) + counts.get("DLQ", 0)
    return {
        "received": received,
        "processed": counts.get("PROCESSED", 0),
        "retrying": counts.get("RETRYING", 0),
        "dlq": counts.get("DLQ", 0),
        "accounted": accounted,
        "passed": accounted == received,
    }


def route_message(
    envelope: MessageEnvelope,
    error_code: str | None,
    receive_count: int,
    ledger: RoutingLedger,
    max_receive_count: int = 5,
) -> dict[str, Any]:
    ledger.receive(envelope)
    decision = classify_failure(error_code, receive_count, max_receive_count)
    if decision.status == "PROCESSED":
        ledger.transition(envelope.message_id, "PROCESSED")
        return {"decision": decision, "dlq_record": None}
    if decision.status == "RETRY":
        ledger.transition(envelope.message_id, "RETRYING", reason=decision.reason)
        return {"decision": decision, "dlq_record": None}
    record = build_dlq_record(envelope, decision, receive_count)
    ledger.transition(
        envelope.message_id, "DLQ",
        failure_class=decision.failure_class,
        owner=decision.owner,
    )
    return {"decision": decision, "dlq_record": record}


def controlled_redrive(
    record: dict[str, Any],
    corrected_payload: dict[str, Any],
    ledger: RoutingLedger,
    *,
    correction_applied: bool,
    validation_passed: bool,
    owner_approved: bool,
) -> dict[str, Any]:
    eligible = redrive_eligible(
        record,
        correction_applied=correction_applied,
        validation_passed=validation_passed,
        owner_approved=owner_approved,
    )
    if not eligible:
        return {"status": "REDRIVE_BLOCKED", "envelope": None}
    envelope = redrive_message(record, corrected_payload)
    ledger.transition(
        envelope.message_id,
        "RETRYING",
        reason="CONTROLLED_REDRIVE",
        redrive_count=envelope.redrive_count,
    )
    return {"status": "REDRIVE_READY", "envelope": envelope}
