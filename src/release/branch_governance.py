from __future__ import annotations

from pathlib import Path

REQUIRED_CHECKS = ("regression", "repository-hygiene", "terraform-validate")
RISK_CLASSES = ("LOW", "MEDIUM", "HIGH")


def merge_allowed(checks: dict[str, bool]) -> bool:
    return all(checks.get(name) is True for name in REQUIRED_CHECKS)


def required_files_present(root: Path) -> bool:
    return all((root / path).exists() for path in (
        ".github/CODEOWNERS",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/workflows/ci.yml",
    ))


def policy_structure(root: Path) -> dict:
    workflow = (root / ".github/workflows/ci.yml").read_text(encoding="utf-8-sig")
    pr = (root / ".github/PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8-sig")
    owners = (root / ".github/CODEOWNERS").read_text(encoding="utf-8-sig")
    checks = {
        "required_files": required_files_present(root),
        "required_ci_jobs": all(f"  {name}:" in workflow for name in REQUIRED_CHECKS),
        "risk_classification": all(name in pr for name in RISK_CLASSES),
        "codeowners": "@bodinkc30-Pete" in owners,
    }
    return {"checks": checks, "passed": all(checks.values())}
