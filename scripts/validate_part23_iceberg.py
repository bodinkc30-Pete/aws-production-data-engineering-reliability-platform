from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "config" / "iceberg_lakehouse.json").read_text(encoding="utf-8-sig"))
TF = (ROOT / "infra" / "terraform" / "modules" / "iceberg_lakehouse" / "main.tf").read_text(encoding="utf-8")
CI = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
OUT = ROOT / "evidence" / "part-23" / "policy_validation.json"

errors = []
required_contract = {
    "table_format": "apache_iceberg",
    "format_version": 2,
    "file_format": "parquet",
    "catalog": "aws_glue_data_catalog",
    "compaction_strategy": "binpack",
    "schema_evolution_policy": "additive_nullable_only",
}
for key, expected in required_contract.items():
    if CONTRACT.get(key) != expected:
        errors.append(f"contract:{key}")

for token in [
    'resource "aws_glue_catalog_table" "orders"',
    'open_table_format_input',
    'version            = 2',
    'resource "aws_glue_catalog_table_optimizer" "compaction"',
    'resource "aws_glue_catalog_table_optimizer" "retention"',
]:
    if token not in TF:
        errors.append(f"terraform_missing:{token}")

if "iceberg-lakehouse-policy:" not in CI:
    errors.append("ci_gate_missing")
if CONTRACT.get("aws_runtime_status") != "NOT_RUN_SESSION_EXPIRED_COST_NOT_APPROVED":
    errors.append("aws_runtime_boundary")
if CONTRACT.get("persistent_resources_created") is not False:
    errors.append("persistent_resource_boundary")

report = {
    "part": 23,
    "contract_valid": not any(e.startswith("contract:") for e in errors),
    "terraform_design_valid": not any(e.startswith("terraform_missing:") for e in errors),
    "ci_lakehouse_gate_present": "ci_gate_missing" not in errors,
    "aws_runtime_status": CONTRACT.get("aws_runtime_status"),
    "persistent_resources_created": CONTRACT.get("persistent_resources_created"),
    "errors": errors,
    "passed": not errors,
}
OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
