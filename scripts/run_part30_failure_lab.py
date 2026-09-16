from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.observability.slo import (
    AlertState,
    SLIObservation,
    SLOWindow,
    build_dashboard_card,
    definition_from_config,
    evaluate_near_threshold,
)

EVIDENCE = ROOT / "evidence" / "part-30"
CONFIG = json.loads((ROOT / "config" / "observability_slo.json").read_text(encoding="utf-8-sig"))


def definition(name: str):
    return definition_from_config(name, CONFIG["slis"][name])


def series(metric: str, values: list[float]):
    return tuple(SLIObservation(f"p{i+1:02d}", metric, v) for i, v in enumerate(values))

freshness_values = [30.0] * 18 + [75.0, 90.0]
accuracy_values = [0.999] * 18 + [0.990, 0.980]
completeness_values = [1.0] * 16 + [0.993, 0.992, 0.991, 1.0]
volume_values = [1.0] * 20
availability_values = [1.0] * 20

windows = [
    SLOWindow(definition("freshness"), series("freshness", freshness_values)),
    SLOWindow(definition("completeness"), series("completeness", completeness_values)),
    SLOWindow(definition("accuracy"), series("accuracy", accuracy_values)),
    SLOWindow(definition("volume"), series("volume", volume_values)),
    SLOWindow(definition("pipeline_availability"), series("pipeline_availability", availability_values)),
]

dashboard = build_dashboard_card(windows)
degradation_periods = evaluate_near_threshold(
    definition("completeness"), windows[1].observations, CONFIG["near_threshold_consecutive"]
)

alert_state = AlertState(cooldown_periods=CONFIG["alert_cooldown_periods"])
alert_decisions = [
    alert_state.decide("freshness", idx, "BREACH")
    for idx in [18, 19, 20, 21, 22]
]

breach_timeline = [
    {"period": "p19", "metric": "freshness", "value": 75.0, "event": "THRESHOLD_BREACH"},
    {"period": "p20", "metric": "freshness", "value": 90.0, "event": "SLO_BREACH"},
    {"period": "p19", "metric": "accuracy", "value": 0.990, "event": "THRESHOLD_BREACH"},
    {"period": "p20", "metric": "accuracy", "value": 0.980, "event": "SLO_BREACH"},
    {"period": degradation_periods[-1], "metric": "completeness", "value": 0.991, "event": "DEGRADING"},
]

action_policy = {
    "HEALTHY": "NO_ACTION",
    "DEGRADING": "OPEN_INVESTIGATION_NO_PAGE",
    "BUDGET_EXHAUSTED": "ESCALATE_OWNER_AND_FREEZE_RISKY_CHANGE",
    "SLO_BREACH": "PAGE_OWNER_BLOCK_PUBLICATION_AND_START_RCA",
    "NOISY_DUPLICATE": "SUPPRESS_WITH_COOLDOWN_KEEP_TIMELINE",
}

lab = {
    "part": 30,
    "freshness_breach": next(c for c in dashboard["slis"] if c["metric"] == "freshness")["status"] == "SLO_BREACH",
    "dq_rate_breach": next(c for c in dashboard["slis"] if c["metric"] == "accuracy")["status"] == "SLO_BREACH",
    "near_threshold_degradation": degradation_periods,
    "technical_status": dashboard["technical_status"],
    "data_status": dashboard["data_status"],
    "noisy_alert_notifications": sum(d.notify for d in alert_decisions),
    "noisy_alert_suppressed": sum(not d.notify for d in alert_decisions),
    "alert_decisions": [d.__dict__ for d in alert_decisions],
}
lab["passed"] = (
    lab["freshness_breach"]
    and lab["dq_rate_breach"]
    and bool(lab["near_threshold_degradation"])
    and lab["technical_status"] == "HEALTHY"
    and lab["data_status"] == "BREACH"
    and lab["noisy_alert_suppressed"] >= 2
)

EVIDENCE.mkdir(parents=True, exist_ok=True)
(EVIDENCE / "slo_dashboard_card.json").write_text(json.dumps(dashboard, indent=2) + "\n", encoding="utf-8")
(EVIDENCE / "breach_timeline.json").write_text(json.dumps(breach_timeline, indent=2) + "\n", encoding="utf-8")
(EVIDENCE / "action_policy.json").write_text(json.dumps(action_policy, indent=2) + "\n", encoding="utf-8")
(EVIDENCE / "failure_lab.json").write_text(json.dumps(lab, indent=2) + "\n", encoding="utf-8")
print(json.dumps(lab, indent=2))
raise SystemExit(0 if lab["passed"] else 1)
