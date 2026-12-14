from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "part-10"


def read(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8-sig")


def test_truth_preservation_glossary():
    text = read("BUSINESS_GLOSSARY.md")
    for state in ["MISSING", "ZERO", "UNKNOWN", "REDACTED", "ESTIMATED", "SYNTHETIC"]:
        assert state in text
    assert "Never convert to zero automatically" in text


def test_critical_data_ownership():
    text = read("CRITICAL_DATA_OWNERSHIP.md")
    for domain in ["Transactions", "Payments", "Settlements", "Accounts", "Customers", "Loans"]:
        assert domain in text


def test_lineage_and_provenance():
    text = read("LINEAGE_AND_PROVENANCE.md")
    assert "Source → Raw → Bronze → Silver → Gold/Mart → Evidence" in text
    assert "ESTIMATED" in text and "REDACTED" in text
    assert "Imputation is not performed" in text


def test_financial_governance_boundary():
    text = read("BANKING_GOVERNANCE_SIMULATION.md")
    assert "synthetic portfolio scenarios" in text
    assert "Missing monetary facts are not silently converted to zero" in text
    assert "does not" in text.lower() or "without claiming" in text.lower()


def test_s3_infrastructure_controls_declared():
    tf = (ROOT / "infra" / "terraform" / "modules" / "data_lake" / "main.tf").read_text(encoding="utf-8-sig")
    for token in ["aws_s3_bucket_public_access_block", 'sse_algorithm     = "aws:kms"', "kms_master_key_id = var.kms_key_arn", 'status = "Enabled"', "noncurrent_version_expiration"]:
        assert token in tf


def test_glue_role_is_service_scoped():
    tf = (ROOT / "infra" / "terraform" / "modules" / "glue_access" / "main.tf").read_text(encoding="utf-8-sig")
    assert 'identifiers = ["glue.amazonaws.com"]' in tf
    assert 'actions   = ["s3:ListBucket"]' in tf
    assert '"s3:GetObject", "s3:PutObject", "s3:DeleteObject"' in tf


def test_aws_control_posture_is_truthful():
    text = read("AWS_CONTROL_POSTURE.md")
    assert "AES256" in text
    assert "Glue lineage" in text
    assert "Secrets Manager" in text and "Reviewed only" in text
    assert "Lake Formation" in text and "Not enforced / not claimed" in text


def test_permission_test_evidence_has_positive_and_negative_paths():
    text = read("PERMISSION_TEST_RESULTS.md")
    assert "Positive path" in text
    assert "Negative path" in text
    assert "AccessDenied" in text
    assert "does not broaden" in text


def test_secrets_manager_not_overclaimed():
    text = read("PERMISSION_TEST_RESULTS.md")
    assert "was not created successfully" in text
    assert "No create/delete event is claimed" in text


def test_classification_and_state_separation():
    text = read("CLASSIFICATION_AND_TRANSFORMATION_RULES.md")
    assert "REDACTED" in text and "MISSING" in text and "UNKNOWN" in text
    assert "ESTIMATED" in text and "SYNTHETIC" in text
    assert "forbidden from repository evidence" in text


def test_retention_and_encryption_posture():
    text = read("RETENTION_ENCRYPTION_POSTURE.md")
    assert "AES256" in text
    assert "14 days" in text and "3 days" in text
    assert "not a claim" in text


def test_traceability_model():
    text = read("TRACEABILITY_MODEL.md")
    for token in ["run identifiers", "Glue Catalog", "data-quality outcomes", "reconciliation evidence", "recovery"]:
        assert token in text
