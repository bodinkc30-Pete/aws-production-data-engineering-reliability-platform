from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT / "config" / "cross_engine_reconciliation.json").read_text(encoding="utf-8"))
runtime = json.loads((ROOT / "evidence" / "part-28" / "cross_engine_runtime.json").read_text(encoding="utf-8"))
failure = json.loads((ROOT / "evidence" / "part-28" / "failure_lab.json").read_text(encoding="utf-8"))
ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
athena_sql = (ROOT / "sql" / "part-28" / "athena_reconciliation.sql").read_text(encoding="utf-8").lower()
redshift_sql = (ROOT / "sql" / "part-28" / "redshift_reconciliation.sql").read_text(encoding="utf-8").lower()

errors = []
if config.get("part") != 28 or config.get("reference_engine") != "s3_parquet":
    errors.append("invalid Part 28 reconciliation contract")
if config.get("null_zero_policy") != "DISTINCT_SEMANTIC_STATES":
    errors.append("NULL-vs-zero truth policy missing")
if not runtime.get("passed") or runtime.get("runtime") != "actual_local_compatible_cross_engine":
    errors.append("actual local-compatible cross-engine runtime proof missing")
if not failure.get("passed"):
    errors.append("failure lab did not pass")

required_issues = {
    "missing_partition_detected",
    "duplicate_warehouse_row_detected",
    "amount_mismatch_detected",
    "null_vs_zero_detected",
}
if not all(failure.get(name) for name in required_issues):
    errors.append("required Part 28 failure proof incomplete")
if "sha256" not in athena_sql or "count(distinct transaction_id)" not in athena_sql:
    errors.append("Athena reconciliation SQL incomplete")
if "sha2(" not in redshift_sql or "count(distinct transaction_id)" not in redshift_sql:
    errors.append("Redshift reconciliation SQL incomplete")
if "cross-engine-reconciliation-policy:" not in ci:
    errors.append("Part 28 CI gate missing")
if config.get("persistent_resources_created") is not False:
    errors.append("unexpected persistent AWS resource claim")

report = {
    "part": 28,
    "contract_valid": not errors,
    "runtime_valid": runtime.get("passed", False),
    "failure_recovery_valid": failure.get("passed", False),
    "athena_sql_design_valid": "sha256" in athena_sql,
    "redshift_sql_design_valid": "sha2(" in redshift_sql,
    "ci_reconciliation_gate_present": "cross-engine-reconciliation-policy:" in ci,
    "aws_runtime_status": config.get("aws_runtime_status"),
    "persistent_resources_created": config.get("persistent_resources_created"),
    "errors": errors,
    "passed": not errors,
}
out = ROOT / "evidence" / "part-28" / "policy_validation.json"
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
