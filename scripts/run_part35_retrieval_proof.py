from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.security.kms_secret_lifecycle import (
    application_retrieval_pattern,
    authorize_retrieval,
    build_audit_report,
    load_policy,
    retrieval_with_rotation_refresh,
)

POLICY = load_policy(ROOT / "config" / "kms_secret_lifecycle.json")
EVIDENCE = ROOT / "evidence" / "part-35"
EVIDENCE.mkdir(parents=True, exist_ok=True)

base = dict(
    principal="role:app-runtime",
    environment="dev",
    requested_secret_name="p09/dev/app/runtime",
    requested_version_stage="AWSCURRENT",
    current_version_id="v2",
    secret_read_allowed=True,
    kms_grant_present=True,
    encryption_context_matches=True,
)
current = authorize_retrieval(POLICY, cached_version_id="v2", **base)
rotation = retrieval_with_rotation_refresh(POLICY, cached_version_id="v1", **base)
denied = authorize_retrieval(POLICY, cached_version_id="v2", secret_read_allowed=False, **{k: v for k, v in base.items() if k != "secret_read_allowed"})

decisions = [current, *rotation, denied]
report = build_audit_report(POLICY, decisions)
report.update({
    "retrieval_pattern": application_retrieval_pattern(POLICY, "dev"),
    "current_read_allowed": current.allowed,
    "rotation_refresh_then_allow": [item.status for item in rotation] == ["RETRY", "ALLOW"],
    "denied_read_proven": denied.reason == "SECRET_READ_DENIED",
    "authenticated_aws_runtime": False,
})
report["passed"] = all((report["current_read_allowed"], report["rotation_refresh_then_allow"], report["denied_read_proven"], report["passed"]))
(EVIDENCE / "retrieval_proof.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
