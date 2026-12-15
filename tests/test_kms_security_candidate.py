"""Offline declarations only; no AWS key policy or runtime claim."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / "infra/terraform"


def test_both_bucket_modules_require_existing_kms_key():
    for module in ("data_lake", "backup_restore_dr"):
        path = ROOT / "modules" / module
        main = (path / "main.tf").read_text()
        variables = (path / "variables.tf").read_text()
        assert re.search(r'sse_algorithm\s*=\s*"aws:kms"', main)
        assert "kms_master_key_id = var.kms_key_arn" in main
        assert 'variable "kms_key_arn"' in variables
        assert 'resource "aws_kms_key"' not in main


def test_root_and_glue_use_same_key_and_scope():
    root = (ROOT / "main.tf").read_text()
    glue = (ROOT / "modules/glue_access/main.tf").read_text()
    assert root.count("= var.kms_key_arn") == 2
    assert 'actions   = ["kms:Decrypt", "kms:GenerateDataKey"]' in glue
    assert "resources = [var.kms_key_arn]" in glue
    assert "kms:ViaService" in glue
    assert "kms:EncryptionContext:aws:s3:arn" in glue
    assert 'values   = ["${var.bucket_arn}/*"]' in glue


def test_candidate_does_not_enable_bucket_key_context():
    for module in ("data_lake", "backup_restore_dr"):
        main = (ROOT / "modules" / module / "main.tf").read_text()
        assert "bucket_key_enabled = true" not in main
