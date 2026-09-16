from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

contract = json.loads((ROOT / "config" / "cdc_contract.json").read_text(encoding="utf-8-sig"))
module = (ROOT / "infra" / "terraform" / "modules" / "dms_cdc" / "main.tf").read_text(encoding="utf-8-sig")
errors: list[str] = []

if contract.get("migration_type") != "cdc":
    errors.append("migration_type_must_be_cdc")
if contract.get("operations") != ["INSERT", "UPDATE", "DELETE"]:
    errors.append("cdc_operations_incomplete")
if contract.get("target_table_prep_mode") != "DO_NOTHING":
    errors.append("target_table_prep_mode_invalid")
if contract.get("persistent_resources_created") is not False:
    errors.append("runtime_truth_boundary_invalid")

required_tokens = [
    'migration_type           = "cdc"',
    'TargetTablePrepMode = "DO_NOTHING"',
    'TaskRecoveryTableEnabled = true',
    'EnableValidation = true',
    'secrets_manager_arn',
    'publicly_accessible',
]
for token in required_tokens:
    if token not in module:
        errors.append(f"terraform_missing:{token}")
if "password" in module.lower():
    errors.append("embedded_password_forbidden")

report = {
    "part": 19,
    "contract_valid": not any(e.startswith(("migration_", "cdc_", "target_", "runtime_")) for e in errors),
    "terraform_dms_design_valid": not any(e.startswith("terraform_") for e in errors),
    "secrets_reference_only": "embedded_password_forbidden" not in errors,
    "aws_runtime_status": contract["aws_runtime_status"],
    "persistent_resources_created": contract["persistent_resources_created"],
    "errors": errors,
    "passed": not errors,
}
out = ROOT / "evidence" / "part-19" / "policy_validation.json"
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
