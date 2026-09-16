from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = "Project 09 — AWS Production Data Engineering & Reliability Platform"
MASTER = ROOT / "PROJECT_09_AWS_PRODUCTION_DATA_ENGINEERING_RELIABILITY_PLATFORM_MASTER_HANDOFF_2026-09-11.md"
REQ = ROOT / "docs" / "part-00" / "PART_00_REQUIREMENTS_AND_ARCHITECTURE.md"
ADDENDUM = ROOT / "PROJECT_09_MISSING_DATA_INTEGRITY_TRUTH_PRESERVATION_ADDENDUM_2026-09-11.md"

required_files = [
    MASTER,
    ADDENDUM,
    ROOT / "README.md",
    REQ,
    ROOT / "docs" / "part-00" / "JD_RESPONSIBILITY_EVIDENCE_MATRIX.md",
    ROOT / "docs" / "part-00" / "ARCHITECTURE.md",
    ROOT / "docs" / "part-00" / "ACCEPTANCE_MATRIX.md",
    ROOT / "docs" / "part-00" / "SCREENSHOT_EVIDENCE_PLAN.md",
    ROOT / "docs" / "part-00" / "REPOSITORY_STRUCTURE.md",
    ROOT / "docs" / "part-00" / "COST_AWARENESS_PLAN.md",
    ROOT / "docs" / "part-00" / "PART_00_CLOSURE_REPORT.md",
    ROOT / "docs" / "images" / "01-architecture" / "project09-part0-architecture.svg",
    ROOT / "config" / "project.yaml",
]

required_headings = [
    "## Business problem",
    "## SUN VENDING anchor JD mapping",
    "## Banking JD expansion mapping",
    "## Responsibilities → Evidence matrix",
    "## Source inventory",
    "## P0 / P1 / P2 scope",
    "## Architecture",
    "## Security / privacy boundary",
    "## Testing strategy",
    "## Reliability strategy",
    "## Acceptance criteria",
    "## Screenshot / evidence plan",
    "## Repository / folder plan",
    "## Cost-awareness plan",
    "## Definition of Done",
]

checks: dict[str, bool] = {}
checks["required_files"] = all(p.exists() for p in required_files)
master_text = MASTER.read_text(encoding="utf-8")
req_text = REQ.read_text(encoding="utf-8")
readme_text = (ROOT / "README.md").read_text(encoding="utf-8")
addendum_text = ADDENDUM.read_text(encoding="utf-8") if ADDENDUM.exists() else ""
accept_text = (ROOT / "docs" / "part-00" / "ACCEPTANCE_MATRIX.md").read_text(encoding="utf-8")
shot_text = (ROOT / "docs" / "part-00" / "SCREENSHOT_EVIDENCE_PLAN.md").read_text(encoding="utf-8")
arch_text = (ROOT / "docs" / "part-00" / "ARCHITECTURE.md").read_text(encoding="utf-8")
checks["canonical_name_master"] = CANONICAL in master_text
checks["canonical_name_readme"] = CANONICAL in readme_text
checks["canonical_name_architecture"] = CANONICAL in arch_text
checks["part0_required_headings"] = all(h in req_text for h in required_headings)
checks["sun_vending_anchor_preserved"] = "SUN VENDING" in master_text and "Anchor JD" in master_text
checks["banking_is_expansion"] = "Domain Use Cases / JD Expansion" in master_text or "domain use cases / JD expansions" in master_text
checks["roadmap_12_parts"] = all(f"## Part {i} —" in master_text for i in range(12))
closure_terms = [
    "IMPLEMENTED", "RUN VERIFIED", "UNIT / COMPONENT TESTS PASSED",
    "INTEGRATION TESTS PASSED", "DATA QUALITY VERIFIED",
    "RECONCILIATION VERIFIED", "REGRESSION VERIFIED",
    "EVIDENCE CAPTURED", "README / DOCS UPDATED", "JD CAPABILITY MAPPED",
]
checks["closure_gate_preserved"] = all(term in master_text for term in closure_terms)
checks["drive_d_repo_expected"] = str(ROOT).upper().startswith("D:\\NEO-WORKSPACE\\01-ACTIVE-PROJECTS\\PROJECT-09-")
checks["addendum_present"] = ADDENDUM.exists()
checks["addendum_roadmap_preserved"] = "No new Part. Preserve Part 0–11." in addendum_text
checks["truth_preservation_canonical_rule"] = "Missingness must never be silently erased or converted into an apparent observed fact." in master_text
checks["truth_invariants"] = all(term in master_text for term in ["Missing ≠ Zero", "Observed ≠ Estimated", "Technical SUCCESS ≠ Data SUCCESS"])
checks["field_criticality"] = all(term in req_text for term in ["Critical Required", "Conditional Required", "Optional", "Derived", "Delayed", "Not Applicable"])
checks["dq_publication_gate"] = "block trusted/Gold publication" in req_text or "block trusted/Gold publication" in readme_text
checks["signature_evidence_plan"] = all(term in shot_text for term in ["01-normal-baseline.png", "04-dq-failure.png", "10-reconciliation-pass.png", "12-prevention-control.png"])
checks["acceptance_addendum_rows"] = all(term in accept_text for term in ["Missing Data Integrity NFR", "DQ publication gate", "Mandatory Addendum preserved"])

manifest_lines = []
for path in required_files:
    if path.exists() and path.is_file():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_lines.append(f"{digest}  {path.relative_to(ROOT).as_posix()}")

evidence_dir = ROOT / "evidence" / "part-00"
evidence_dir.mkdir(parents=True, exist_ok=True)
(evidence_dir / "file_manifest.sha256.txt").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
result = {
    "project": CANONICAL,
    "part": "Part 0 — Requirements, JD Mapping & Project Architecture",
    "checks": checks,
    "passed": all(checks.values()),
    "required_file_count": len(required_files),
    "manifest_file_count": len(manifest_lines),
}
(evidence_dir / "part0_validation.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
raise SystemExit(0 if result["passed"] else 1)
