from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.maintenance.health import (
    check_git_state,
    check_public_snapshot_contract,
    check_static_contract,
    summarize_health,
    validate_health_snapshot,
    write_health_snapshot,
)
from src.release.repo_hygiene import run_hygiene

CONFIG = ROOT / "config" / "project_finalization.json"
BASELINE = ROOT / "evidence" / "final" / "maintenance_baseline.json"
PUBLIC_POLICY = ROOT / "config" / "public_release_policy.json"


def run(command: list[str], *, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True)


def pytest_gate(paths: list[str]) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix="p09-health-") as tmp:
        report = Path(tmp) / "pytest.xml"
        cmd = [sys.executable, "-m", "pytest", *paths, "-q", f"--junitxml={report}"]
        result = run(cmd)
        counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
        if report.exists():
            root = ET.parse(report).getroot()
            suite = root if root.tag == "testsuite" else root.find("testsuite")
            if suite is not None:
                for key in counts:
                    counts[key] = int(suite.attrib.get(key, 0))
        return {
            **counts,
            "returncode": result.returncode,
            "passed": result.returncode == 0 and counts["failures"] == 0 and counts["errors"] == 0,
        }


def command_gate(command: list[str]) -> dict[str, object]:
    result = run(command)
    return {
        "returncode": result.returncode,
        "passed": result.returncode == 0,
        "stdout_tail": result.stdout.strip().splitlines()[-8:],
        "stderr_tail": result.stderr.strip().splitlines()[-8:],
    }


def remote_gate(ci_run: int) -> dict[str, object]:
    gh = shutil.which("gh")
    if not gh:
        return {"available": False, "passed": False, "reason": "GH_NOT_FOUND"}
    result = run([gh, "run", "view", str(ci_run), "--json", "status,conclusion,headSha,url"])
    if result.returncode != 0:
        return {
            "available": True,
            "passed": False,
            "reason": "GH_RUN_VIEW_FAILED",
            "stderr_tail": result.stderr.strip().splitlines()[-8:],
        }
    payload = json.loads(result.stdout)
    return {
        "available": True,
        **payload,
        "passed": payload.get("status") == "completed" and payload.get("conclusion") == "success",
    }


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Project 09 maintenance-only health check")
    parser.add_argument("--full", action="store_true", help="run Part 32 preparation, full regression, and hygiene")
    parser.add_argument("--remote", action="store_true", help="verify the immutable baseline GitHub Actions run")
    parser.add_argument("--ci", action="store_true", help="use CI-safe Git checks without local branch/upstream requirements")
    parser.add_argument("--output", type=Path, help="write the health result as machine-readable JSON")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    cfg = load_json(CONFIG)
    baseline = load_json(BASELINE)
    public_policy = load_json(PUBLIC_POLICY) if PUBLIC_POLICY.exists() else {}
    is_public_snapshot = public_policy.get("history_mode") == "SANITIZED_SNAPSHOT"

    gates: dict[str, dict[str, object]] = {}
    gates["static_contract"] = check_static_contract(cfg, baseline)
    if is_public_snapshot:
        gates["public_snapshot_contract"] = check_public_snapshot_contract(public_policy, baseline)
    gates["git_state"] = check_git_state(
        ROOT,
        baseline_release=str(baseline["release"]),
        baseline_commit=str(baseline["commit"]),
        expected_branch=None if args.ci else "main",
        expected_upstream=None if args.ci else ("origin/main" if is_public_snapshot else "p09proof/main"),
        require_baseline_tag=not is_public_snapshot,
    )
    gates["finalization"] = command_gate(
        [sys.executable, "scripts/validate_project09_finalization.py"]
    )
    gates["targeted_tests"] = pytest_gate([
        "tests/test_project09_finalization.py",
        "tests/test_project09_maintenance_health.py",
        "tests/test_project09_maintenance_artifact_contract.py",
    ])

    if args.full:
        gates["part32_prepare"] = command_gate(
            [sys.executable, "scripts/prepare_part32_dbt_artifacts.py"]
        )
        gates["full_regression"] = pytest_gate(["tests"])
        hygiene = run_hygiene(ROOT)
        gates["hygiene"] = {
            "files_scanned": hygiene["files_scanned"],
            "checks": hygiene["checks"],
            "passed": hygiene["passed"],
        }

    if args.remote:
        gates["baseline_remote_ci"] = remote_gate(int(baseline["ci_run"]))

    source_commit = run(["git", "rev-parse", "HEAD"]).stdout.strip()
    provenance = {
        "source_commit": source_commit,
        "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
        "workflow_sha": os.getenv("GITHUB_SHA") or source_commit,
        "workflow_ref": os.getenv("GITHUB_REF"),
        "workflow_event": os.getenv("GITHUB_EVENT_NAME"),
    }
    summary = summarize_health(gates)
    result = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "project": "P09",
        "mode": "MAINTENANCE_ONLY",
        "baseline": f"{baseline['release']}@{str(baseline['commit'])[:7]}",
        "provenance": provenance,
        "gates": gates,
        **summary,
    }
    gates["snapshot_contract"] = validate_health_snapshot(
        result, require_ci_provenance=args.ci
    )
    summary = summarize_health(gates)
    result.update({"gates": gates, **summary})
    if args.output is not None:
        output_path = args.output if args.output.is_absolute() else ROOT / args.output
        write_health_snapshot(output_path, result)
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
