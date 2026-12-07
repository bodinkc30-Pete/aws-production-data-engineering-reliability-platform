from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "config" / "public_release_policy.json"

FORBIDDEN_PATH = re.compile(
    r"(?i)(^|/)(\.env($|\.)|id_rsa|[^/]*\.(pem|p12|pfx|key)$|credentials?|secrets?|passwords?)"
)
SECRET_PATTERNS = {
    "aws_access_key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY"),
    "github_token": re.compile(r"\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]+)\b"),
    "slack_token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]+\b"),
    "google_token": re.compile(r"\b(?:AIza[0-9A-Za-z_-]{30,}|ya29\.[0-9A-Za-z_-]+)\b"),
    "url_credentials": re.compile(r"https?://[^/\s@]+:[^/\s@]+@"),
    "aws_account_arn": re.compile(r"arn:aws:[^:\s]+:[^:\s]*:\d{12}:"),
}
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
THAI_PHONE_RE = re.compile(r"(?<!\d)(?:0[689]\d{8}|\+66[689]\d{8})(?!\d)")
CONTEXT_ID_RE = re.compile(
    r"(?i)(?:national[_ -]?id|tax[_ -]?id|card[_ -]?number|\bpan\b|bank[_ -]?account(?:[_ -]?number)?)"
    r"[^\n\r\d]{0,24}\d{9,19}"
)


def run(*args: str) -> str:
    return subprocess.check_output(args, cwd=ROOT, text=True, stderr=subprocess.DEVNULL)


def tracked_files() -> list[Path]:
    try:
        names = run("git", "ls-files").splitlines()
        return [ROOT / name for name in names]
    except Exception:
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def load_text(path: Path) -> str | None:
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in raw[:8192]:
        return None
    return raw.decode("utf-8-sig", errors="ignore")

def phone_scan_text(text: str, relative_path: str) -> str:
    # Only the phone heuristic ignores canonical uv artifact SHA-256 fields.
    # All credential, email and regulated-identifier rules still see raw text.
    if relative_path == "uv.lock":
        return re.sub(r'\bhash\s*=\s*"sha256:[0-9a-f]{64}"', 'hash = "<sha256>"', text)
    return text


def scan_tree(policy: dict) -> list[dict]:
    findings: list[dict] = []
    allowed_domains = set(policy.get("allowed_email_domains", []))
    for path in tracked_files():
        rel = path.relative_to(ROOT).as_posix()
        if FORBIDDEN_PATH.search(rel):
            findings.append({"rule": "forbidden_path", "file": rel})
            continue
        text = load_text(path)
        if text is None:
            continue
        for rule, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                findings.append({"rule": rule, "file": rel})
        for domain in EMAIL_RE.findall(text):
            if domain.lower() not in allowed_domains:
                findings.append({"rule": "personal_email", "file": rel})
                break
        if THAI_PHONE_RE.search(phone_scan_text(text, rel)):
            findings.append({"rule": "personal_phone", "file": rel})
        if CONTEXT_ID_RE.search(text):
            findings.append({"rule": "regulated_identifier", "file": rel})
    return findings


def scan_synthetic_seeds(policy: dict) -> list[dict]:
    findings: list[dict] = []
    for path in ROOT.glob(policy["synthetic_seed_glob"]):
        with path.open(encoding="utf-8-sig", newline="") as handle:
            header = next(csv.reader(handle), [])
        if "is_synthetic" not in header:
            findings.append({"rule": "missing_synthetic_marker", "file": path.relative_to(ROOT).as_posix()})
    return findings

def scan_history() -> list[dict]:
    findings: list[dict] = []
    commits = run("git", "rev-list", "--all").splitlines()
    if not commits:
        return findings
    history_patterns = {
        "history_aws_access_key": r"AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}",
        "history_private_key": r"BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY",
        "history_github_token": r"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]+",
        "history_aws_account_arn": r"arn:aws:[^:[:space:]]+:[^:[:space:]]*:[0-9]{12}:",
    }
    for rule, pattern in history_patterns.items():
        cmd = ["git", "grep", "-I", "-E", "-l", "--", pattern, *commits, "--"]
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        paths = sorted({line.split(":", 1)[1] for line in proc.stdout.splitlines() if ":" in line})
        findings.extend({"rule": rule, "file": path} for path in paths)
    return findings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree-only", action="store_true")
    parser.add_argument("--history", action="store_true")
    args = parser.parse_args()
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    findings = scan_tree(policy) + scan_synthetic_seeds(policy)
    if args.history and not args.tree_only:
        findings += scan_history()
    result = {
        "visibility_target": policy["visibility_target"],
        "company_names_allowed": policy["allow_company_names"],
        "nonpublic_company_data_allowed": policy["allow_nonpublic_company_data"],
        "finding_count": len(findings),
        "findings": findings,
        "passed": not findings,
    }
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
