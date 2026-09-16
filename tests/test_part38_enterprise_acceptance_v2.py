import json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "config" / "enterprise_acceptance_v2.json"
CI = ROOT / ".github" / "workflows" / "ci.yml"
DOC = ROOT / "docs" / "part-38"


def engine():
    try:
        from src.release import enterprise_acceptance_v2
    except ImportError as exc:
        pytest.fail(f"Part 38 acceptance engine missing: {exc}")
    return enterprise_acceptance_v2


def load_policy():
    assert POLICY.exists(), "Part 38 acceptance policy is missing"
    return json.loads(POLICY.read_text(encoding="utf-8-sig"))


def test_phase2_moves_to_part38():
    text = (ROOT / "config" / "phase2.yaml").read_text(encoding="utf-8-sig")
    assert "current_extended_part: 38" in text
    assert 'current_extended_status: "IN_PROGRESS"' in text or 'current_extended_status: "CLOSED"' in text


def test_policy_covers_all_extended_waves():
    p = load_policy()
    assert p["part"] == 38
    assert p["required_closed_parts"] == list(range(12, 38))
    assert p["minimum_full_regression_tests"] >= 581
    assert set(p["waves"]) == {
        "platform_foundation", "ingestion_cdc", "lakehouse_analytics",
        "warehouse_reconciliation", "orchestration_observability",
        "security_resilience_finops",
    }

@pytest.mark.parametrize("record", [
    {"status": "CLOSED", "overall_passed": True},
    {"overall": "PASS"},
    {"all_rounds_passed": True},
])
def test_closure_record_passed_supports_historical_shapes(record):
    assert engine().closure_record_passed(record) is True


def test_closure_record_rejects_incomplete_record():
    assert engine().closure_record_passed({"status": "IN_PROGRESS"}) is False


def test_actual_part12_to_37_closures_are_complete():
    result = engine().validate_phase2_closures(ROOT, range(12, 38))
    assert result["passed"] is True
    assert result["closed_count"] == 26
    assert result["missing_or_failed_parts"] == []


def test_actual_failure_labs_part17_to_37_are_complete():
    result = engine().validate_failure_evidence(ROOT, range(17, 38))
    assert result["passed"] is True
    assert result["verified_count"] == 21


def test_failure_lab_record_passes_only_when_expected_failures_detected():
    good = {"passed": True, "failure_cases": {"x": {"detected": True}}}
    bad = {"passed": True, "failure_cases": {"x": {"detected": False}}}
    assert engine().failure_lab_record_passed(good) is True
    assert engine().failure_lab_record_passed(bad) is False


def test_claim_record_rejects_unsupported_bill_claim():
    record = {"billing_data_verified": False, "exact_bill_claimed": True, "credits_verified": False, "credit_balance_claimed": False}
    result = engine().validate_claim_record(record)
    assert result["passed"] is False
    assert "UNSUPPORTED_BILLING_CLAIM" in result["violations"]


def test_claim_record_rejects_unsupported_credit_claim():
    record = {"billing_data_verified": False, "exact_bill_claimed": False, "credits_verified": False, "credit_balance_claimed": True}
    result = engine().validate_claim_record(record)
    assert result["passed"] is False
    assert "UNSUPPORTED_CREDIT_CLAIM" in result["violations"]


def test_claim_record_allows_explicit_non_claims():
    record = {"billing_data_verified": False, "exact_bill_claimed": False, "credits_verified": False, "credit_balance_claimed": False}
    assert engine().validate_claim_record(record)["passed"] is True


def test_release_inputs_pass_when_every_gate_passes():
    result = engine().evaluate_release_inputs(True, True, True, True, True)
    assert result == {"status": "ACCEPTED", "reason": "ENTERPRISE_ACCEPTANCE_PASSED", "passed": True}

