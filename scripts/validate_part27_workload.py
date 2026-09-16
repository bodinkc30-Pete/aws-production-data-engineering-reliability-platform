from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
cfg = json.loads((ROOT / "config" / "redshift_workload.json").read_text(encoding="utf-8"))
errors = []

required_files = [
    ROOT / "sql" / "part-27" / "00_materialized_views.sql",
    ROOT / "sql" / "part-27" / "01_workload_monitoring.sql",
    ROOT / "sql" / "part-27" / "02_query_plan_comparison.sql",
    ROOT / "scripts" / "run_part27_duckdb_runtime.py",
    ROOT / "scripts" / "run_part27_failure_lab.py",
    ROOT / "tests" / "test_part27_redshift_workload.py",
]
for path in required_files:
    if not path.exists():
        errors.append(f"missing:{path.relative_to(ROOT)}")

ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
if "redshift-workload-policy:" not in ci:
    errors.append("missing_ci_gate")
if cfg.get("persistent_resources_created") is not False:
    errors.append("persistent_resource_overclaim")
if cfg.get("aws_runtime_status") != "NOT_RUN_SESSION_EXPIRED_COST_NOT_APPROVED":
    errors.append("aws_runtime_boundary_mismatch")

report = {
    "part": 27,
    "contract_valid": len(errors) == 0,
    "mv_design_present": (ROOT / "sql" / "part-27" / "00_materialized_views.sql").exists(),
    "workload_monitoring_present": (ROOT / "sql" / "part-27" / "01_workload_monitoring.sql").exists(),
    "query_plan_comparison_present": (ROOT / "sql" / "part-27" / "02_query_plan_comparison.sql").exists(),
    "ci_workload_gate_present": "redshift-workload-policy:" in ci,
    "aws_runtime_status": cfg.get("aws_runtime_status"),
    "persistent_resources_created": cfg.get("persistent_resources_created"),
    "errors": errors,
}
report["passed"] = len(errors) == 0
out = ROOT / "evidence" / "part-27" / "policy_validation.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
