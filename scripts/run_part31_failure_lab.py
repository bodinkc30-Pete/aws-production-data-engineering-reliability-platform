from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.operations.incident_router import (
    IncidentEvent,
    IncidentLedger,
    build_alert_to_owner_timeline,
    controlled_remediation_proof,
    record_retry_attempt,
    route_incident,
    simulate_target_delivery,
)

EVIDENCE = ROOT / "evidence" / "part-31"
EVIDENCE.mkdir(parents=True, exist_ok=True)

def base_event(**kwargs):
    values = dict(
        event_id="evt-main",
        category="freshness",
        signal="FRESHNESS_BREACH",
        resource="orders",
        environment="prod",
        observed_value=90.0,
        threshold=60.0,
        breach_detected=True,
    )
    values.update(kwargs)
    return IncidentEvent(**values)


def main() -> int:
    wrong = route_incident(
        base_event(event_id="evt-wrong", data_loss=True, asserted_severity="SEV4"),
        IncidentLedger(),
        now_seconds=0,
    )

    duplicate_ledger = IncidentLedger()
    first = route_incident(base_event(event_id="evt-a"), duplicate_ledger, now_seconds=0)
    duplicate = route_incident(base_event(event_id="evt-b"), duplicate_ledger, now_seconds=20)

    storm_ledger = IncidentLedger()
    storm_fp = "retry-storm-fingerprint"
    storm_states = [
        record_retry_attempt(storm_fp, storm_ledger, retry_storm_threshold=4)
        for _ in range(6)
    ]
    delivery = simulate_target_delivery(failures_before_success=8, max_attempts=3)

    unsafe = controlled_remediation_proof("DELETE_DATA", human_approved=False)
    approved_unsafe = controlled_remediation_proof("DELETE_DATA", human_approved=True)
    safe = controlled_remediation_proof("RETRY_HEALTH_CHECK")

    timeline_event = base_event(event_id="evt-timeline")
    timeline_result = route_incident(timeline_event, IncidentLedger(), now_seconds=0)
    timeline = build_alert_to_owner_timeline(timeline_event, timeline_result)

    evidence = {
        "part": 31,
        "runtime": "deterministic_incident_routing",
        "wrong_severity": {
            "status": wrong.status,
            "computed_severity": wrong.severity,
            "routed": wrong.topic is not None,
        },
        "duplicate_alert": {
            "first": first.status,
            "duplicate": duplicate.status,
        },
        "retry_storm": {
            "states": storm_states,
            "quarantined": "RETRY_STORM_QUARANTINED" in storm_states,
            "target_delivery": delivery,
        },
        "unsafe_remediation": {
            "without_approval": unsafe,
            "with_approval": approved_unsafe,
            "safe_auto_action": safe,
        },
        "alert_to_owner_timeline": timeline,
    }
    evidence["passed"] = bool(
        wrong.status == "SEVERITY_MISMATCH_BLOCKED"
        and first.status == "ROUTED"
        and duplicate.status == "SUPPRESSED_DUPLICATE"
        and evidence["retry_storm"]["quarantined"]
        and delivery["dlq"] is True
        and unsafe["decision"] == "HUMAN_APPROVAL_REQUIRED"
        and approved_unsafe["auto_executed"] is False
        and safe["auto_executed"] is True
        and timeline[-1]["state"] == "SNS_ROUTE_READY"
    )

    (EVIDENCE / "failure_lab.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
