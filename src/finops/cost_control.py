from __future__ import annotations

from collections import defaultdict
from typing import Any


def validate_tags(tags: dict[str, str], policy: dict[str, Any]) -> dict[str, Any]:
    missing = sorted(tag for tag in policy["required_tags"] if not str(tags.get(tag, "")).strip())
    return {
        "passed": not missing,
        "missing_tags": missing,
        "reason": "TAGS_VALID" if not missing else "UNTAGGED_RESOURCE",
    }


def resolve_cost_owner(tags: dict[str, str], policy: dict[str, Any]) -> dict[str, str]:
    check = validate_tags(tags, policy)
    if not check["passed"]:
        raise ValueError("UNTAGGED_RESOURCE")
    return {"owner": tags["Owner"], "cost_center": tags["CostCenter"], "workload": tags["Workload"]}


def evaluate_budget(spend_usd: float, budget_usd: float, warning_percent: float, hard_percent: float) -> dict[str, Any]:
    if budget_usd <= 0:
        raise ValueError("budget_usd must be positive")
    percent = round((spend_usd / budget_usd) * 100, 2)
    if percent >= hard_percent:
        return {"status": "BLOCKED", "reason": "BUDGET_THRESHOLD_BREACH", "percent_used": percent, "threshold_breached": True}
    if percent >= warning_percent:
        return {"status": "WARNING", "reason": "BUDGET_WARNING", "percent_used": percent, "threshold_breached": False}
    return {"status": "OK", "reason": "WITHIN_BUDGET", "percent_used": percent, "threshold_breached": False}


def detect_cost_anomaly(baseline_usd: float, observed_usd: float, minimum_absolute_usd: float, minimum_percentage: float) -> dict[str, Any]:
    delta = round(observed_usd - baseline_usd, 2)
    percentage = 100.0 if baseline_usd <= 0 and observed_usd > 0 else (0.0 if baseline_usd <= 0 else round((delta / baseline_usd) * 100, 2))
    anomaly = delta >= minimum_absolute_usd and percentage >= minimum_percentage
    return {
        "anomaly": anomaly,
        "reason": "COST_ANOMALY_DETECTED" if anomaly else "NO_COST_ANOMALY",
        "delta_usd": delta,
        "percentage_change": percentage,
    }


def evaluate_runtime(resource_type: str, runtime_hours: float, expected_max_hours: float, always_on_allowed: bool) -> dict[str, Any]:
    unexpected = not always_on_allowed and runtime_hours > expected_max_hours
    return {
        "passed": not unexpected,
        "resource_type": resource_type,
        "runtime_hours": runtime_hours,
        "expected_max_hours": expected_max_hours,
        "reason": "UNEXPECTED_ALWAYS_ON_RESOURCE" if unexpected else "RUNTIME_WITHIN_LIMIT",
    }


def attribute_cost(records: list[dict[str, Any]], policy: dict[str, Any]) -> dict[str, Any]:
    totals: defaultdict[str, float] = defaultdict(float)
    for record in records:
        tag_check = validate_tags(record.get("tags", {}), policy)
        if not tag_check["passed"]:
            return {"passed": False, "reason": "UNTAGGED_RESOURCE", "resource_id": record.get("resource_id"), "missing_tags": tag_check["missing_tags"]}
        totals[record["tags"]["Workload"]] += float(record.get("estimated_cost_usd", 0.0))
    by_workload = {name: round(value, 2) for name, value in sorted(totals.items())}
    return {
        "passed": True,
        "reason": "COST_ATTRIBUTED",
        "by_workload": by_workload,
        "total_estimated_cost_usd": round(sum(by_workload.values()), 2),
    }


def evaluate_teardown(expected_resource_ids: list[str], remaining_resource_ids: list[str]) -> dict[str, Any]:
    remaining = sorted(set(remaining_resource_ids))
    return {
        "passed": not remaining,
        "reason": "TEARDOWN_VERIFIED" if not remaining else "TEARDOWN_FAILURE",
        "expected_resource_ids": sorted(set(expected_resource_ids)),
        "remaining_resource_ids": remaining,
    }