from pathlib import Path
import json
import pytest

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "config" / "finops_cost_control.json"
TF_MAIN = ROOT / "infra" / "terraform" / "modules" / "finops_cost_control" / "main.tf"
CI_PATH = ROOT / ".github" / "workflows" / "ci.yml"


def engine():
    try:
        from src.finops import cost_control
    except ImportError as exc:
        pytest.fail(f"Part 37 engine missing: {exc}")
    return cost_control


def policy():
    assert POLICY_PATH.exists(), "Part 37 policy is missing"
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))


def good_tags(workload="ingestion"):
    return {
        "Project": "p09",
        "Environment": "dev",
        "Owner": "data-platform",
        "CostCenter": "portfolio",
        "Workload": workload,
        "ManagedBy": "terraform",
        "TTL": "ephemeral",
    }


def test_phase2_has_reached_part37_or_later():
    text = (ROOT / "config" / "phase2.yaml").read_text(encoding="utf-8-sig")
    line = next(x for x in text.splitlines() if x.startswith("current_extended_part:"))
    assert int(line.split(":", 1)[1].strip()) >= 37
    assert 'current_extended_status: "IN_PROGRESS"' in text or 'current_extended_status: "CLOSED"' in text


def test_policy_structure_and_truth_boundary():
    p = policy()
    assert p["part"] == 37
    assert p["required_tags"] == ["Project", "Environment", "Owner", "CostCenter", "Workload", "ManagedBy", "TTL"]
    assert p["truth_boundary"]["billing_data_verified"] is False
    assert p["truth_boundary"]["authenticated_aws_runtime"] is False
    assert p["truth_boundary"]["persistent_resources_created"] is False
    assert p["truth_boundary"]["incremental_aws_resource_cost"] == 0


def test_valid_tags_pass():
    result = engine().validate_tags(good_tags(), policy())
    assert result == {"passed": True, "missing_tags": [], "reason": "TAGS_VALID"}


def test_untagged_resource_is_blocked():
    tags = good_tags(); tags.pop("CostCenter")
    result = engine().validate_tags(tags, policy())
    assert result["passed"] is False
    assert result["reason"] == "UNTAGGED_RESOURCE"
    assert result["missing_tags"] == ["CostCenter"]


def test_cost_owner_is_resolved_from_tags():
    owner = engine().resolve_cost_owner(good_tags(), policy())
    assert owner == {"owner": "data-platform", "cost_center": "portfolio", "workload": "ingestion"}


def test_budget_below_warning_is_ok():
    result = engine().evaluate_budget(7.0, 10.0, 80, 100)
    assert result["status"] == "OK"
    assert result["threshold_breached"] is False


def test_budget_warning_threshold():
    result = engine().evaluate_budget(8.0, 10.0, 80, 100)
    assert result["status"] == "WARNING"


def test_budget_hard_threshold_breach():
    result = engine().evaluate_budget(10.01, 10.0, 80, 100)
    assert result["status"] == "BLOCKED"
    assert result["reason"] == "BUDGET_THRESHOLD_BREACH"


def test_anomaly_detects_absolute_and_percentage_jump():
    result = engine().detect_cost_anomaly(2.0, 4.0, minimum_absolute_usd=1.0, minimum_percentage=50)
    assert result["anomaly"] is True
    assert result["reason"] == "COST_ANOMALY_DETECTED"


def test_small_change_is_not_anomaly():
    result = engine().detect_cost_anomaly(2.0, 2.4, minimum_absolute_usd=1.0, minimum_percentage=50)
    assert result["anomaly"] is False


def test_unexpected_always_on_resource_is_blocked():
    result = engine().evaluate_runtime("redshift-serverless", runtime_hours=25, expected_max_hours=4, always_on_allowed=False)
    assert result["passed"] is False
    assert result["reason"] == "UNEXPECTED_ALWAYS_ON_RESOURCE"


def test_expected_runtime_passes():
    result = engine().evaluate_runtime("glue-job", runtime_hours=1.5, expected_max_hours=4, always_on_allowed=False)
    assert result["passed"] is True


def test_cost_attribution_groups_by_workload():
    records = [
        {"resource_id": "r1", "estimated_cost_usd": 1.25, "tags": good_tags("ingestion")},
        {"resource_id": "r2", "estimated_cost_usd": 2.75, "tags": good_tags("warehouse")},
        {"resource_id": "r3", "estimated_cost_usd": 0.75, "tags": good_tags("ingestion")},
    ]
    result = engine().attribute_cost(records, policy())
    assert result["passed"] is True
    assert result["by_workload"] == {"ingestion": 2.0, "warehouse": 2.75}
    assert result["total_estimated_cost_usd"] == 4.75


def test_cost_attribution_rejects_untagged_input():
    bad = good_tags(); bad.pop("Owner")
    result = engine().attribute_cost([{"resource_id": "r1", "estimated_cost_usd": 1.0, "tags": bad}], policy())
    assert result["passed"] is False
    assert result["reason"] == "UNTAGGED_RESOURCE"


def test_teardown_complete_passes():
    result = engine().evaluate_teardown(["r1", "r2"], remaining_resource_ids=[])
    assert result["passed"] is True
    assert result["reason"] == "TEARDOWN_VERIFIED"


def test_teardown_failure_blocks():
    result = engine().evaluate_teardown(["r1", "r2"], remaining_resource_ids=["r2"])
    assert result["passed"] is False
    assert result["reason"] == "TEARDOWN_FAILURE"
    assert result["remaining_resource_ids"] == ["r2"]


def test_per_workload_notes_are_complete():
    p = policy()
    notes = p["per_workload_cost_notes"]
    for name in ["ingestion", "streaming", "lakehouse", "warehouse", "orchestration", "observability"]:
        assert name in notes
        assert notes[name]["cost_drivers"]
        assert notes[name]["controls"]


def test_usage_limits_are_declared():
    p = policy()
    assert p["usage_limits"]["athena_scan_gb_per_query"] > 0
    assert p["usage_limits"]["redshift_serverless_max_runtime_hours"] > 0
    assert p["usage_limits"]["ephemeral_resource_ttl_hours"] > 0


def test_required_scripts_exist():
    for name in ["run_part37_cost_control_proof.py", "run_part37_failure_lab.py", "validate_part37_finops.py"]:
        assert (ROOT / "scripts" / name).exists()


def test_terraform_contains_finops_controls():
    assert TF_MAIN.exists()
    text = TF_MAIN.read_text(encoding="utf-8")
    for token in ["aws_budgets_budget", "aws_ce_anomaly_monitor", "aws_ce_anomaly_subscription"]:
        assert token in text


def test_ci_contains_part37_gate():
    text = CI_PATH.read_text(encoding="utf-8")
    assert "finops-cost-control-policy" in text
    assert "test_part37_finops.py" in text
    assert "run_part37_failure_lab.py" in text
    assert "validate_part37_finops.py" in text

def test_budget_exact_hard_threshold_breach():
    result = engine().evaluate_budget(10.0, 10.0, 80, 100)
    assert result["status"] == "BLOCKED"
    assert result["reason"] == "BUDGET_THRESHOLD_BREACH"


def test_new_cost_from_zero_baseline_is_anomaly_when_absolute_threshold_met():
    result = engine().detect_cost_anomaly(0.0, 1.5, minimum_absolute_usd=1.0, minimum_percentage=50)
    assert result["anomaly"] is True
    assert result["reason"] == "COST_ANOMALY_DETECTED"