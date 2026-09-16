from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.operations.dlq_router import (
    MessageEnvelope,
    RoutingLedger,
    controlled_redrive,
    route_message,
    zero_loss_reconciliation,
)

OUT = ROOT / "evidence" / "part-22"
OUT.mkdir(parents=True, exist_ok=True)


def env(mid: str, payload: dict | None = None) -> MessageEnvelope:
    return MessageEnvelope(
        mid,
        payload or {"order_id": mid},
        f"corr-{mid}",
        "p09-dev-operational-source",
        "2026-09-15T02:00:00Z",
    )


ledger = RoutingLedger()
timeline = []
permanent = route_message(env("m-invalid"), "INVALID_SCHEMA", 1, ledger)
timeline.append({"message_id": "m-invalid", "step": "permanent_invalid", "status": permanent["decision"].status})

transient = route_message(env("m-transient"), "TIMEOUT", 1, ledger)
timeline.append({"message_id": "m-transient", "step": "transient_first_failure", "status": transient["decision"].status})
route_message(env("m-transient"), None, 2, ledger)
timeline.append({"message_id": "m-transient", "step": "transient_recovered", "status": ledger.states["m-transient"]})

poison = route_message(env("m-poison"), "DEPENDENCY_UNAVAILABLE", 5, ledger)
timeline.append({"message_id": "m-poison", "step": "retry_exhausted", "status": poison["decision"].status})

healthy = route_message(env("m-good"), None, 1, ledger)
timeline.append({"message_id": "m-good", "step": "valid_traffic", "status": healthy["decision"].status})

before_redrive = zero_loss_reconciliation(ledger)
blocked = controlled_redrive(
    permanent["dlq_record"], {"order_id": "m-invalid", "status": "FIXED"}, ledger,
    correction_applied=True, validation_passed=True, owner_approved=False,
)
timeline.append({"message_id": "m-invalid", "step": "redrive_without_approval", "status": blocked["status"]})
redrive = controlled_redrive(
    permanent["dlq_record"], {"order_id": "m-invalid", "status": "FIXED"}, ledger,
    correction_applied=True, validation_passed=True, owner_approved=True,
)
timeline.append({"message_id": "m-invalid", "step": "redrive_after_correction", "status": redrive["status"]})
route_message(redrive["envelope"], None, 1, ledger)
timeline.append({"message_id": "m-invalid", "step": "redrive_processed", "status": ledger.states["m-invalid"]})

after_redrive = zero_loss_reconciliation(ledger)
report = {
    "part": 22,
    "runtime": "deterministic_simulation",
    "timeline": timeline,
    "permanent_invalid_contained": permanent["decision"].status == "DLQ",
    "transient_retried_then_recovered": ledger.states["m-transient"] == "PROCESSED",
    "poison_after_retry_boundary_contained": poison["decision"].status == "DLQ",
    "redrive_blocked_without_approval": blocked["status"] == "REDRIVE_BLOCKED",
    "corrected_redrive_succeeded": ledger.states["m-invalid"] == "PROCESSED",
    "valid_traffic_preserved": ledger.states["m-good"] == "PROCESSED",
    "before_redrive_reconciliation": before_redrive,
    "after_redrive_reconciliation": after_redrive,
}
report["passed"] = all([
    report["permanent_invalid_contained"], report["transient_retried_then_recovered"],
    report["poison_after_retry_boundary_contained"], report["redrive_blocked_without_approval"],
    report["corrected_redrive_succeeded"], report["valid_traffic_preserved"],
    before_redrive["passed"], after_redrive["passed"],
])
(OUT / "failure_lab.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
