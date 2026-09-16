from __future__ import annotations

from dataclasses import dataclass
from math import floor
from typing import Iterable


@dataclass(frozen=True)
class SLODefinition:
    name: str
    direction: str
    slo_target: float
    threshold: float | None = None
    lower: float | None = None
    upper: float | None = None
    warning_margin: float = 0.0

    def is_good(self, value: float) -> bool:
        if self.direction == "gte":
            return value >= float(self.threshold)
        if self.direction == "lte":
            return value <= float(self.threshold)
        if self.direction == "range":
            return float(self.lower) <= value <= float(self.upper)
        raise ValueError(f"unsupported direction: {self.direction}")

    def is_near_threshold(self, value: float) -> bool:
        if not self.is_good(value) or self.warning_margin <= 0:
            return False
        if self.direction == "gte":
            return value < float(self.threshold) + self.warning_margin
        if self.direction == "lte":
            return value > float(self.threshold) * (1.0 - self.warning_margin)
        if self.direction == "range":
            low = float(self.lower) + self.warning_margin
            high = float(self.upper) - self.warning_margin
            return value < low or value > high
        return False


@dataclass(frozen=True)
class SLIObservation:
    period: str
    metric: str
    value: float
    technical_success: bool = True
    data_success: bool = True


@dataclass(frozen=True)
class SLOWindow:
    definition: SLODefinition
    observations: tuple[SLIObservation, ...]

    @property
    def total(self) -> int:
        return len(self.observations)

    @property
    def bad(self) -> int:
        return sum(not self.definition.is_good(o.value) for o in self.observations)

    @property
    def good(self) -> int:
        return self.total - self.bad

    @property
    def compliance(self) -> float:
        return 1.0 if self.total == 0 else self.good / self.total

    @property
    def allowed_bad(self) -> int:
        return floor((1.0 - self.definition.slo_target) * self.total + 1e-12)

    @property
    def remaining_budget(self) -> int:
        return max(0, self.allowed_bad - self.bad)

    @property
    def burn_rate(self) -> float:
        budget_fraction = 1.0 - self.definition.slo_target
        if budget_fraction <= 0:
            return float("inf") if self.bad else 0.0
        observed_error = 0.0 if self.total == 0 else self.bad / self.total
        return observed_error / budget_fraction

    @property
    def status(self) -> str:
        if self.bad > self.allowed_bad:
            return "SLO_BREACH"
        if self.remaining_budget == 0 and self.bad > 0:
            return "BUDGET_EXHAUSTED"
        return "HEALTHY"

    def card(self) -> dict:
        return {
            "metric": self.definition.name,
            "good_periods": self.good,
            "bad_periods": self.bad,
            "total_periods": self.total,
            "compliance": round(self.compliance, 6),
            "slo_target": self.definition.slo_target,
            "allowed_bad_periods": self.allowed_bad,
            "remaining_budget": self.remaining_budget,
            "burn_rate": round(self.burn_rate, 3),
            "status": self.status,
        }

@dataclass(frozen=True)
class AlertDecision:
    metric: str
    period_index: int
    severity: str
    notify: bool
    reason: str


@dataclass
class AlertState:
    cooldown_periods: int = 3
    last_notified: dict[str, int] | None = None

    def __post_init__(self) -> None:
        if self.last_notified is None:
            self.last_notified = {}

    def decide(self, metric: str, period_index: int, severity: str) -> AlertDecision:
        key = f"{metric}:{severity}"
        previous = self.last_notified.get(key)
        notify = previous is None or period_index - previous >= self.cooldown_periods
        if notify:
            self.last_notified[key] = period_index
        reason = "NEW_OR_COOLDOWN_EXPIRED" if notify else "SUPPRESSED_DUPLICATE"
        return AlertDecision(metric, period_index, severity, notify, reason)

def evaluate_near_threshold(
    definition: SLODefinition,
    observations: Iterable[SLIObservation],
    consecutive: int = 3,
) -> list[str]:
    streak = 0
    periods: list[str] = []
    for obs in observations:
        if definition.is_near_threshold(obs.value):
            streak += 1
            if streak >= consecutive:
                periods.append(obs.period)
        else:
            streak = 0
    return periods


def build_dashboard_card(windows: Iterable[SLOWindow]) -> dict:
    cards = [window.card() for window in windows]
    technical = next((c for c in cards if c["metric"] == "pipeline_availability"), None)
    data_cards = [c for c in cards if c["metric"] != "pipeline_availability"]
    data_status = "BREACH" if any(c["status"] != "HEALTHY" for c in data_cards) else "HEALTHY"
    technical_status = "BREACH" if technical and technical["status"] != "HEALTHY" else "HEALTHY"
    return {
        "technical_status": technical_status,
        "data_status": data_status,
        "overall_status": "BREACH" if "BREACH" in {technical_status, data_status} else "HEALTHY",
        "slis": cards,
    }


def definition_from_config(name: str, payload: dict) -> SLODefinition:
    return SLODefinition(
        name=name,
        direction=payload["direction"],
        slo_target=float(payload["slo_target"]),
        threshold=payload.get("threshold"),
        lower=payload.get("lower"),
        upper=payload.get("upper"),
        warning_margin=float(payload.get("warning_margin", 0.0)),
    )
