"""Offline security contract for the recovery bucket; no AWS calls."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_recovery_bucket_explicitly_blocks_all_public_access():
    text = (ROOT / "infra/terraform/modules/backup_restore_dr/main.tf").read_text(
        encoding="utf-8"
    )
    match = re.search(
        r'resource "aws_s3_bucket_public_access_block" "recovery"\s*\{([^}]+)\}',
        text,
    )
    assert match, "Recovery bucket requires an explicit public-access block"
    body = match.group(1)
    assert re.search(r"bucket\s*=\s*aws_s3_bucket\.recovery\.id", body)
    for setting in (
        "block_public_acls",
        "block_public_policy",
        "ignore_public_acls",
        "restrict_public_buckets",
    ):
        assert re.search(rf"\b{setting}\s*=\s*true\b", body), setting
