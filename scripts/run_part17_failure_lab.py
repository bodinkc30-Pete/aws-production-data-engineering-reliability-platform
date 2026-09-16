from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ingestion.event_consumer import (
    MemoryIdempotencyStore,
    TransientConsumerError,
    consume_event,
)


def event(seq="0a", event_id="evt", key="raw/orders.csv"):
    return {
        "version": "0", "id": event_id, "source": "aws.s3",
        "detail-type": "Object Created",
        "detail": {"bucket": {"name": "p09-dev-data"},
                   "object": {"key": key, "version-id": "v1", "sequencer": seq}},
    }


def main() -> int:
    trace = []
    metrics = {"received": 0, "processed": 0, "duplicate": 0, "stale": 0,
               "retry": 0, "dlq": 0}
    store = MemoryIdempotencyStore()

    def record(raw, processor, receive_count):
        metrics["received"] += 1
        result = consume_event(raw, store, processor, receive_count)
        trace.append({"event_id": raw.get("id"), "receive_count": receive_count,
                      "status": result.status, "reason": result.reason})
        mapping = {"PROCESSED": "processed", "DUPLICATE_IGNORED": "duplicate",
                   "STALE_IGNORED": "stale", "RETRY": "retry", "DLQ": "dlq"}
        metrics[mapping[result.status]] += 1
        return result

    record(event("0a", "first"), lambda _: None, 1)
    record(event("0a", "duplicate-envelope"), lambda _: None, 1)
    record(event("09", "out-of-order"), lambda _: None, 1)

    attempts = {"count": 0}
    def flaky(_):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise TransientConsumerError("temporary_downstream_failure")

    record(event("0b", "transient"), flaky, 1)
    record(event("0b", "transient-redelivery"), flaky, 2)

    poison = event("0c", "poison")
    del poison["detail"]["object"]["sequencer"]
    record(poison, lambda _: None, 5)

    expected = {"received": 6, "processed": 2, "duplicate": 1,
                "stale": 1, "retry": 1, "dlq": 1}
    report = {
        "part": 17,
        "runtime": "deterministic_simulation",
        "trace": trace,
        "queue_metrics": metrics,
        "expected_metrics": expected,
        "idempotency_proved": metrics["duplicate"] == 1,
        "out_of_order_proved": metrics["stale"] == 1,
        "transient_retry_proved": metrics["retry"] == 1 and attempts["count"] == 2,
        "poison_to_dlq_proved": metrics["dlq"] == 1,
        "passed": metrics == expected,
    }
    out = ROOT / "evidence" / "part-17" / "failure_lab.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
