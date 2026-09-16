from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from typing import Callable, Protocol


class InvalidEvent(ValueError):
    """Raised when an incoming event cannot be safely processed."""


class TransientConsumerError(RuntimeError):
    """Retryable processing failure used by the deterministic failure lab."""


@dataclass(frozen=True)
class S3ObjectEvent:
    event_id: str
    bucket: str
    key: str
    version_id: str
    sequencer: str
    detail_type: str

    @property
    def object_identity(self) -> str:
        return f"{self.bucket}/{self.key}"


def parse_s3_event(event: dict, raw_prefix: str = "raw/") -> S3ObjectEvent:
    if event.get("source") != "aws.s3":
        raise InvalidEvent("source_must_be_aws_s3")
    if event.get("detail-type") != "Object Created":
        raise InvalidEvent("detail_type_must_be_object_created")
    detail = event.get("detail") or {}
    bucket = (detail.get("bucket") or {}).get("name")
    obj = detail.get("object") or {}
    key = obj.get("key")
    sequencer = obj.get("sequencer")
    if not bucket or not key or not sequencer:
        raise InvalidEvent("bucket_key_sequencer_required")
    if raw_prefix and not key.startswith(raw_prefix):
        raise InvalidEvent("object_outside_raw_prefix")
    try:
        int(sequencer, 16)
    except (TypeError, ValueError) as exc:
        raise InvalidEvent("sequencer_must_be_hex") from exc
    return S3ObjectEvent(
        event_id=str(event.get("id") or ""),
        bucket=bucket,
        key=key,
        version_id=str(obj.get("version-id") or ""),
        sequencer=sequencer.lower(),
        detail_type=event["detail-type"],
    )


def dedup_key(event: S3ObjectEvent) -> str:
    material = "|".join([
        event.bucket,
        event.key,
        event.version_id,
        event.sequencer,
        event.detail_type,
    ])
    return sha256(material.encode("utf-8")).hexdigest()


def is_newer_sequencer(candidate: str, current: str | None) -> bool:
    if current is None:
        return True
    return int(candidate, 16) > int(current, 16)


class IdempotencyStore(Protocol):
    def seen(self, key: str) -> bool: ...
    def latest_sequencer(self, object_identity: str) -> str | None: ...
    def commit(self, key: str, object_identity: str, sequencer: str) -> None: ...


@dataclass
class MemoryIdempotencyStore:
    seen_keys: set[str] = field(default_factory=set)
    latest: dict[str, str] = field(default_factory=dict)

    def seen(self, key: str) -> bool:
        return key in self.seen_keys

    def latest_sequencer(self, object_identity: str) -> str | None:
        return self.latest.get(object_identity)

    def commit(self, key: str, object_identity: str, sequencer: str) -> None:
        self.seen_keys.add(key)
        self.latest[object_identity] = sequencer


@dataclass(frozen=True)
class ConsumeResult:
    status: str
    dedup_key: str | None
    object_identity: str | None
    reason: str | None = None


def consume_event(
    raw_event: dict,
    store: IdempotencyStore,
    processor: Callable[[S3ObjectEvent], None],
    receive_count: int,
    max_receive_count: int = 5,
    raw_prefix: str = "raw/",
) -> ConsumeResult:
    try:
        event = parse_s3_event(raw_event, raw_prefix=raw_prefix)
    except InvalidEvent as exc:
        status = "DLQ" if receive_count >= max_receive_count else "RETRY"
        return ConsumeResult(status, None, None, str(exc))

    key = dedup_key(event)
    if store.seen(key):
        return ConsumeResult("DUPLICATE_IGNORED", key, event.object_identity)

    current = store.latest_sequencer(event.object_identity)
    if not is_newer_sequencer(event.sequencer, current):
        return ConsumeResult("STALE_IGNORED", key, event.object_identity)

    try:
        processor(event)
    except TransientConsumerError as exc:
        status = "DLQ" if receive_count >= max_receive_count else "RETRY"
        return ConsumeResult(status, key, event.object_identity, str(exc))

    store.commit(key, event.object_identity, event.sequencer)
    return ConsumeResult("PROCESSED", key, event.object_identity)
