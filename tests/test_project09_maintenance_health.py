from pathlib import Path
import json
import subprocess

import pytest

from src.maintenance.health import (
    check_git_state,
    check_public_snapshot_contract,
    check_static_contract,
    summarize_health,
)


def git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=cwd, text=True, capture_output=True, check=True
    )
    return result.stdout.strip()


def make_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Maintenance Test")
    (repo / "README.md").write_text("baseline\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-m", "baseline")
    commit = git(repo, "rev-parse", "HEAD")
    git(repo, "tag", "v2.0.1")
    return repo, commit


def test_static_contract_accepts_frozen_maintenance_baseline(tmp_path: Path):
    repo, commit = make_repo(tmp_path)
    cfg = {
        "project_status": "COMPLETE",
        "parts_closed": "0-38",
        "phase2_status": "CLOSED",
        "next_mode": "MAINTENANCE_ONLY",
        "part39_exists": False,
        "maintenance_baseline_release": "v2.0.1",
        "maintenance_baseline_commit": commit,
        "maintenance_ci_run": 35070068492,
    }
    baseline = {
        "release": "v2.0.1",
        "commit": commit,
        "ci_run": 35070068492,
        "ci_conclusion": "success",
    }
    result = check_static_contract(cfg, baseline)
    assert result["passed"] is True
    assert result["errors"] == []


def test_static_contract_blocks_scope_drift():
    cfg = {
        "project_status": "COMPLETE", "parts_closed": "0-38",
        "phase2_status": "CLOSED", "next_mode": "MAINTENANCE_ONLY",
        "part39_exists": True, "maintenance_baseline_release": "v2.0.1",
        "maintenance_baseline_commit": "abc", "maintenance_ci_run": 1,
    }
    baseline = {"release": "v2.0.1", "commit": "abc", "ci_run": 1, "ci_conclusion": "success"}
    result = check_static_contract(cfg, baseline)
    assert result["passed"] is False
    assert "PART39_SCOPE_DRIFT" in result["errors"]


def test_git_state_verifies_tag_target_and_clean_tree(tmp_path: Path):
    repo, commit = make_repo(tmp_path)
    state = check_git_state(repo, baseline_release="v2.0.1", baseline_commit=commit)
    assert state["tag_matches_baseline"] is True
    assert state["worktree_clean"] is True
    assert state["passed"] is True


def test_git_state_blocks_dirty_tree(tmp_path: Path):
    repo, commit = make_repo(tmp_path)
    (repo / "dirty.txt").write_text("dirty\n", encoding="utf-8")
    state = check_git_state(repo, baseline_release="v2.0.1", baseline_commit=commit)
    assert state["worktree_clean"] is False
    assert "WORKTREE_DIRTY" in state["errors"]


def test_summary_requires_every_required_gate():
    summary = summarize_health({
        "static_contract": {"passed": True},
        "git_state": {"passed": True},
        "finalization": {"passed": True},
        "tests": {"passed": True},
        "hygiene": {"passed": True},
    })
    assert summary["status"] == "HEALTHY"
    assert summary["passed"] is True

    blocked = summarize_health({
        "static_contract": {"passed": True},
        "git_state": {"passed": False},
        "finalization": {"passed": True},
    })
    assert blocked["status"] == "BLOCKED"
    assert blocked["passed"] is False


def test_one_command_health_script_and_runbook_are_documented():
    root = Path(__file__).resolve().parents[1]
    script = root / "scripts" / "run_project09_maintenance_health.py"
    runbook = root / "docs" / "maintenance" / "MAINTENANCE_RUNBOOK.md"
    assert script.exists()
    text = runbook.read_text(encoding="utf-8-sig")
    assert "python scripts/run_project09_maintenance_health.py" in text
    assert "python scripts/run_project09_maintenance_health.py --full" in text


def test_git_state_can_require_main_and_expected_upstream(tmp_path: Path):
    repo, commit = make_repo(tmp_path)
    git(repo, "branch", "-M", "main")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True, text=True)
    git(repo, "remote", "add", "p09proof", str(remote))
    git(repo, "push", "-u", "p09proof", "main")
    state = check_git_state(
        repo,
        baseline_release="v2.0.1",
        baseline_commit=commit,
        expected_branch="main",
        expected_upstream="p09proof/main",
    )
    assert state["branch"] == "main"
    assert state["upstream"] == "p09proof/main"
    assert state["passed"] is True


def test_health_snapshot_writer_creates_json(tmp_path: Path):
    from src.maintenance.health import write_health_snapshot

    target = tmp_path / "health.json"
    payload = {"project": "P09", "status": "HEALTHY", "passed": True}
    write_health_snapshot(target, payload)
    assert json.loads(target.read_text(encoding="utf-8")) == payload


def test_ci_has_maintenance_health_job_and_artifact():
    root = Path(__file__).resolve().parents[1]
    text = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    assert "  maintenance-health:" in text
    block = text.split("  maintenance-health:", 1)[1].split("  oidc-policy:", 1)[0]
    assert "fetch-depth: 0" in block
    assert "fetch-tags: true" in block
    assert "run_project09_maintenance_health.py --ci --output" in block
    assert "actions/upload-artifact@v7" in block


def test_runbook_documents_ci_health_snapshot_mode():
    root = Path(__file__).resolve().parents[1]
    text = (root / "docs" / "maintenance" / "MAINTENANCE_RUNBOOK.md").read_text(encoding="utf-8-sig")
    assert "--ci --output" in text
    assert "CI artifact" in text
    assert "does not replace" in text
def test_public_snapshot_contract_matches_immutable_source_baseline():
    policy = {
        "visibility_target": "PUBLIC",
        "history_mode": "SANITIZED_SNAPSHOT",
        "private_history_excluded": True,
        "source_baseline_release": "v2.0.1",
        "source_baseline_commit": "653e230c5a80fff90232ad56b4e16ff393f95111",
        "source_baseline_ci_run": 35070068492,
    }
    baseline = {
        "release": "v2.0.1",
        "commit": "653e230c5a80fff90232ad56b4e16ff393f95111",
        "ci_run": 35070068492,
    }
    result = check_public_snapshot_contract(policy, baseline)
    assert result["passed"] is True
    assert result["errors"] == []


def test_sanitized_public_snapshot_can_exclude_private_baseline_tag(tmp_path: Path):
    repo = tmp_path / "public"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Public Snapshot Test")
    (repo / "README.md").write_text("sanitized public snapshot\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-m", "public snapshot")
    state = check_git_state(
        repo,
        baseline_release="v2.0.1",
        baseline_commit="653e230c5a80fff90232ad56b4e16ff393f95111",
        require_baseline_tag=False,
    )
    assert state["baseline_tag_required"] is False
    assert state["passed"] is True
