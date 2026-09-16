from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.security.kms_secret_lifecycle import authorize_retrieval, load_policy, retrieval_with_rotation_refresh

POLICY = load_policy(ROOT / "config" / "kms_secret_lifecycle.json")
EVIDENCE = ROOT / "evidence" / "part-35"
EVIDENCE.mkdir(parents=True, exist_ok=True)

base = dict(
    principal="role:app-runtime",
    environment="dev",
    requested_secret_name="p09/dev/app/runtime",
    requested_version_stage="AWSCURRENT",
    cached_version_id="v2",
    current_version_id="v2",
    secret_read_allowed=True,
    kms_grant_present=True,
    encryption_context_matches=True,
)
denied_read = authorize_retrieval(POLICY, **{**base, "secret_read_allowed": False})
missing_grant = authorize_retrieval(POLICY, **{**base, "kms_grant_present": False})
wrong_env = authorize_retrieval(POLICY, **{**base, "requested_secret_name": "p09/prod/app/runtime"})
rotated = retrieval_with_rotation_refresh(POLICY, **{**base, "cached_version_id": "v1"})

report = {
    "part": 35,
    "denied_secret_read": {"detected": denied_read.reason == "SECRET_READ_DENIED", "reason": denied_read.reason},
    "missing_key_grant": {"detected": missing_grant.reason == "KMS_DECRYPT_MISSING_GRANT", "reason": missing_grant.reason},
    "wrong_environment_secret": {"detected": wrong_env.reason == "WRONG_ENVIRONMENT_SECRET", "reason": wrong_env.reason},
    "rotated_secret": {
        "detected": [item.status for item in rotated] == ["RETRY", "ALLOW"],
        "statuses": [item.status for item in rotated],
        "reasons": [item.reason for item in rotated],
    },
}
report["passed"] = all(item["detected"] for key, item in report.items() if key not in {"part", "passed"})
(EVIDENCE / "failure_lab.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
