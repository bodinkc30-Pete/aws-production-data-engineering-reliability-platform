from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "part-11"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def test_final_documentation_pack_present():
    required = [
        "FINAL_ARCHITECTURE.md", "FINAL_DQ_REPORT.md", "FINAL_RECONCILIATION_REPORT.md",
        "FINAL_INCIDENT_RCA_RECOVERY.md", "DEV_TEST_PROD_AND_CICD.md", "FINAL_RUNBOOK.md",
        "JD_TO_EVIDENCE_MAPPING.md", "INTERVIEW_TALKING_POINTS.md",
    ]
    assert all((DOC / name).exists() for name in required)


def test_readme_contains_silent_data_failure_case_study():
    text = read(ROOT / "README.md")
    assert "Truth Preservation / Silent Data Failure Case Study" in text
    for token in ["Baseline", "Injection", "DQ failure", "Containment", "Fix / backfill", "Reconciliation", "Regression / prevention"]:
        assert token in text


def test_github_actions_ci_cd_is_guarded():
    text = read(ROOT / ".github" / "workflows" / "ci.yml")
    assert "Full regression" in text
    assert "Production-style acceptance" in text
    assert "terraform-validate" in text
    assert "terraform-authenticated" in text
    assert "id-token: write" in text
    assert "environment:" in text
    assert "AWS_DEPLOY_ROLE_ARN" in text and "PROJECT_BUCKET_NAME" in text


def test_default_workflow_permission_is_read_only():
    text = read(ROOT / ".github" / "workflows" / "ci.yml")
    prefix = text.split("jobs:", 1)[0]
    assert "contents: read" in prefix
    assert "id-token: write" not in prefix


def test_jd_mapping_preserves_anchor_and_claim_boundary():
    text = read(DOC / "JD_TO_EVIDENCE_MAPPING.md")
    assert "SUN VENDING" in text
    assert "AWS Glue" in text and "Amazon Redshift" in text and "CI/CD" in text
    assert "does not replace the anchor JD" in text
    assert "must not be described as real enterprise production ownership" in text


def test_dev_test_prod_model_and_manual_apply_boundary():
    text = read(DOC / "DEV_TEST_PROD_AND_CICD.md")
    assert "DEV" in text and "TEST" in text and "PROD" in text
    assert "manual-only" in text
    assert "OIDC" in text
    assert "production" in text


def test_final_runbook_keeps_publication_gate():
    text = read(DOC / "FINAL_RUNBOOK.md")
    assert "publish only when technical status and data status both pass" in text
    assert "do not retry deterministic data defects" in text.lower()
    assert "reconciliation PASS" in text


def test_incident_recovery_keeps_missing_truth():
    text = read(DOC / "FINAL_INCIDENT_RCA_RECOVERY.md")
    assert "technical execution still reported `SUCCEEDED`" in text
    assert "publication was `BLOCKED`" in text
    assert "rather than converted to zero" in text
    assert "350.00" in text


def test_part11_acceptance_runner_has_core_gates():
    text = read(ROOT / "scripts" / "run_part11_acceptance.py")
    for token in ["golden_dataset_count_23", "negative_fixture_count_15", "silent_failure_detected", "performance_evidence_passed", "security_governance_passed", "full_regression_minimum_155_passed"]:
        assert token in text
