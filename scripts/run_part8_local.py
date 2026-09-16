from pathlib import Path
import json, sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.monitoring.incident_ops import build_part8_scenario

EVID = ROOT / "evidence" / "part-08"
EVID.mkdir(parents=True, exist_ok=True)

scenario = build_part8_scenario(ROOT)
(EVID / "incident_recovery_scenario.json").write_text(
    json.dumps(scenario, indent=2), encoding="utf-8"
)

incident = scenario["incident_run"]
recovery = scenario["recovery_run"]
summary = {
    "technical_success_but_data_fail": incident["technical_status"] == "SUCCEEDED" and incident["data_status"] == "FAIL",
    "publication_blocked": incident["publication_status"] == "BLOCKED",
    "missing_rate_anomaly_detected": bool(scenario["anomalies"]),
    "no_retry_for_data_defect": scenario["retry_decision"]["retryable"] is False,
    "recovery_published": recovery["publication_status"] == "PUBLISHED",
    "post_recovery_reconciliation_passed": scenario["reconciliation"]["passed"] is True,
}
summary["passed"] = all(summary.values())
(EVID / "part8_local_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
raise SystemExit(0 if summary["passed"] else 2)
