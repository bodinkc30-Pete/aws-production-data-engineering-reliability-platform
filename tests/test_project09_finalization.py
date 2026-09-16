from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "PROJECT_09_AWS_PRODUCTION_DATA_ENGINEERING_RELIABILITY_PLATFORM_FINAL_HANDOFF_2026-09-16.md"
README = ROOT / "README.md"
CONFIG = ROOT / "config" / "project_finalization.json"
MANIFEST = ROOT / "evidence" / "final" / "release_manifest.json"


def test_final_handoff_is_active_source_of_truth():
    assert FINAL.exists()
    text = FINAL.read_text(encoding="utf-8-sig")
    assert "Project status:** COMPLETE" in text
    assert "Part 0-38 CLOSED" in text
    assert "MAINTENANCE ONLY" in text
    assert "Do not restart Part 0" in text
    assert "do not invent Part 39" in text


def test_readme_points_to_final_handoff():
    text = README.read_text(encoding="utf-8-sig")
    assert FINAL.name in text
    assert "Phase 2 is CLOSED" in text


def test_machine_readable_finalization_is_consistent():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    assert cfg["project_status"] == "COMPLETE"
    assert cfg["parts_closed"] == "0-38"
    assert cfg["phase2_status"] == "CLOSED"
    assert cfg["part39_exists"] is False
    assert cfg["canonical_release_commit"] == manifest["release_commit"]
    assert manifest["cross_wave_regression"]["tests"] == 607
    assert manifest["cross_wave_regression"]["failures"] == 0


def test_no_automatic_part39_scope_is_declared():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    assert cfg["next_mode"] == "MAINTENANCE_ONLY"
    assert cfg["part39_exists"] is False

def test_ci_preserves_project_finalization_gate():
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    assert "project-finalization:" in text
    block = text.split("  project-finalization:", 1)[1]
    assert "tests/test_project09_finalization.py" in block
    assert "scripts/validate_project09_finalization.py" in block


def test_maintenance_baseline_is_ascii_safe_and_immutable():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    baseline = json.loads((ROOT / "evidence" / "final" / "maintenance_baseline.json").read_text(encoding="utf-8-sig"))
    runbook = ROOT / "docs" / "maintenance" / "MAINTENANCE_RUNBOOK.md"
    assert cfg["canonical_name"].isascii()
    assert cfg["maintenance_baseline_release"] == "v2.0.1"
    assert cfg["maintenance_baseline_commit"] == "653e230c5a80fff90232ad56b4e16ff393f95111"
    assert cfg["maintenance_ci_run"] == 35070068492
    assert baseline["release"] == cfg["maintenance_baseline_release"]
    assert baseline["commit"] == cfg["maintenance_baseline_commit"]
    assert baseline["ci_run"] == cfg["maintenance_ci_run"]
    assert baseline["part39_defined"] is False
    assert runbook.exists()
