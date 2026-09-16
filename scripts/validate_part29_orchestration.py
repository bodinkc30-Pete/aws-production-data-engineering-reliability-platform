from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "part-29"

config = json.loads((ROOT / "config" / "airflow_orchestration.json").read_text(encoding="utf-8-sig"))
failure = json.loads((EVIDENCE / "failure_lab.json").read_text(encoding="utf-8-sig"))
runtime = json.loads((EVIDENCE / "airflow_parse_runtime.json").read_text(encoding="utf-8-sig"))
dag_log = (EVIDENCE / "airflow_dag_test.log").read_text(encoding="utf-8-sig", errors="replace")
dag_text = (ROOT / "dags" / "part29_p09_pipeline.py").read_text(encoding="utf-8-sig")
requirements = (ROOT / "requirements" / "part29-mwaa.txt").read_text(encoding="utf-8-sig")
ci_text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")

errors: list[str] = []
if config["airflow_version"] != "3.3.1" or config["mwaa_amazon_provider_version"] != "9.34.0":
    errors.append("MWAA version contract mismatch")
if not failure.get("passed"):
    errors.append("failure lab did not pass")
if not runtime.get("passed"):
    errors.append("actual Airflow parse runtime did not pass")
if "state=success" not in dag_log or "publication_status': 'PUBLISHED'" not in dag_log:
    errors.append("Airflow DAG test success/publication proof missing")
for token in ["max_active_runs=1", "max_active_tasks=4", "pool=POOL", "run_mode", "business_date"]:
    if token not in dag_text:
        errors.append(f"DAG contract missing: {token}")
for token in ["constraints-3.3.1/constraints-3.12.txt", "apache-airflow==3.3.1", "apache-airflow-providers-amazon[aiobotocore]==9.34.0"]:
    if token not in requirements:
        errors.append(f"requirements contract missing: {token}")
for token in ["airflow-orchestration-policy:", "Validate Part 29 policy", "Run Part 29 Airflow DAG test"]:
    if token not in ci_text:
        errors.append(f"CI gate missing: {token}")

payload = {
    "part": 29,
    "contract_valid": not errors,
    "airflow_runtime_valid": runtime.get("passed", False) and "state=success" in dag_log,
    "failure_lab_valid": failure.get("passed", False),
    "mwaa_operator_compatibility_valid": len(runtime.get("operator_imports", {})) == 4,
    "ci_orchestration_gate_present": "airflow-orchestration-policy:" in ci_text,
    "mwaa_runtime_status": config["mwaa_runtime_status"],
    "persistent_resources_created": config["persistent_resources_created"],
    "errors": errors,
}
payload["passed"] = not errors
OUT = EVIDENCE / "policy_validation.json"
OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
print(json.dumps(payload, indent=2))
raise SystemExit(0 if payload["passed"] else 1)
