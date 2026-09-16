from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "athena_optimization.json"
TF = ROOT / "infra" / "terraform" / "modules" / "athena_optimization" / "main.tf"
CI = ROOT / ".github" / "workflows" / "ci.yml"
OUT = ROOT / "evidence" / "part-24" / "policy_validation.json"


def main() -> int:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    tf = TF.read_text(encoding="utf-8")
    ci = CI.read_text(encoding="utf-8")
    errors: list[str] = []

    required_cfg = {
        "projection_enabled": True,
        "predicate_pushdown": True,
        "column_pruning": True,
        "persistent_resources_created": False,
    }
    for key, expected in required_cfg.items():
        if cfg.get(key) != expected:
            errors.append(f"config:{key}")

    required_tf = [
        '"projection.enabled"',
        '"projection.event_date.type"',
        '"projection.region.type"',
        '"storage.location.template"',
        "bytes_scanned_cutoff_per_query",
        "publish_cloudwatch_metrics_enabled = true",
        'encryption_option = "SSE_KMS"',
    ]

    for token in required_tf:
        if token not in tf:
            errors.append(f"terraform_missing:{token}")
    if "athena-optimization-policy:" not in ci:
        errors.append("ci_gate_missing")
    if "tests/test_part24_athena_optimization.py" not in ci:
        errors.append("ci_test_missing")

    result = {
        "part": 24,
        "contract_valid": not any(e.startswith("config:") for e in errors),
        "terraform_design_valid": not any(e.startswith("terraform_missing:") for e in errors),
        "ci_athena_gate_present": "ci_gate_missing" not in errors and "ci_test_missing" not in errors,
        "aws_runtime_status": cfg["aws_runtime_status"],
        "persistent_resources_created": cfg["persistent_resources_created"],
        "errors": errors,
        "passed": not errors,
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
