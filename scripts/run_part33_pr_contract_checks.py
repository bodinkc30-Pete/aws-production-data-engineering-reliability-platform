from __future__ import annotations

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

cases = {
    "compatible_v3": "candidate_v3_compatible.json",
    "required_field_removal": "breaking_remove_required.json",
    "incompatible_type_change": "breaking_type_change.json",
    "semantic_state_collapse": "breaking_semantic_collapse.json",
    "undocumented_producer_change": "breaking_undocumented_producer.json",
}
results: dict[str, dict] = {}
for name, filename in cases.items():
    candidate = load_release_contract(RELEASES / filename)
    results[name] = evaluate_release(ROOT, history, candidate, policy)

expected = {
    "compatible_v3": "PASS",
    "required_field_removal": "BLOCK",
    "incompatible_type_change": "BLOCK",
    "semantic_state_collapse": "BLOCK",
    "undocumented_producer_change": "BLOCK",
}
passed = all(results[name]["status"] == status for name, status in expected.items())
report = {
    "part": 33,
    "gate": "PR_STYLE_DATA_CONTRACT_CHECK",
    "compatibility_mode": policy["compatibility_mode"],
    "minimum_deprecation_days": policy["minimum_deprecation_days"],
    "results": results,
    "expected_status": expected,
    "passed": passed,
}
(EVIDENCE / "pr_contract_checks.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if passed else 1)
