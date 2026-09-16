from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Iterable


@dataclass(frozen=True)
class MaterializedViewState:
    base_version: int
    refreshed_version: int
    refresh_status: str = "READY"

    @property
    def is_fresh(self) -> bool:
        return self.refreshed_version >= self.base_version and self.refresh_status == "READY"


def evaluate_mv_state(base_version: int, refreshed_version: int, refresh_status: str = "READY") -> str:
    state = MaterializedViewState(base_version, refreshed_version, refresh_status)
    if refresh_status == "FAILED":
        return "REFRESH_FAILED"
    return "FRESH" if state.is_fresh else "STALE"


def refresh_mv(state: MaterializedViewState, *, fail: bool = False) -> MaterializedViewState:
    if fail:
        return MaterializedViewState(state.base_version, state.refreshed_version, "FAILED")
    return MaterializedViewState(state.base_version, state.base_version, "READY")


def query_guard(rows_scanned: int, execution_seconds: float, *, max_rows: int, max_seconds: float) -> str:
    if rows_scanned > max_rows:
        return "ABORT_MAX_SCAN_ROWS"
    if execution_seconds > max_seconds:
        return "ABORT_MAX_EXECUTION_SECONDS"
    return "ALLOW"


def mv_candidate_score(*, frequency_per_day: int, rows_scanned: int, result_rows: int) -> float:
    if frequency_per_day <= 0 or rows_scanned <= 0 or result_rows <= 0:
        return 0.0
    reduction = rows_scanned / result_rows
    return round(frequency_per_day * reduction, 3)


def is_mv_candidate(*, frequency_per_day: int, rows_scanned: int, result_rows: int, threshold: float = 1000.0) -> bool:
    return mv_candidate_score(
        frequency_per_day=frequency_per_day,
        rows_scanned=rows_scanned,
        result_rows=result_rows,
    ) >= threshold


def percentile95(values: Iterable[float]) -> float:
    data = sorted(float(v) for v in values)
    if not data:
        return 0.0
    idx = max(0, min(len(data) - 1, int(round(0.95 * (len(data) - 1)))))
    return data[idx]


def simulate_queue(durations_ms: Iterable[float], slots: int) -> dict:
    if slots < 1:
        raise ValueError("slots must be >= 1")
    available = [0.0] * slots
    queue_times = []
    completion_times = []
    for duration in durations_ms:
        slot = min(range(slots), key=lambda i: available[i])
        start = available[slot]
        queue_times.append(start)
        available[slot] = start + float(duration)
        completion_times.append(available[slot])
    return {
        "queries": len(queue_times),
        "slots": slots,
        "median_queue_ms": round(median(queue_times), 3) if queue_times else 0.0,
        "p95_queue_ms": round(percentile95(queue_times), 3),
        "max_queue_ms": round(max(queue_times), 3) if queue_times else 0.0,
        "makespan_ms": round(max(completion_times), 3) if completion_times else 0.0,
    }


def compare_workload(durations_ms: Iterable[float], primary_slots: int, secondary_slots: int = 0) -> dict:
    durations = list(durations_ms)
    primary = simulate_queue(durations, primary_slots)
    scaled = simulate_queue(durations, primary_slots + max(0, secondary_slots))
    return {
        "primary_only": primary,
        "with_concurrency_scaling_capacity": scaled,
        "queue_reduction_ms": round(primary["p95_queue_ms"] - scaled["p95_queue_ms"], 3),
    }


def tuning_outcome(base_ms: float, optimized_ms: float) -> str:
    if optimized_ms < base_ms:
        return "FASTER"
    if optimized_ms > base_ms:
        return "SLOWER_RETAIN_RESULT"
    return "EQUAL_RETAIN_RESULT"
