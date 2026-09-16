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
