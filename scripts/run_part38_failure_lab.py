from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.release.enterprise_acceptance_v2 import evaluate_release_inputs, validate_claim_record

cases = {
    "part_closure_incomplete": evaluate_release_inputs(False, True, True, True, True),
    "failure_evidence_missing": evaluate_release_inputs(True, False, True, True, True),
    "cross_wave_regression_failed": evaluate_release_inputs(True, True, False, True, True),
    "portfolio_package_incomplete": evaluate_release_inputs(True, True, True, False, True),
    "billing_overclaim": validate_claim_record({"billing_data_verified": False, "exact_bill_claimed": True, "credits_verified": False, "credit_balance_claimed": False}),
    "credit_overclaim": validate_claim_record({"billing_data_verified": False, "exact_bill_claimed": False, "credits_verified": False, "credit_balance_claimed": True}),
}
expected = {
    "part_closure_incomplete": "PART_CLOSURE_INCOMPLETE",
    "failure_evidence_missing": "FAILURE_EVIDENCE_MISSING",
    "cross_wave_regression_failed": "CROSS_WAVE_REGRESSION_FAILED",
    "portfolio_package_incomplete": "PORTFOLIO_PACKAGE_INCOMPLETE",
}
for name, reason in expected.items():
    cases[name]["detected"] = cases[name].get("reason") == reason and cases[name].get("passed") is False
cases["billing_overclaim"]["detected"] = "UNSUPPORTED_BILLING_CLAIM" in cases["billing_overclaim"]["violations"]
cases["credit_overclaim"]["detected"] = "UNSUPPORTED_CREDIT_CLAIM" in cases["credit_overclaim"]["violations"]
report = {"part": 38, "failure_cases": cases, "passed": all(v.get("detected") is True for v in cases.values())}
out = ROOT / "evidence" / "part-38" / "failure_lab.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
