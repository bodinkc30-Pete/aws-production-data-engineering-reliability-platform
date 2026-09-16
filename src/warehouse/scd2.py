from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from typing import Any, Iterable, Mapping
import json

ATTRIBUTES = (
    "customer_segment",
    "kyc_status",
    "profile_status",
    "is_synthetic",
)


def parse_ts(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def normalize_attrs(values: Mapping[str, Any]) -> dict[str, Any]:
    return {name: values.get(name) for name in ATTRIBUTES}


def stable_surrogate(customer_id: str, event_id: str) -> int:
    material = f"{customer_id}|{event_id}".encode("utf-8")
    value = int.from_bytes(sha256(material).digest()[:8], "big")
    return value & 0x7FFFFFFFFFFFFFFF or 1


def payload_hash(attributes: Mapping[str, Any], is_deleted: bool) -> str:
    payload = {
        "attributes": normalize_attrs(attributes),
        "is_deleted": is_deleted,
    }
    return sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


@dataclass(frozen=True)
class DimensionChange:
    event_id: str
    customer_id: str
    effective_at: datetime
    operation: str
    attributes: Mapping[str, Any]

    @classmethod
    def build(
        cls,
        event_id: str,
        customer_id: str,
        effective_at: str | datetime,
        operation: str = "UPSERT",
        **attributes: Any,
    ) -> "DimensionChange":
        return cls(event_id.strip(), customer_id.strip(), parse_ts(effective_at), operation.upper(), attributes)


@dataclass(frozen=True)
class HistoryRow:
    customer_sk: int
    customer_id: str
    customer_segment: str | None
    kyc_status: str | None
    profile_status: str | None
    is_synthetic: bool | None
    effective_from: datetime
    effective_to: datetime | None
    is_current: bool
    is_deleted: bool
    source_event_id: str
    source_operation: str
    row_hash: str


@dataclass(frozen=True)
class ApplyResult:
    event_id: str
    customer_id: str
    status: str
    reason: str | None
    before_rows: int
    after_rows: int


def _same_change(a: DimensionChange, b: DimensionChange) -> bool:
    return (
        a.customer_id == b.customer_id
        and a.effective_at == b.effective_at
        and a.operation == b.operation
        and normalize_attrs(a.attributes) == normalize_attrs(b.attributes)
    )


class SCD2Dimension:
    def __init__(self) -> None:
        self._events: dict[str, list[DimensionChange]] = {}
        self._event_by_id: dict[str, DimensionChange] = {}
        self.audit: list[ApplyResult] = []

    def _events_for(self, customer_id: str) -> list[DimensionChange]:
        return sorted(self._events.get(customer_id, []), key=lambda e: (e.effective_at, e.event_id))

    def _state_before(self, customer_id: str, effective_at: datetime) -> tuple[dict[str, Any], bool] | None:
        prior = [e for e in self._events_for(customer_id) if e.effective_at < effective_at]
        if not prior:
            return None
        attrs = {name: None for name in ATTRIBUTES}
        deleted = False
        for event in prior:
            if event.operation == "UPSERT":
                attrs = normalize_attrs(event.attributes)
                deleted = False
            else:
                deleted = True
        return attrs, deleted

    def _record(self, change: DimensionChange, status: str, reason: str | None, before: int, after: int) -> ApplyResult:
        result = ApplyResult(change.event_id, change.customer_id, status, reason, before, after)
        self.audit.append(result)
        return result

    def apply(self, change: DimensionChange) -> ApplyResult:
        if not change.event_id or not change.customer_id:
            return self._record(change, "REJECTED", "event_id_and_customer_id_required", 0, 0)
        if change.operation not in {"UPSERT", "DELETE"}:
            return self._record(change, "REJECTED", "operation_must_be_upsert_or_delete", 0, 0)
        if change.operation == "UPSERT" and set(change.attributes) != set(ATTRIBUTES):
            return self._record(change, "REJECTED", "upsert_requires_full_snapshot", 0, 0)

        before = len(self.history(change.customer_id))
        existing_id = self._event_by_id.get(change.event_id)
        if existing_id is not None:
            if _same_change(existing_id, change):
                return self._record(change, "DUPLICATE_EVENT_IGNORED", None, before, before)
            return self._record(change, "REJECTED", "event_id_payload_conflict", before, before)

        same_time = [e for e in self._events_for(change.customer_id) if e.effective_at == change.effective_at]
        if same_time:
            if any(_same_change(e, change) for e in same_time):
                return self._record(change, "DUPLICATE_CHANGE_IGNORED", None, before, before)
            return self._record(change, "REJECTED", "same_effective_time_conflict", before, before)

        previous = self._state_before(change.customer_id, change.effective_at)
        if change.operation == "UPSERT" and previous and not previous[1]:
            if normalize_attrs(change.attributes) == previous[0]:
                return self._record(change, "NO_CHANGE_IGNORED", None, before, before)
        if change.operation == "DELETE" and previous and previous[1]:
            return self._record(change, "NO_CHANGE_IGNORED", "already_deleted", before, before)

        self._events.setdefault(change.customer_id, []).append(change)
        self._event_by_id[change.event_id] = change
        after = len(self.history(change.customer_id))
        status = "APPLIED_LATE_CHANGE" if any(e.effective_at > change.effective_at for e in self._events_for(change.customer_id)) else "APPLIED"
        return self._record(change, status, None, before, after)

    def history(self, customer_id: str) -> list[HistoryRow]:
        events = self._events_for(customer_id)
        rows: list[HistoryRow] = []
        attrs = {name: None for name in ATTRIBUTES}
        for index, event in enumerate(events):
            if event.operation == "UPSERT":
                attrs = normalize_attrs(event.attributes)
                deleted = False
            else:
                deleted = True
            effective_to = events[index + 1].effective_at if index + 1 < len(events) else None
            rows.append(HistoryRow(
                customer_sk=stable_surrogate(customer_id, event.event_id),
                customer_id=customer_id,
                customer_segment=attrs["customer_segment"],
                kyc_status=attrs["kyc_status"],
                profile_status=attrs["profile_status"],
                is_synthetic=attrs["is_synthetic"],
                effective_from=event.effective_at,
                effective_to=effective_to,
                is_current=effective_to is None,
                is_deleted=deleted,
                source_event_id=event.event_id,
                source_operation=event.operation,
                row_hash=payload_hash(attrs, deleted),
            ))
        return rows

    def all_history(self) -> list[HistoryRow]:
        rows: list[HistoryRow] = []
        for customer_id in sorted(self._events):
            rows.extend(self.history(customer_id))
        return rows

    def current_rows(self, include_deleted: bool = True) -> list[HistoryRow]:
        rows = [row for row in self.all_history() if row.is_current]
        if include_deleted:
            return rows
        return [row for row in rows if not row.is_deleted]

    @staticmethod
    def find_overlaps(rows: Iterable[HistoryRow]) -> list[tuple[int, int]]:
        grouped: dict[str, list[HistoryRow]] = {}
        for row in rows:
            grouped.setdefault(row.customer_id, []).append(row)
        overlaps: list[tuple[int, int]] = []
        for customer_rows in grouped.values():
            ordered = sorted(customer_rows, key=lambda r: r.effective_from)
            for left, right in zip(ordered, ordered[1:]):
                if left.effective_to is None or left.effective_to > right.effective_from:
                    overlaps.append((left.customer_sk, right.customer_sk))
        return overlaps

    def validate_history(self) -> dict[str, Any]:
        rows = self.all_history()
        current_counts = Counter(row.customer_id for row in rows if row.is_current)
        surrogate_keys = [row.customer_sk for row in rows]
        problems: list[str] = []
        if self.find_overlaps(rows):
            problems.append("overlapping_validity")
        if any(count != 1 for count in current_counts.values()):
            problems.append("current_row_count")
        if len(surrogate_keys) != len(set(surrogate_keys)):
            problems.append("surrogate_key_collision")
        if any(row.effective_to is not None and row.effective_to <= row.effective_from for row in rows):
            problems.append("invalid_effective_range")
        return {"rows": len(rows), "problems": problems, "passed": not problems}

    def reconciliation(self) -> dict[str, Any]:
        statuses = Counter(result.status for result in self.audit)
        canonical_events = sum(len(events) for events in self._events.values())
        rows = self.all_history()
        return {
            "source_events_received": len(self.audit),
            "source_events_applied": statuses["APPLIED"] + statuses["APPLIED_LATE_CHANGE"],
            "duplicate_or_noop_events": statuses["DUPLICATE_EVENT_IGNORED"] + statuses["DUPLICATE_CHANGE_IGNORED"] + statuses["NO_CHANGE_IGNORED"],
            "rejected_events": statuses["REJECTED"],
            "canonical_events": canonical_events,
            "target_history_rows": len(rows),
            "current_rows": len(self.current_rows()),
            "active_current_rows": len(self.current_rows(include_deleted=False)),
            "passed": canonical_events == len(rows) and self.validate_history()["passed"],
        }
