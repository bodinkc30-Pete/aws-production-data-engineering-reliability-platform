from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Iterable

TRANSIENT_FAILURES = {"TIMEOUT", "THROTTLED", "DEPENDENCY_UNAVAILABLE"}
DETERMINISTIC_FAILURES = {"DQ_FAILED", "RECONCILIATION_MISMATCH", "SCHEMA_INVALID"}


@dataclass(frozen=True)
class TaskPolicy:
    task_id: str
    retries: int
    pool: str = "p09_data_platform_pool"
    pool_slots: int = 1


@dataclass
class RunResult:
    status: str
    attempts: int
    retryable: bool
    reason: str
    timeline: list[str] = field(default_factory=list)


def simulate_task(policy: TaskPolicy, failure_code: str | None, recover_on_attempt: int | None = None) -> RunResult:
    if failure_code is None:
        return RunResult("SUCCESS", 1, False, "NONE", ["attempt=1:SUCCESS"])
    if failure_code in DETERMINISTIC_FAILURES:
        return RunResult("FAILED", 1, False, failure_code, [f"attempt=1:{failure_code}"])
    if failure_code not in TRANSIENT_FAILURES:
        return RunResult("FAILED", 1, False, "UNKNOWN_FAILURE", ["attempt=1:UNKNOWN_FAILURE"])

    max_attempts = policy.retries + 1
    timeline: list[str] = []
    for attempt in range(1, max_attempts + 1):
        if recover_on_attempt is not None and attempt >= recover_on_attempt:
            timeline.append(f"attempt={attempt}:SUCCESS")
            return RunResult("SUCCESS", attempt, True, failure_code, timeline)
        timeline.append(f"attempt={attempt}:{failure_code}")
    return RunResult("FAILED", max_attempts, True, failure_code, timeline)


def downstream_status(upstream_status: str) -> str:
    return "READY" if upstream_status == "SUCCESS" else "UPSTREAM_BLOCKED"


def expected_daily_dates(start: date, end: date) -> list[date]:
    if end < start:
        raise ValueError("end before start")
    days = (end - start).days
    return [start + timedelta(days=i) for i in range(days + 1)]


def missed_schedules(start: date, end: date, observed: Iterable[date]) -> list[date]:
    observed_set = set(observed)
    return [d for d in expected_daily_dates(start, end) if d not in observed_set]


def ranges_overlap(a_start: date, a_end: date, b_start: date, b_end: date) -> bool:
    return max(a_start, b_start) <= min(a_end, b_end)


def validate_backfill_window(start: date, end: date, active_windows: Iterable[tuple[date, date]]) -> str:
    if end < start:
        return "INVALID_RANGE"
    for active_start, active_end in active_windows:
        if ranges_overlap(start, end, active_start, active_end):
            return "REJECT_OVERLAP"
    return "ACCEPTED"


def pool_waves(task_slots: list[int], capacity: int) -> list[list[int]]:
    if capacity < 1:
        raise ValueError("capacity must be positive")
    waves: list[list[int]] = []
    current: list[int] = []
    used = 0
    for slots in task_slots:
        if slots < 1 or slots > capacity:
            raise ValueError("invalid task slots")
        if current and used + slots > capacity:
            waves.append(current)
            current, used = [], 0
        current.append(slots)
        used += slots
    if current:
        waves.append(current)
    return waves
