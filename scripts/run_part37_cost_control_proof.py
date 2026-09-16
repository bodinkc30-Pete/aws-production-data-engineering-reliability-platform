from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.finops.cost_control import attribute_cost, evaluate_budget, detect_cost_anomaly, evaluate_teardown

policy = json.loads((ROOT / "config" / "finops_cost_control.json").read_text(encoding="utf-8"))

def tags(workload):
    return {"Project":"p09","Environment":"dev","Owner":"data-platform","CostCenter":"portfolio","Workload":workload,"ManagedBy":"terraform","TTL":"ephemeral"}

records = [
    {"resource_id":"sample-ingestion-1","estimated_cost_usd":1.25,"tags":tags("ingestion")},
    {"resource_id":"sample-warehouse-1","estimated_cost_usd":2.75,"tags":tags("warehouse")},
    {"resource_id":"sample-ingestion-2","estimated_cost_usd":0.75,"tags":tags("ingestion")},
]
attribution = attribute_cost(records, policy)
budget = evaluate_budget(attribution["total_estimated_cost_usd"], policy["budget_design"]["monthly_portfolio_limit_usd"], policy["budget_design"]["warning_percent"], policy["budget_design"]["hard_percent"])
anomaly = detect_cost_anomaly(4.0, attribution["total_estimated_cost_usd"], policy["anomaly_design"]["minimum_absolute_usd"], policy["anomaly_design"]["minimum_percentage"])
teardown = evaluate_teardown([r["resource_id"] for r in records], [])
report = {
    "part":37,
    "proof_type":"SANITIZED_SYNTHETIC_COST_CONTROL_PROOF",
    "attribution":attribution,
    "budget":budget,
    "anomaly":anomaly,
    "teardown":teardown,
    "billing_data_verified":False,
    "credits_verified":False,
    "authenticated_aws_runtime":False,
    "persistent_resources_created":False,
    "incremental_aws_resource_cost":0,
}
report["passed"] = attribution["passed"] and budget["status"] != "BLOCKED" and not anomaly["anomaly"] and teardown["passed"]
out = ROOT / "evidence" / "part-37" / "cost_control_proof.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)