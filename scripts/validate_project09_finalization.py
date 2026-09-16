from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "PROJECT_09_AWS_PRODUCTION_DATA_ENGINEERING_RELIABILITY_PLATFORM_FINAL_HANDOFF_2026-09-16.md"
README = ROOT / "README.md"
CONFIG = ROOT / "config" / "project_finalization.json"
MANIFEST = ROOT / "evidence" / "final" / "release_manifest.json"
BASELINE = ROOT / "evidence" / "final" / "maintenance_baseline.json"
RUNBOOK = ROOT / "docs" / "maintenance" / "MAINTENANCE_RUNBOOK.md"

errors = []

for path in [FINAL, README, CONFIG, MANIFEST, BASELINE, RUNBOOK]:
    if not path.exists():
        errors.append(f"MISSING:{path.name}")

if not errors:
    final_text = FINAL.read_text(encoding="utf-8-sig")
    readme_text = README.read_text(encoding="utf-8-sig")
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8-sig"))

    if "Project status:** COMPLETE" not in final_text:
        errors.append("FINAL_HANDOFF_STATUS")
    if "Do not restart Part 0" not in final_text or "do not invent Part 39" not in final_text:
        errors.append("FINAL_HANDOFF_SCOPE_BOUNDARY")
    if FINAL.name not in readme_text or "Phase 2 is CLOSED" not in readme_text:
        errors.append("README_SOURCE_OF_TRUTH")
    if cfg.get("project_status") != "COMPLETE" or cfg.get("phase2_status") != "CLOSED":
        errors.append("FINALIZATION_STATUS")
    if cfg.get("part39_exists") is not False or cfg.get("next_mode") != "MAINTENANCE_ONLY":
        errors.append("MAINTENANCE_MODE")
    if not cfg.get("canonical_name", "").isascii():
        errors.append("CANONICAL_NAME_NOT_ASCII_SAFE")
    if cfg.get("canonical_release_commit") != manifest.get("release_commit"):
        errors.append("RELEASE_COMMIT_MISMATCH")

    if cfg.get("maintenance_baseline_release") != baseline.get("release"):
        errors.append("MAINTENANCE_RELEASE_MISMATCH")
    if cfg.get("maintenance_baseline_commit") != baseline.get("commit"):
        errors.append("MAINTENANCE_COMMIT_MISMATCH")
    if cfg.get("maintenance_ci_run") != baseline.get("ci_run"):
        errors.append("MAINTENANCE_CI_MISMATCH")
    if baseline.get("release") != "v2.0.1":
        errors.append("MAINTENANCE_BASELINE_CHANGED")
    if baseline.get("commit") != "653e230c5a80fff90232ad56b4e16ff393f95111":
        errors.append("MAINTENANCE_BASELINE_CHANGED")
    if baseline.get("ci_run") != 35070068492:
        errors.append("MAINTENANCE_BASELINE_CHANGED")
    if baseline.get("part39_defined") is not False or baseline.get("mode") != "MAINTENANCE_ONLY":
        errors.append("MAINTENANCE_SCOPE_CHANGED")

    reg = manifest.get("cross_wave_regression", {})
    if reg.get("tests") != 607 or reg.get("failures") != 0 or reg.get("errors") != 0:
        errors.append("REGRESSION_MANIFEST")

result = {
    "project": "P09",
    "status": "COMPLETE" if not errors else "BLOCKED",
    "parts_closed": "0-38",
    "phase2": "CLOSED" if not errors else "BLOCKED",
    "next_mode": "MAINTENANCE_ONLY",
    "part39_defined": False,
    "maintenance_baseline": "v2.0.1@653e230",
    "errors": errors,
    "passed": not errors,
}
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 1)
