from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
contract = json.loads((ROOT / "config" / "redshift_scd2.json").read_text(encoding="utf-8"))
apply_sql = (ROOT / "sql" / "part-26" / "01_apply_scd2_redshift.sql").read_text(encoding="utf-8").lower()
validation_sql = (ROOT / "sql" / "part-26" / "02_validation_and_reconciliation.sql").read_text(encoding="utf-8").lower()
ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

errors = []
if contract.get("part") != 26:
    errors.append("wrong_part")
for key in (
    "surrogate_key",
    "validity_model",
    "late_change_rule",
    "duplicate_event_rule",
    "delete_rule",
):
    if not contract.get(key):
        errors.append(f"missing_contract_{key}")

for token in ("begin transaction", "merge into", "row_number()", "fnv_hash", "lead(effective_at)", "end transaction"):
    if token not in apply_sql:
        errors.append(f"missing_sql_{token}")
if "overlap" not in validation_sql or "canonical_source_events" not in validation_sql:
    errors.append("missing_validation_or_reconciliation")
if re.search(r"coalesce\s*\([^,]+,\s*0\s*\)", apply_sql + validation_sql):
    errors.append("unsafe_blanket_zero_coalesce")

if "scd2-warehouse-policy:" not in ci:
    errors.append("missing_ci_scd2_gate")
if contract.get("persistent_resources_created") is not False:
    errors.append("persistent_resource_claim_must_be_false")
if contract.get("aws_runtime") != "NOT_RUN_SESSION_EXPIRED_COST_NOT_APPROVED":
    errors.append("aws_runtime_boundary_changed")

report = {
    "part": 26,
    "contract_valid": not any(e.startswith("missing_contract") or e == "wrong_part" for e in errors),
    "redshift_sql_design_valid": not any(e.startswith("missing_sql") for e in errors),
    "null_semantics_valid": "unsafe_blanket_zero_coalesce" not in errors,
    "ci_scd2_gate_present": "missing_ci_scd2_gate" not in errors,
    "aws_runtime_status": contract.get("aws_runtime"),
    "persistent_resources_created": contract.get("persistent_resources_created"),
    "errors": errors,
    "passed": not errors,
}
out = ROOT / "evidence" / "part-26" / "policy_validation.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
