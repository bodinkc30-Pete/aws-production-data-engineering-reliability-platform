from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "analytics" / "dbt" / "p09_analytics"
EVIDENCE = ROOT / "evidence" / "part-25"
errors = []

required = [
    PROJECT / "dbt_project.yml",
    PROJECT / "profiles.yml",
    PROJECT / "models" / "staging" / "stg_orders.sql",
    PROJECT / "models" / "intermediate" / "int_order_enriched.sql",
    PROJECT / "models" / "marts" / "fct_orders.sql",
    PROJECT / "tests" / "assert_non_negative_amount.sql",
    PROJECT / "tests" / "assert_status_domain.sql",
]
for path in required:
    if not path.exists():
        errors.append(f"missing:{path.relative_to(ROOT)}")

manifest_path = PROJECT / "target" / "manifest.json"
catalog_path = PROJECT / "target" / "catalog.json"
if not manifest_path.exists(): errors.append("missing:dbt manifest")
if not catalog_path.exists(): errors.append("missing:dbt catalog")

if manifest_path.exists():
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    models = [v for v in manifest.get("nodes", {}).values() if v.get("resource_type") == "model"]
    tests = [v for v in manifest.get("nodes", {}).values() if v.get("resource_type") == "test"]
    if len(models) != 4: errors.append(f"model_count:{len(models)}")
    if len(tests) < 20: errors.append(f"test_count:{len(tests)}")
    if len(manifest.get("sources", {})) != 2: errors.append("source_count")
    if len(manifest.get("exposures", {})) != 1: errors.append("exposure_count")

failure_path = EVIDENCE / "failure_lab.json"
if not failure_path.exists():
    errors.append("missing:failure_lab")
else:
    failure = json.loads(failure_path.read_text(encoding="utf-8"))
    if not failure.get("passed"):
        errors.append("failure_lab_failed")

workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
if "dbt-analytics-policy:" not in workflow:
    errors.append("missing:dbt_ci_gate")

report = {
    "part": 25,
    "dbt_project_valid": not any(e.startswith("missing:") for e in errors),
    "manifest_lineage_valid": manifest_path.exists() and not any("count" in e for e in errors),
    "failure_lab_valid": failure_path.exists() and "failure_lab_failed" not in errors,
    "ci_gate_present": "missing:dbt_ci_gate" not in errors,
    "errors": errors,
    "passed": not errors,
}
EVIDENCE.mkdir(parents=True, exist_ok=True)
(EVIDENCE / "policy_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
