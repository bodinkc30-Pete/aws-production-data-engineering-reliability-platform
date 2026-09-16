from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.streaming.kinesis_reliability import (
    detect_hot_shard,
    initial_state,
    lag_risk,
    process_batch,
    recover_after_checkpoint_loss,
    recover_after_crash,
)


def record(event_id, sequence, event_time, entity="order-1"):
    return {"event_id": event_id, "sequence_number": sequence,
            "event_time": event_time, "tenant_id": "tenant-a",
            "entity_id": entity, "shard_id": "shard-000"}


def main() -> int:
    base = [record("e1", 1, "2026-09-14T10:00:00Z"),
            record("e2", 2, "2026-09-14T10:00:01Z")]
    committed = process_batch(base, initial_state())
    duplicate = process_batch(base, committed["state"])
    late = process_batch([record("late", 3, "2026-09-14T09:50:00Z")], committed["state"], 300)

    crash = process_batch(base, initial_state(), crash_after=1)
    recovered = recover_after_crash(crash, base)
    checkpoint_loss = recover_after_checkpoint_loss(committed["state"], base)

    hot_records = [record(f"hot-{i}", i, "2026-09-14T10:00:00Z", entity="same-key")
                   for i in range(1, 1202)]
    hot = detect_hot_shard(hot_records, shard_count=2)
    lag = lag_risk(12 * 60 * 60 * 1000, 24)

    report = {
        "part": 18,
        "runtime": "deterministic_simulation",
        "duplicate_proved": duplicate["processed"] == [] and len(duplicate["duplicates"]) == 2,
        "late_event_proved": late["late"] == [{"event_id": "late", "late_by_seconds": 601}],
        "consumer_crash_proved": crash["status"] == "CRASHED_BEFORE_CHECKPOINT",
        "crash_recovery_proved": recovered["state"]["side_effect_count"] == 2,
        "hot_partition_proved": hot["hot"],
        "checkpoint_loss_replay_proved": checkpoint_loss["state"]["side_effect_count"] == 2,
        "lag_risk_proved": lag["at_risk"],
    }
    report["metrics"] = {
        "records_processed_initial": len(committed["processed"]),
        "duplicate_replays": len(duplicate["duplicates"]),
        "late_events": len(late["late"]),
        "replay_duplicates_after_checkpoint_loss": len(checkpoint_loss["duplicates"]),
        "hot_shards": len(hot["hot_shards"]),
        "iterator_age_ms": lag["iterator_age_ms"],
        "retention_ratio": lag["retention_ratio"],
    }
    report["passed"] = all(value is True for key, value in report.items() if key.endswith("_proved"))

    out = ROOT / "evidence" / "part-18" / "failure_lab.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
