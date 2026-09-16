from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def stable_partition_key(record: dict) -> str:
    tenant = str(record.get("tenant_id", "")).strip()
    entity = str(record.get("entity_id", "")).strip()
    if not tenant or not entity:
        raise ValueError("tenant_id and entity_id are required")
    return f"{tenant}:{entity}"


def simulated_shard(partition_key: str, shard_count: int) -> int:
    if shard_count < 1:
        raise ValueError("shard_count must be positive")
    digest = hashlib.md5(partition_key.encode("utf-8"), usedforsecurity=False).hexdigest()
    return int(digest, 16) % shard_count


def initial_state() -> dict:
    return {
        "checkpoints": {},
        "processed_event_ids": set(),
        "max_event_time": None,
        "side_effect_count": 0,
    }


def classify_lateness(record: dict, state: dict, allowed_seconds: int) -> tuple[bool, int]:
    event_time = parse_ts(record["event_time"])
    max_seen = state.get("max_event_time")
    if max_seen is None:
        return False, 0
    max_seen_dt = parse_ts(max_seen) if isinstance(max_seen, str) else max_seen
    late_by = max(0, int((max_seen_dt - event_time).total_seconds()))
    return late_by > allowed_seconds, late_by


def _advance_max_event_time(state: dict, event_time: str) -> None:
    current = state.get("max_event_time")
    incoming = parse_ts(event_time)
    if current is None or incoming > parse_ts(current):
        state["max_event_time"] = incoming.isoformat()


def process_batch(records: list[dict], state: dict, allowed_lateness_seconds: int = 300,
                  crash_after: int | None = None) -> dict:
    working = deepcopy(state)
    processed = []
    duplicates = []
    late = []
    shard_high_watermarks: dict[str, int] = {}

    for index, record in enumerate(records, start=1):
        event_id = str(record["event_id"])
        shard_id = str(record["shard_id"])
        sequence = int(record["sequence_number"])
        shard_high_watermarks[shard_id] = max(sequence, shard_high_watermarks.get(shard_id, 0))

        if event_id in working["processed_event_ids"]:
            duplicates.append(event_id)
            continue

        is_late, late_by = classify_lateness(record, working, allowed_lateness_seconds)
        working["processed_event_ids"].add(event_id)
        working["side_effect_count"] += 1
        _advance_max_event_time(working, record["event_time"])
        processed.append(event_id)
        if is_late:
            late.append({"event_id": event_id, "late_by_seconds": late_by})

        if crash_after is not None and index == crash_after:
            return {"status": "CRASHED_BEFORE_CHECKPOINT", "state": working,
                    "committed_checkpoints": deepcopy(state["checkpoints"]),
                    "processed": processed, "duplicates": duplicates, "late": late}

    for shard_id, sequence in shard_high_watermarks.items():
        working["checkpoints"][shard_id] = max(sequence, working["checkpoints"].get(shard_id, 0))

    return {
        "status": "COMMITTED",
        "state": working,
        "committed_checkpoints": deepcopy(working["checkpoints"]),
        "processed": processed,
        "duplicates": duplicates,
        "late": late,
    }


def recover_after_crash(crashed: dict, replay_records: list[dict], allowed_lateness_seconds: int = 300) -> dict:
    replay_state = deepcopy(crashed["state"])
    replay_state["checkpoints"] = deepcopy(crashed["committed_checkpoints"])
    return process_batch(replay_records, replay_state, allowed_lateness_seconds)


def recover_after_checkpoint_loss(state: dict, replay_records: list[dict], allowed_lateness_seconds: int = 300) -> dict:
    recovered = deepcopy(state)
    recovered["checkpoints"] = {}
    return process_batch(replay_records, recovered, allowed_lateness_seconds)


def partition_distribution(records: list[dict], shard_count: int, window_seconds: int = 1) -> dict:
    counts = {index: 0 for index in range(shard_count)}
    for record in records:
        counts[simulated_shard(stable_partition_key(record), shard_count)] += 1
    total = sum(counts.values())
    rates = {shard: count / max(window_seconds, 1) for shard, count in counts.items()}
    shares = {shard: (count / total if total else 0.0) for shard, count in counts.items()}
    return {"counts": counts, "rates": rates, "shares": shares, "total": total}


def detect_hot_shard(records: list[dict], shard_count: int, record_rate_threshold: int = 1000,
                     share_threshold: float = 0.60, window_seconds: int = 1) -> dict:
    distribution = partition_distribution(records, shard_count, window_seconds)
    hot = []
    for shard, rate in distribution["rates"].items():
        share = distribution["shares"][shard]
        if rate > record_rate_threshold or share > share_threshold:
            hot.append({"shard": shard, "records_per_second": rate, "share": share})
    return {"hot": bool(hot), "hot_shards": hot, **distribution}


def replay_window_available(record_age_hours: float, retention_hours: int) -> bool:
    return 0 <= record_age_hours <= retention_hours


def lag_risk(iterator_age_ms: int, retention_hours: int) -> dict:
    retention_ms = retention_hours * 60 * 60 * 1000
    ratio = iterator_age_ms / retention_ms if retention_ms else 1.0
    return {"iterator_age_ms": iterator_age_ms, "retention_ms": retention_ms,
            "retention_ratio": ratio, "at_risk": ratio >= 0.50}