@pytest.mark.parametrize("args,reason", [
    ((False, True, True, True, True), "PART_CLOSURE_INCOMPLETE"),
    ((True, False, True, True, True), "FAILURE_EVIDENCE_MISSING"),
    ((True, True, False, True, True), "CROSS_WAVE_REGRESSION_FAILED"),
    ((True, True, True, False, True), "PORTFOLIO_PACKAGE_INCOMPLETE"),
    ((True, True, True, True, False), "CLAIM_BOUNDARY_VIOLATION"),
])
def test_release_inputs_block_signature_failures(args, reason):
    result = engine().evaluate_release_inputs(*args)
    assert result["status"] == "BLOCKED"
    assert result["reason"] == reason
    assert result["passed"] is False


def test_required_part38_scripts_exist():
    for name in ["run_part38_enterprise_acceptance.py", "run_part38_failure_lab.py", "validate_part38_release.py"]:
        assert (ROOT / "scripts" / name).exists()


def test_required_portfolio_docs_exist():
    for name in [
        "FINAL_ENTERPRISE_ACCEPTANCE_V2.md", "PORTFOLIO_EVIDENCE_INDEX_V2.md",
        "JD_TO_EVIDENCE_MAPPING_V2.md", "INTERVIEW_TALKING_POINTS_V2.md",
        "PORTFOLIO_VISUAL_PACKAGE.md",
    ]:
        assert (DOC / name).exists()
    assert (ROOT / "RELEASE_NOTES_PHASE2_v2.0.0.md").exists()


def test_visual_package_uses_real_repo_images_and_truth_boundary():
    text = (DOC / "PORTFOLIO_VISUAL_PACKAGE.md").read_text(encoding="utf-8-sig")
    assert text.count("docs/images/") >= 6
    assert "Synthetic" in text
    assert "Authenticated AWS" in text
    assert "does not mean every Phase 2 component ran on authenticated AWS" in text


def test_jd_mapping_preserves_anchor_and_no_production_overclaim():
    text = (DOC / "JD_TO_EVIDENCE_MAPPING_V2.md").read_text(encoding="utf-8-sig")
    assert "SUN VENDING" in text
    for token in ["AWS", "ETL", "CI/CD", "data quality", "orchestration", "security", "FinOps"]:
        assert token.lower() in text.lower()
    assert "does not claim enterprise production ownership" in text


def test_readme_covers_extended_parts_through_38():
    text = (ROOT / "README.md").read_text(encoding="utf-8-sig")
    for p in [15, 17, 19, 23, 25, 29, 32, 35, 36, 37, 38]:
        assert f"Part {p}" in text
    assert "Enterprise Acceptance v2" in text


def test_ci_contains_enterprise_acceptance_v2_gate():
    text = CI.read_text(encoding="utf-8-sig")
    assert "enterprise-acceptance-v2" in text
    assert "test_part38_enterprise_acceptance_v2.py" in text
    assert "run_part38_failure_lab.py" in text
    assert "run_part38_enterprise_acceptance.py" in text
    assert "validate_part38_release.py" in text


def test_acceptance_policy_preserves_truth_boundaries():
    p = load_policy()
    truth = p["truth_boundary"]
    assert truth["real_enterprise_production_claim"] is False
    assert truth["all_phase2_authenticated_aws_runtime_claim"] is False
    assert truth["exact_aws_bill_claim"] is False
    assert truth["credit_balance_claim"] is False
    assert truth["part38_persistent_resources_created"] is False
    assert truth["part38_incremental_aws_resource_cost"] == 0


def test_part38_ci_prepares_part32_lineage_artifacts_before_cross_wave_regression():
    text = CI.read_text(encoding="utf-8-sig")
    block = text.split("  enterprise-acceptance-v2:", 1)[1].split("  oidc-policy:", 1)[0]
    assert "requirements/part32-openlineage.txt" in block
    assert "prepare_part32_dbt_artifacts.py" in block
    assert block.index("prepare_part32_dbt_artifacts.py") < block.index("Run Part 38 cross-wave regression")
