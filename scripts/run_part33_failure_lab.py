from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts.release_gate import evaluate_release, load_release_contract

RELEASES = ROOT / "contracts" / "order_event" / "releases"
EVIDENCE = ROOT / "evidence" / "part-33"
EVIDENCE.mkdir(parents=True, exist_ok=True)
policy = json.loads((ROOT / "config" / "data_contract_release.json").read_text(encoding="utf-8-sig"))
history = [load_release_contract(RELEASES / "v1.json"), load_release_contract(RELEASES / "v2.json")]


def check(filename: str) -> dict:
    return evaluate_release(ROOT, history, load_release_contract(RELEASES / filename), policy)
required_removed = check("breaking_remove_required.json")
type_changed = check("breaking_type_change.json")
semantic_collapse = check("breaking_semantic_collapse.json")
producer_change = check("breaking_undocumented_producer.json")
short_window = load_release_contract(RELEASES / "candidate_v3_compatible.json")
short_window = deepcopy(short_window)
short_window["prior_version_deprecation"]["sunset_date"] = "2026-09-30"
short_window_result = evaluate_release(ROOT, history, short_window, policy)

report = {
    "part": 33,
    "required_field_removal": {"detected": required_removed["status"] == "BLOCK", "errors": required_removed["errors"]},
    "incompatible_type_change": {"detected": type_changed["status"] == "BLOCK", "errors": type_changed["errors"]},
    "semantic_state_collapse": {"detected": semantic_collapse["status"] == "BLOCK", "errors": semantic_collapse["errors"]},
    "undocumented_producer_change": {"detected": producer_change["status"] == "BLOCK", "errors": producer_change["errors"]},
    "short_deprecation_window": {"detected": short_window_result["status"] == "BLOCK", "errors": short_window_result["errors"]},
}
report["passed"] = all(item["detected"] for key, item in report.items() if isinstance(item, dict))
(EVIDENCE / "failure_lab.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
