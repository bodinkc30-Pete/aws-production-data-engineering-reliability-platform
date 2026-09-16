from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.iac.terraform_governance import recovery_action, review_plan, validate_state_target

contract = json.loads((ROOT / "config" / "terraform_state.json").read_text(encoding="utf-8"))
delete_plan = {"resource_changes": [{"address": "aws_s3_bucket.demo", "change": {"actions": ["delete"]}}]}
update_plan = {"resource_changes": [{"address": "aws_s3_object.demo", "change": {"actions": ["update"]}}]}
delete_review = review_plan(delete_plan)
update_review = review_plan(update_plan)

report = {
    "part": 15,
    "runtime": "deterministic_simulation",
    "state_mismatch_detected": bool(validate_state_target(contract, "prod", "project-09/dev/terraform.tfstate")),
    "drift_exit_2_action": recovery_action(2, update_review),
    "destructive_change_detected": delete_review["destructive_change_detected"],
    "destructive_change_action": recovery_action(2, delete_review),
    "automatic_apply_allowed": delete_review["approved_for_automatic_apply"],
}
report["passed"] = all([report["state_mismatch_detected"], report["drift_exit_2_action"] == "REVIEW_AND_RECONCILE", report["destructive_change_detected"], report["destructive_change_action"] == "BLOCK_AND_REVIEW", not report["automatic_apply_allowed"]])
out = ROOT / "evidence" / "part-15" / "failure_lab.json"
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
