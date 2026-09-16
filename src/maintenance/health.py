from __future__ import annotations

from pathlib import Path
import json
import subprocess
from typing import Any


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo, text=True, capture_output=True
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip()


def check_static_contract(cfg: dict[str, Any], baseline: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if cfg.get("project_status") != "COMPLETE":
        errors.append("PROJECT_NOT_COMPLETE")
    if cfg.get("parts_closed") != "0-38":
        errors.append("PART_SCOPE_DRIFT")
    if cfg.get("phase2_status") != "CLOSED":
        errors.append("PHASE2_NOT_CLOSED")
    if cfg.get("next_mode") != "MAINTENANCE_ONLY":
        errors.append("MODE_DRIFT")
    if cfg.get("part39_exists") is not False:
        errors.append("PART39_SCOPE_DRIFT")
    pairs = (
        ("maintenance_baseline_release", "release", "BASELINE_RELEASE_MISMATCH"),
        ("maintenance_baseline_commit", "commit", "BASELINE_COMMIT_MISMATCH"),
        ("maintenance_ci_run", "ci_run", "BASELINE_CI_MISMATCH"),
    )
    for cfg_key, baseline_key, error in pairs:
        if cfg.get(cfg_key) != baseline.get(baseline_key):
            errors.append(error)
    if baseline.get("ci_conclusion") != "success":
        errors.append("BASELINE_CI_NOT_SUCCESS")
    return {"passed": not errors, "errors": errors}


def check_public_snapshot_contract(
    policy: dict[str, Any], baseline: dict[str, Any]
) -> dict[str, Any]:
    errors: list[str] = []
    if policy.get("visibility_target") != "PUBLIC":
        errors.append("PUBLIC_VISIBILITY_NOT_DECLARED")
    if policy.get("history_mode") != "SANITIZED_SNAPSHOT":
        errors.append("PUBLIC_HISTORY_MODE_INVALID")
    if policy.get("private_history_excluded") is not True:
        errors.append("PRIVATE_HISTORY_NOT_EXCLUDED")
    pairs = (
        ("source_baseline_release", "release", "PUBLIC_BASELINE_RELEASE_MISMATCH"),
        ("source_baseline_commit", "commit", "PUBLIC_BASELINE_COMMIT_MISMATCH"),
        ("source_baseline_ci_run", "ci_run", "PUBLIC_BASELINE_CI_MISMATCH"),
    )
    for policy_key, baseline_key, error in pairs:
        if policy.get(policy_key) != baseline.get(baseline_key):
            errors.append(error)
    return {"passed": not errors, "errors": errors}

def check_git_state(
    repo: Path,
    *,
    baseline_release: str,
    baseline_commit: str,
    expected_branch: str | None = None,
    expected_upstream: str | None = None,
    require_baseline_tag: bool = True,
) -> dict[str, Any]:
    errors: list[str] = []
    status = _git(repo, "status", "--porcelain")
    worktree_clean = status == ""
    if not worktree_clean:
        errors.append("WORKTREE_DIRTY")
    branch = _git(repo, "branch", "--show-current")
    if expected_branch is not None and branch != expected_branch:
        errors.append("BRANCH_MISMATCH")

    try:
        upstream = _git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    except RuntimeError:
        upstream = None
    if expected_upstream is not None and upstream != expected_upstream:
        errors.append("UPSTREAM_MISMATCH")

    try:
        tag_target = _git(repo, "rev-list", "-n", "1", baseline_release)
        tag_matches = tag_target == baseline_commit
    except RuntimeError:
        tag_target = None
        tag_matches = False
    if require_baseline_tag and not tag_matches:
        errors.append("BASELINE_TAG_MISMATCH")

    return {
        "branch": branch,
        "upstream": upstream,
        "worktree_clean": worktree_clean,
        "tag_target": tag_target,
        "tag_matches_baseline": tag_matches,
        "baseline_tag_required": require_baseline_tag,
        "errors": errors,
        "passed": not errors,
    }


def summarize_health(gates: dict[str, dict[str, Any]]) -> dict[str, Any]:
    failed = [name for name, gate in gates.items() if gate.get("passed") is not True]
    passed = not failed
    return {
        "status": "HEALTHY" if passed else "BLOCKED",
        "failed_gates": failed,
        "passed": passed,
    }


def write_health_snapshot(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2) + "\n",
        encoding="utf-8",
    )


def _contains_sensitive_key(value: Any) -> bool:
    sensitive_fragments = (
        "password", "passwd", "secret", "token", "credential",
        "access_key", "private_key", "client_secret",
    )
    if isinstance(value, dict):
        for key, child in value.items():
            key_lower = str(key).lower()
            if any(fragment in key_lower for fragment in sensitive_fragments):
                return True
            if _contains_sensitive_key(child):
                return True
    elif isinstance(value, list):
        return any(_contains_sensitive_key(item) for item in value)
    return False


def validate_health_snapshot(
    payload: dict[str, Any], *, require_ci_provenance: bool = False
) -> dict[str, Any]:
    import re

    errors: list[str] = []
    if payload.get("schema_version") != "1.0":
        errors.append("SCHEMA_VERSION_INVALID")
    if payload.get("project") != "P09":
        errors.append("PROJECT_INVALID")
    if payload.get("mode") != "MAINTENANCE_ONLY":
        errors.append("MODE_INVALID")
    if not re.fullmatch(r"v2\.0\.1@[0-9a-f]{7,40}", str(payload.get("baseline", ""))):
        errors.append("BASELINE_INVALID")
    if payload.get("status") not in {"HEALTHY", "BLOCKED"}:
        errors.append("STATUS_INVALID")
    if not isinstance(payload.get("passed"), bool):
        errors.append("PASSED_INVALID")
    if not isinstance(payload.get("failed_gates"), list):
        errors.append("FAILED_GATES_INVALID")
    if not isinstance(payload.get("gates"), dict):
        errors.append("GATES_INVALID")

    provenance = payload.get("provenance")
    if not isinstance(provenance, dict):
        errors.append("PROVENANCE_INVALID")
    else:
        source_commit = str(provenance.get("source_commit", ""))
        if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
            errors.append("SOURCE_COMMIT_INVALID")
        if require_ci_provenance:
            run_id = str(provenance.get("workflow_run_id", ""))
            workflow_sha = str(provenance.get("workflow_sha", ""))
            if not run_id.isdigit():
                errors.append("WORKFLOW_RUN_ID_INVALID")
            if not re.fullmatch(r"[0-9a-f]{40}", workflow_sha):
                errors.append("WORKFLOW_SHA_INVALID")
            if workflow_sha and source_commit and workflow_sha != source_commit:
                errors.append("WORKFLOW_SHA_MISMATCH")

    if _contains_sensitive_key(payload):
        errors.append("SENSITIVE_KEY_PRESENT")
    if payload.get("status") == "HEALTHY" and payload.get("passed") is not True:
        errors.append("STATUS_PASS_MISMATCH")
    if payload.get("status") == "HEALTHY" and payload.get("failed_gates") not in ([], None):
        errors.append("HEALTHY_HAS_FAILED_GATES")
    return {"passed": not errors, "errors": errors}
