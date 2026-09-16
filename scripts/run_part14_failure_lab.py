from copy import deepcopy
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.environments.environment_policy import load_environment, validate_environment

CONFIG = ROOT / "config" / "environments"


def main() -> int:
    dev = load_environment(CONFIG / "dev.json")
    test = load_environment(CONFIG / "test.json")
    prod = load_environment(CONFIG / "prod.json")

    wrong_identifier = deepcopy(dev)
    wrong_identifier["resource_prefix"] = "p09-prod"

    missing_variable = deepcopy(test)
    missing_variable["required_variables"] = []

    unsafe_reference = deepcopy(prod)
    unsafe_reference["cross_environment_references"] = ["dev.raw"]

    cases = {
        "production_identifier_in_dev": validate_environment(wrong_identifier),
        "missing_required_variable": validate_environment(missing_variable),
        "unsafe_cross_environment_reference": validate_environment(unsafe_reference),
    }
    expected = {
        "production_identifier_in_dev": "resource_prefix_environment_mismatch",
        "missing_required_variable": "required_variables_empty",
        "unsafe_cross_environment_reference": "cross_environment_references_not_allowed",
    }
    detected = {name: expected[name] in errors for name, errors in cases.items()}
    report = {
        "cases": cases,
        "detected": detected,
        "all_expected_failures_detected": all(detected.values()),
    }
    out = ROOT / "evidence" / "part-14" / "failure_lab.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["all_expected_failures_detected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
