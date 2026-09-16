from __future__ import annotations

from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

MAX_PORTFOLIO_FILE_BYTES = 25 * 1024 * 1024

SENSITIVE_PATTERNS = {
    "aws_access_key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "aws_account_id": re.compile(r"(?i)(?:account(?:_id)?|accountid|owner)[^0-9\n]{0,12}\d{12}(?!\d)"),
    "iam_arn_with_account": re.compile(r"arn:aws(?:-[a-z]+)?:iam::\d{12}:[^\s\"'<>]+"),
    "vpc_id": re.compile(r"\bvpc-[0-9a-f]{8,17}\b"),
    "subnet_id": re.compile(r"\bsubnet-[0-9a-f]{8,17}\b"),
    "security_group_id": re.compile(r"\bsg-[0-9a-f]{8,17}\b"),
    "eni_id": re.compile(r"\beni-[0-9a-f]{8,17}\b"),
}

GENERATED_PATTERNS = (
    re.compile(r"(^|/)(?:\.terraform|__pycache__|\.pytest_cache)(/|$)"),
    re.compile(r"(^|/)(?:tmp|logs|\.cache)(/|$)"),
    re.compile(r"\.tfstate(?:\.|$)"),
    re.compile(r"(^|/)\.env(?:\.|$)"),
)

def git_files(root: Path) -> list[Path]:
    out = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=root, text=True, encoding="utf-8"
    )
    return [root / line for line in out.splitlines() if line.strip()]


def scan_sensitive_text(text: str) -> list[str]:
    return [name for name, pattern in SENSITIVE_PATTERNS.items() if pattern.search(text)]


def scan_sensitive_files(root: Path, files: list[Path]) -> list[dict]:
    findings = []
    for path in files:
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip"}:
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (UnicodeDecodeError, OSError):
            continue
        hits = scan_sensitive_text(text)
        if hits:
            findings.append({"path": str(path.relative_to(root)).replace("\\", "/"), "types": hits})
    return findings


def oversized_files(root: Path, files: list[Path], limit: int = MAX_PORTFOLIO_FILE_BYTES) -> list[dict]:
    return [
        {"path": str(p.relative_to(root)).replace("\\", "/"), "bytes": p.stat().st_size}
        for p in files if p.exists() and p.stat().st_size > limit
    ]

def generated_tracked_files(root: Path, files: list[Path]) -> list[str]:
    bad = []
    for path in files:
        rel = str(path.relative_to(root)).replace("\\", "/")
        if any(pattern.search(rel) for pattern in GENERATED_PATTERNS):
            bad.append(rel)
    return bad


def markdown_relative_links(markdown: str) -> list[str]:
    links = []
    for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", markdown):
        target = target.strip().split("#", 1)[0]
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        links.append(unquote(target))
    return links


def broken_readme_links(root: Path, readme: Path | None = None) -> list[str]:
    readme = readme or root / "README.md"
    if not readme.exists():
        return ["README.md"]
    text = readme.read_text(encoding="utf-8-sig")
    broken = []
    for target in markdown_relative_links(text):
        candidate = (readme.parent / target).resolve()
        try:
            candidate.relative_to(root.resolve())
        except ValueError:
            broken.append(target)
            continue
        if not candidate.exists():
            broken.append(target)
    return sorted(set(broken))


def run_hygiene(root: Path) -> dict:
    files = git_files(root)
    sensitive = scan_sensitive_files(root, files)
    oversized = oversized_files(root, files)
    generated = generated_tracked_files(root, files)
    broken = broken_readme_links(root)
    checks = {
        "sensitive_scan_passed": not sensitive,
        "oversized_artifact_check_passed": not oversized,
        "generated_file_check_passed": not generated,
        "readme_link_check_passed": not broken,
    }
    return {
        "files_scanned": len(files),
        "checks": checks,
        "sensitive_findings": sensitive,
        "oversized_files": oversized,
        "generated_tracked_files": generated,
        "broken_readme_links": broken,
        "passed": all(checks.values()),
    }
