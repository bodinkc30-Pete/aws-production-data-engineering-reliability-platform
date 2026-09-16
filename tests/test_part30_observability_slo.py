from __future__ import annotations

import json

import pytest
from pathlib import Path

from src.observability.slo import (
    AlertState,
    SLIObservation,
    SLODefinition,
    SLOWindow,
    build_dashboard_card,
    definition_from_config,
    evaluate_near_threshold,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "observability_slo.json").read_text(encoding="utf-8-sig"))


def d(name: str) -> SLODefinition:
    return definition_from_config(name, CONFIG["slis"][name])


def obs(metric: str, values: list[float]) -> tuple[SLIObservation, ...]:
    return tuple(SLIObservation(f"p{i+1}", metric, v) for i, v in enumerate(values))

def test_config_declares_all_required_slis():
    assert set(CONFIG["slis"]) == {
        "freshness", "completeness", "accuracy", "volume", "pipeline_availability"
    }


def test_freshness_threshold_good_and_bad():
    assert d("freshness").is_good(60.0)
    assert not d("freshness").is_good(60.1)


def test_completeness_threshold_good_and_bad():
    assert d("completeness").is_good(0.99)
    assert not d("completeness").is_good(0.989)


def test_accuracy_threshold_good_and_bad():
    assert d("accuracy").is_good(0.995)
    assert not d("accuracy").is_good(0.994)


def test_volume_range_good_and_bad():
    definition = d("volume")
    assert definition.is_good(0.80) and definition.is_good(1.20)
    assert not definition.is_good(0.79) and not definition.is_good(1.21)

def test_availability_is_technical_sli():
    assert d("pipeline_availability").is_good(1.0)
    assert not d("pipeline_availability").is_good(0.0)


def test_error_budget_allows_one_bad_period_at_95_percent_over_20():
    window = SLOWindow(d("freshness"), obs("freshness", [30.0] * 19 + [90.0]))
    assert window.allowed_bad == 1
    assert window.bad == 1
    assert window.remaining_budget == 0


def test_second_bad_period_breaches_budget():
    window = SLOWindow(d("freshness"), obs("freshness", [30.0] * 18 + [90.0, 120.0]))
    assert window.bad == 2
    assert window.status == "SLO_BREACH"
    assert window.burn_rate == pytest.approx(2.0)


def test_no_observations_do_not_create_false_failure():
    window = SLOWindow(d("accuracy"), ())
    assert window.compliance == 1.0
    assert window.bad == 0

def test_repeated_near_threshold_degradation_detected():
    definition = d("completeness")
    periods = evaluate_near_threshold(definition, obs("completeness", [0.999, 0.993, 0.992, 0.991]), 3)
    assert periods == ["p4"]


def test_near_threshold_streak_resets_after_healthy_value():
    definition = d("accuracy")
    periods = evaluate_near_threshold(definition, obs("accuracy", [0.996, 0.997, 1.0, 0.996, 0.997]), 3)
    assert periods == []


def test_alert_state_suppresses_duplicate_noise():
    state = AlertState(cooldown_periods=3)
    first = state.decide("freshness", 1, "BREACH")
    duplicate = state.decide("freshness", 2, "BREACH")
    assert first.notify is True
    assert duplicate.notify is False
    assert duplicate.reason == "SUPPRESSED_DUPLICATE"


def test_alert_notifies_again_after_cooldown():
    state = AlertState(cooldown_periods=3)
    assert state.decide("accuracy", 1, "BREACH").notify
    assert state.decide("accuracy", 4, "BREACH").notify

def test_dashboard_separates_technical_and_data_status():
    freshness = SLOWindow(d("freshness"), obs("freshness", [120.0] * 2 + [30.0] * 18))
    availability = SLOWindow(d("pipeline_availability"), obs("pipeline_availability", [1.0] * 20))
    card = build_dashboard_card([freshness, availability])
    assert card["technical_status"] == "HEALTHY"
    assert card["data_status"] == "BREACH"
    assert card["overall_status"] == "BREACH"


def test_dq_rate_breach_consumes_accuracy_budget():
    values = [1.0] * 18 + [0.98, 0.97]
    window = SLOWindow(d("accuracy"), obs("accuracy", values))
    assert window.status == "SLO_BREACH"


def test_volume_anomaly_consumes_budget():
    values = [1.0] * 19 + [1.40]
    window = SLOWindow(d("volume"), obs("volume", values))
    assert window.bad == 1
    assert window.remaining_budget == 0


def test_card_contains_actionable_budget_fields():
    card = SLOWindow(d("completeness"), obs("completeness", [1.0] * 20)).card()
    for key in ["compliance", "slo_target", "allowed_bad_periods", "remaining_budget", "burn_rate", "status"]:
        assert key in card


def test_truth_rule_is_explicit_in_config():
    assert CONFIG["truth_rule"] == "Technical SUCCESS does not imply Data SUCCESS"

