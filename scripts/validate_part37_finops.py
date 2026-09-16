from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
policy = json.loads((ROOT / "config" / "finops_cost_control.json").read_text(encoding="utf-8"))
errors = []
required_tags = ["Project","Environment","Owner","CostCenter","Workload","ManagedBy","TTL"]
if policy.get("part") != 37: errors.append("wrong_part")
if policy.get("required_tags") != required_tags: errors.append("required_tags")
truth = policy.get("truth_boundary", {})
for key, expected in {"billing_data_verified":False,"authenticated_aws_runtime":False,"persistent_resources_created":False,"incremental_aws_resource_cost":0}.items():
    if truth.get(key) != expected: errors.append(f"truth:{key}")
proof_path = ROOT / "evidence" / "part-37" / "cost_control_proof.json"
lab_path = ROOT / "evidence" / "part-37" / "failure_lab.json"
proof = json.loads(proof_path.read_text(encoding="utf-8")) if proof_path.exists() else {}
lab = json.loads(lab_path.read_text(encoding="utf-8")) if lab_path.exists() else {}
if not proof.get("passed"): errors.append("proof_failed")
if not lab.get("passed"): errors.append("failure_lab_failed")
ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
if "finops-cost-control-policy" not in ci: errors.append("ci_gate_missing")
tf = ROOT / "infra" / "terraform" / "modules" / "finops_cost_control" / "main.tf"
if not tf.exists(): errors.append("terraform_missing")
else:
    text = tf.read_text(encoding="utf-8")
    for token in ["aws_budgets_budget","aws_ce_anomaly_monitor","aws_ce_anomaly_subscription"]:
        if token not in text: errors.append(f"terraform:{token}")
report = {"part":37,"required_tags_valid":policy.get("required_tags")==required_tags,"cost_proof_valid":bool(proof.get("passed")),"failure_lab_valid":bool(lab.get("passed")),"ci_gate_present":"finops-cost-control-policy" in ci,"billing_data_verified":False,"authenticated_aws_runtime":False,"persistent_resources_created":False,"incremental_aws_resource_cost":0,"errors":errors,"passed":not errors}
out = ROOT / "evidence" / "part-37" / "policy_validation.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)