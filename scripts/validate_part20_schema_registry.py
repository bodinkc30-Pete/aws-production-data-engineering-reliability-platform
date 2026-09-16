from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "schema_registry.json").read_text(encoding="utf-8-sig"))
MODULE = (ROOT / "infra" / "terraform" / "modules" / "schema_registry" / "main.tf").read_text(encoding="utf-8-sig")
VARIABLES = (ROOT / "infra" / "terraform" / "modules" / "schema_registry" / "variables.tf").read_text(encoding="utf-8-sig")
WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")

errors = []
if CONFIG.get("compatibility") != "BACKWARD_ALL": errors.append("compatibility_not_backward_all")
if CONFIG.get("consumer_unknown_field_policy") != "IGNORE": errors.append("unknown_field_policy_not_tolerant")
if CONFIG.get("persistent_resources_created") is not False: errors.append("runtime_claim_invalid")
for token in ['resource "aws_glue_registry" "this"', 'resource "aws_glue_schema" "this"', 'data_format       = "JSON"', 'compatibility     = var.compatibility']:
    if token not in MODULE: errors.append(f"terraform_missing:{token}")
for mode in CONFIG["allowed_compatibility_modes"]:
    if f'"{mode}"' not in VARIABLES: errors.append(f"mode_missing:{mode}")
for token in ["schema-contract-policy", "test_part20_schema_evolution.py", "run_part20_failure_lab.py"]:
    if token not in WORKFLOW: errors.append(f"workflow_missing:{token}")
report = {"part": 20, "contract_valid": not errors, "terraform_design_valid": not any(e.startswith("terraform_") for e in errors), "ci_contract_gate_present": not any(e.startswith("workflow_") for e in errors), "aws_runtime_status": CONFIG["aws_runtime_status"], "persistent_resources_created": False, "errors": errors, "passed": not errors}
out = ROOT / "evidence" / "part-20" / "policy_validation.json"
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
