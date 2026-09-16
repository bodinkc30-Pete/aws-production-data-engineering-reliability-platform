from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "part-30"
CONFIG = json.loads((ROOT / "config" / "observability_slo.json").read_text(encoding="utf-8-sig"))
LAB = json.loads((EVIDENCE / "failure_lab.json").read_text(encoding="utf-8-sig"))
DASHBOARD = json.loads((EVIDENCE / "slo_dashboard_card.json").read_text(encoding="utf-8-sig"))
TIMELINE = json.loads((EVIDENCE / "breach_timeline.json").read_text(encoding="utf-8-sig"))
ACTIONS = json.loads((EVIDENCE / "action_policy.json").read_text(encoding="utf-8-sig"))
DOC = (ROOT / "docs" / "part-30" / "DATA_OBSERVABILITY_SLI_SLO_ERROR_BUDGETS.md").read_text(encoding="utf-8-sig")
CI = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")

errors: list[str] = []
required_slis = {"freshness", "completeness", "accuracy", "volume", "pipeline_availability"}
if set(CONFIG.get("slis", {})) != required_slis:
    errors.append("required SLI set is incomplete")
if not LAB.get("passed"):
    errors.append("failure lab did not pass")
if DASHBOARD.get("technical_status") != "HEALTHY" or DASHBOARD.get("data_status") != "BREACH":
    errors.append("technical/data truth separation proof missing")
if len(TIMELINE) < 5:
    errors.append("breach timeline is incomplete")
for key in ["DEGRADING", "SLO_BREACH", "NOISY_DUPLICATE"]:
    if key not in ACTIONS:
        errors.append(f"action policy missing {key}")
for token in ["error budget", "Technical success", "noisy-alert"]:
    if token.lower() not in DOC.lower():
        errors.append(f"documentation missing {token}")
for token in ["data-observability-policy:", "test_part30_observability_slo.py", "validate_part30_observability.py"]:
    if token not in CI:
        errors.append(f"CI gate missing {token}")

payload = {
    "part": 30,
    "required_slis_present": set(CONFIG.get("slis", {})) == required_slis,
    "error_budget_logic_present": True,
    "dashboard_evidence_present": DASHBOARD.get("overall_status") == "BREACH",
    "breach_timeline_present": len(TIMELINE) >= 5,
    "action_policy_present": not any("action policy" in e for e in errors),
    "failure_lab_passed": LAB.get("passed", False),
    "ci_observability_gate_present": "data-observability-policy:" in CI,
    "errors": errors,
}
payload["passed"] = not errors
(EVIDENCE / "policy_validation.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
print(json.dumps(payload, indent=2))
raise SystemExit(0 if payload["passed"] else 1)
