from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.recovery.backup_restore_dr import load_policy, validate_policy

EVIDENCE = ROOT / "evidence" / "part-36"
POLICY = load_policy(ROOT / "config" / "backup_restore_dr.json")
errors = list(validate_policy(POLICY))

required_evidence = ["restore_drill.json", "failure_lab.json"]
for name in required_evidence:
    if not (EVIDENCE / name).exists():
        errors.append(f"evidence_missing:{name}")

restore = {}
failure = {}
if (EVIDENCE / "restore_drill.json").exists():
    restore = json.loads((EVIDENCE / "restore_drill.json").read_text(encoding="utf-8-sig"))
    if not restore.get("passed"):
        errors.append("restore_drill_failed")
if (EVIDENCE / "failure_lab.json").exists():
    failure = json.loads((EVIDENCE / "failure_lab.json").read_text(encoding="utf-8-sig"))
    if not failure.get("passed"):
        errors.append("failure_lab_failed")

ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
tf_path = ROOT / "infra" / "terraform" / "modules" / "backup_restore_dr" / "main.tf"
if "backup-restore-dr-policy:" not in ci:
    errors.append("ci_gate_missing")
if not tf_path.exists():
    errors.append("terraform_module_missing")
else:
    tf = tf_path.read_text(encoding="utf-8-sig")
    for token in (
        "aws_s3_bucket_versioning",
        "aws_backup_vault",
        "aws_backup_plan",
        "aws_backup_selection",
    ):
        if token not in tf:
            errors.append(f"terraform_token_missing:{token}")

result = {
    "part": 36,
    "policy_valid": not validate_policy(POLICY),
    "restore_drill_valid": bool(restore.get("passed")),
    "failure_lab_valid": bool(failure.get("passed")),
    "rpo_minutes": POLICY["objectives"]["rpo_minutes"],
    "rto_minutes": POLICY["objectives"]["rto_minutes"],
    "regional_strategy_valid": POLICY["regional_strategy"]["primary_region"] != POLICY["regional_strategy"]["recovery_region"],
    "ci_gate_present": "ci_gate_missing" not in errors,
    "authenticated_aws_runtime": POLICY.get("authenticated_aws_runtime"),
    "persistent_resources_created": POLICY.get("persistent_resources_created"),
    "incremental_aws_resource_cost": POLICY.get("incremental_aws_resource_cost"),
    "errors": errors,
    "passed": not errors,
}

EVIDENCE.mkdir(parents=True, exist_ok=True)
(EVIDENCE / "policy_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 1)
