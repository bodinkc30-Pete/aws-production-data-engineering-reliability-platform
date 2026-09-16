from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.finops.cost_control import validate_tags, evaluate_budget, detect_cost_anomaly, evaluate_runtime, evaluate_teardown

policy = json.loads((ROOT / "config" / "finops_cost_control.json").read_text(encoding="utf-8"))
good = {"Project":"p09","Environment":"dev","Owner":"data-platform","CostCenter":"portfolio","Workload":"warehouse","ManagedBy":"terraform","TTL":"ephemeral"}
bad = dict(good); bad.pop("CostCenter")
cases = {
    "untagged_resource": {**validate_tags(bad, policy), "expected_reason":"UNTAGGED_RESOURCE"},
    "unexpected_always_on": {**evaluate_runtime("redshift-serverless", 25, policy["usage_limits"]["redshift_serverless_max_runtime_hours"], False), "expected_reason":"UNEXPECTED_ALWAYS_ON_RESOURCE"},
    "threshold_breach": {**evaluate_budget(10.01, policy["budget_design"]["monthly_portfolio_limit_usd"], 80, 100), "expected_reason":"BUDGET_THRESHOLD_BREACH"},
    "teardown_failure": {**evaluate_teardown(["r1","r2"],["r2"]), "expected_reason":"TEARDOWN_FAILURE"},
    "cost_anomaly": {**detect_cost_anomaly(2.0,4.0,1.0,50), "expected_reason":"COST_ANOMALY_DETECTED"}
}
for value in cases.values():
    value["detected"] = value.get("reason") == value["expected_reason"]
report = {"part":37,"failure_cases":cases,"passed":all(v["detected"] for v in cases.values())}
out = ROOT / "evidence" / "part-37" / "failure_lab.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)