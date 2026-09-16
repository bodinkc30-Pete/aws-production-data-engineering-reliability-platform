from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "part-31"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> int:
    errors: list[str] = []
    cfg = load_json(ROOT / "config" / "incident_routing.json")
    failure = load_json(EVIDENCE / "failure_lab.json")
    tf = (ROOT / "infra" / "terraform" / "modules" / "incident_routing" / "main.tf").read_text(encoding="utf-8-sig")
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    doc = (ROOT / "docs" / "part-31" / "AUTOMATED_INCIDENT_ROUTING_RUNBOOK_AUTOMATION.md").read_text(encoding="utf-8-sig")

    required_cfg = ["target_retry_attempts", "duplicate_cooldown_seconds", "retry_storm_threshold", "safe_auto_actions", "approval_required_actions"]
    for key in required_cfg:
        if key not in cfg:
            errors.append(f"missing config key: {key}")

    for token in [
        "aws_cloudwatch_event_bus", "aws_cloudwatch_event_rule",
        "aws_cloudwatch_event_target", "aws_sns_topic", "retry_policy",
        "dead_letter_config", "aws_sqs_queue", "events.amazonaws.com",
    ]:
        if token not in tf:
            errors.append(f"terraform missing {token}")

    runbooks = [
        "data-quality-incident.md",
        "freshness-breach.md",
        "pipeline-failure.md",
        "platform-dependency.md",
        "security-escalation.md",
    ]
    for name in runbooks:
        if not (ROOT / "runbooks" / name).exists():
            errors.append(f"missing runbook {name}")

    if not failure.get("passed"):
        errors.append("failure lab did not pass")
    if "incident-routing-policy:" not in ci:
        errors.append("CI incident routing gate missing")
    if "never auto-executes" not in doc:
        errors.append("safe remediation documentation missing")

    result = {
        "part": 31,
        "routing_contract_valid": not any(e.startswith("missing config") for e in errors),
        "terraform_design_valid": not any(e.startswith("terraform missing") for e in errors),
        "runbooks_present": not any(e.startswith("missing runbook") for e in errors),
        "failure_lab_valid": failure.get("passed") is True,
        "ci_incident_gate_present": "incident-routing-policy:" in ci,
        "aws_runtime_status": cfg.get("aws_runtime_status"),
        "persistent_resources_created": cfg.get("persistent_resources_created"),
        "errors": errors,
        "passed": not errors,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "policy_validation.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
