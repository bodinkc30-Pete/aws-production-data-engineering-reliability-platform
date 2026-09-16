from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts.schema_evolution import (
    COMPATIBILITY_MODES,
    compatibility_errors,
    load_schema,
    registration_decision,
    validate_record,
)

DIR = ROOT / "contracts" / "order_event"
V1 = load_schema(DIR / "v1.json")
V2 = load_schema(DIR / "v2.json")
REMOVED = load_schema(DIR / "breaking_remove_required.json")
TYPE_CHANGE = load_schema(DIR / "breaking_type_change.json")

reordered = json.loads(json.dumps(V1))
reordered["required"] = list(reversed(reordered["required"]))
reordered["properties"] = dict(reversed(list(reordered["properties"].items())))
CASES = {"add_optional": V2, "remove_required": REMOVED, "type_change": TYPE_CHANGE, "reordered": reordered}


def main() -> int:
    out_dir = ROOT / "evidence" / "part-20"
    out_dir.mkdir(parents=True, exist_ok=True)
    matrix = {}
    for mode in sorted(COMPATIBILITY_MODES):
        matrix[mode] = {}
        for name, candidate in CASES.items():
            errors = compatibility_errors([V1], candidate, mode)
            matrix[mode][name] = {"accepted": not errors, "errors": errors}

    unknown_record = {
        "event_id": "e1", "order_id": "o1", "event_type": "CREATED",
        "event_time": "2026-09-14T00:00:00Z", "amount": 1.0, "future_field": "safe",
    }
    removed_decision = registration_decision([V1], REMOVED, "BACKWARD_ALL")
    type_decision = registration_decision([V1], TYPE_CHANGE, "BACKWARD_ALL")
    report = {
        "part": 20,
        "runtime": "deterministic_simulation",
        "removed_required_rejected": not removed_decision["accepted"],
        "type_change_rejected": not type_decision["accepted"],
        "reordered_fields_accepted": not compatibility_errors([V1], reordered, "BACKWARD_ALL"),
        "optional_field_accepted": not compatibility_errors([V1], V2, "BACKWARD_ALL"),
        "unknown_new_field_tolerated": not validate_record(unknown_record, V1, ignore_unknown=True),
        "rollback_to_version": removed_decision["rollback_to_version"],
    }
    report["passed"] = all([
        report["removed_required_rejected"], report["type_change_rejected"],
        report["reordered_fields_accepted"], report["optional_field_accepted"],
        report["unknown_new_field_tolerated"], report["rollback_to_version"] == 1,
    ])
    (out_dir / "compatibility_matrix.json").write_text(json.dumps(matrix, indent=2), encoding="utf-8")
    (out_dir / "failure_lab.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
