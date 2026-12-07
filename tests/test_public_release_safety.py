import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_public_release_policy_exists_and_allows_company_names_only_as_context():
    policy_path = ROOT / "config" / "public_release_policy.json"
    assert policy_path.exists()
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    assert policy["visibility_target"] == "PUBLIC"
    assert policy["allow_company_names"] is True
    assert policy["allow_nonpublic_company_data"] is False
    assert policy["require_synthetic_or_sanitized_data"] is True


def test_public_release_validator_passes_current_tree():
    script = ROOT / "scripts" / "validate_public_release_safety.py"
    assert script.exists()
    result = subprocess.run(
        [sys.executable, str(script), "--tree-only"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_dbt_seed_business_data_is_explicitly_synthetic():
    seed_dir = ROOT / "analytics" / "dbt" / "p09_analytics" / "seeds"
    for csv_path in seed_dir.glob("*.csv"):
        header = csv_path.read_text(encoding="utf-8-sig").splitlines()[0].split(",")
        assert "is_synthetic" in header, csv_path.name

def test_public_policy_declares_sanitized_snapshot_provenance():
    policy = json.loads((ROOT / "config/public_release_policy.json").read_text(encoding="utf-8"))
    assert policy["history_mode"] == "SANITIZED_SNAPSHOT"
    assert policy["private_history_excluded"] is True
    assert policy["source_baseline_release"] == "v2.0.1"
    assert policy["source_baseline_commit"] == "653e230c5a80fff90232ad56b4e16ff393f95111"
    assert policy["source_baseline_ci_run"] == 35070068492

def test_lock_sha256_phone_false_positive_is_narrowly_excluded():
    from scripts.validate_public_release_safety import THAI_PHONE_RE, phone_scan_text

    synthetic_phone_pattern = "08" + "12345678"
    digest = "a" * 27 + synthetic_phone_pattern + "b" * 27
    lock_text = 'hash = "sha256:' + digest + '"'
    assert len(digest) == 64
    assert THAI_PHONE_RE.search(lock_text)
    assert not THAI_PHONE_RE.search(phone_scan_text(lock_text, "uv.lock"))
    assert THAI_PHONE_RE.search(phone_scan_text(lock_text, "other.txt"))
    assert THAI_PHONE_RE.search(phone_scan_text(lock_text + "\nphone = " + synthetic_phone_pattern, "uv.lock"))
    malformed = 'hash = "sha256:' + digest[:-1] + '"'
    assert THAI_PHONE_RE.search(phone_scan_text(malformed, "uv.lock"))
