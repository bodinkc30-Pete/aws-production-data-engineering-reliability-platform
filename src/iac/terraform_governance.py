from __future__ import annotations

from collections.abc import Mapping


PLAN_EXIT_STATUS = {
    0: "no_drift",
    1: "plan_error",
    2: "drift_or_change_detected",
}


def classify_plan_exit_code(code: int) -> str:
    """Translate Terraform detailed-exitcode into a stable governance state."""
    return PLAN_EXIT_STATUS.get(code, "unknown_exit_code")


def validate_state_target(
    contract: Mapping[str, object], environment: str, state_key: str
) -> list[str]:
    """Reject state paths that do not match the requested environment."""
    errors: list[str] = []
    allowed = contract.get("allowed_environments", [])
    if environment not in allowed:
        errors.append("environment_not_allowed")

    pattern = str(contract.get("state_key_pattern", ""))
    expected = pattern.replace("{environment}", environment)
    if state_key != expected:
        errors.append("state_key_environment_mismatch")
    return errors


def review_plan(plan: Mapping[str, object]) -> dict[str, object]:
    """Summarize Terraform plan JSON and block destructive actions."""
    counts = {"create": 0, "update": 0, "delete": 0, "replace": 0}
    destructive: list[str] = []

    for change in plan.get("resource_changes", []):
        address = str(change.get("address", "unknown"))
        actions = list(change.get("change", {}).get("actions", []))
        if actions == ["create"]:
            counts["create"] += 1
        elif actions == ["update"]:
            counts["update"] += 1
        elif actions == ["delete"]:
            counts["delete"] += 1
            destructive.append(address)
        elif "delete" in actions and "create" in actions:
            counts["replace"] += 1
            destructive.append(address)

    return {
        "counts": counts,
        "destructive_resources": destructive,
        "destructive_change_detected": bool(destructive),
        "approved_for_automatic_apply": False,
    }


def recovery_action(plan_exit_code: int, review: Mapping[str, object] | None = None) -> str:
    status = classify_plan_exit_code(plan_exit_code)
    if status == "no_drift":
        return "NO_ACTION"
    if status == "plan_error":
        return "FIX_PLAN_ERROR"
    if status == "drift_or_change_detected":
        if review and review.get("destructive_change_detected"):
            return "BLOCK_AND_REVIEW"
        return "REVIEW_AND_RECONCILE"
    return "ESCALATE_UNKNOWN_EXIT_CODE"
