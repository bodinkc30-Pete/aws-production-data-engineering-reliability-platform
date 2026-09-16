from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import re

from src.contracts.release_gate import (
    deprecation_errors,
    deprecation_window_days,
    evaluate_release,
    load_release_contract,
    ownership_errors,
    producer_change_errors,
    release_sequence_errors,
    semantic_state_errors,
)

ROOT = Path(__file__).resolve().parents[1]
RELEASES = ROOT / "contracts" / "order_event" / "releases"
POLICY = json.loads((ROOT / "config" / "data_contract_release.json").read_text(encoding="utf-8-sig"))
V1 = load_release_contract(RELEASES / "v1.json")
V2 = load_release_contract(RELEASES / "v2.json")
GOOD = load_release_contract(RELEASES / "candidate_v3_compatible.json")
HISTORY = [V1, V2]


def decision(candidate: dict) -> dict:
    return evaluate_release(ROOT, HISTORY, candidate, POLICY)


def test_phase2_marks_part33_current():
    text = (ROOT / "config" / "phase2.yaml").read_text(encoding="utf-8-sig")
    match = re.search(r"current_extended_part:\s*(\d+)", text)
    assert match and int(match.group(1)) >= 33


def test_versioned_release_contracts_are_sequential():
    assert V1["contract_version"] == 1
    assert V2["contract_version"] == 2
    assert GOOD["contract_version"] == 3
    assert release_sequence_errors(HISTORY, GOOD) == []


def test_compatible_candidate_passes_release_gate():
    result = decision(GOOD)
    assert result["status"] == "PASS"
    assert result["merge_allowed"] is True
    assert result["errors"] == []


def test_compatible_candidate_adds_only_optional_source_system():
    change = decision(GOOD)["schema_change"]
    assert change["new_optional_fields"] == ["source_system"]
    assert change["required_removed"] == []
    assert change["type_changes"] == []


def test_producer_and_consumers_have_owners():
    assert ownership_errors(GOOD) == []


def test_required_semantic_states_remain_distinct():
    assert semantic_state_errors(HISTORY, GOOD, set(POLICY["required_semantic_states"])) == []


def test_deprecation_window_is_at_least_policy_minimum():
    assert deprecation_window_days(GOOD) == 30
    assert deprecation_errors(V2, GOOD, POLICY["minimum_deprecation_days"]) == []


def test_required_field_removal_blocks_pr():
    bad = load_release_contract(RELEASES / "breaking_remove_required.json")
    result = decision(bad)
    assert result["status"] == "BLOCK"
    assert any("required_field_removed:amount" in item for item in result["errors"])


def test_incompatible_type_change_blocks_pr():
    bad = load_release_contract(RELEASES / "breaking_type_change.json")
    result = decision(bad)
    assert result["status"] == "BLOCK"
    assert any("type_changed:amount" in item for item in result["errors"])


def test_semantic_state_collapse_blocks_pr():
    bad = load_release_contract(RELEASES / "breaking_semantic_collapse.json")
    result = decision(bad)
    assert result["status"] == "BLOCK"
    assert "semantic_state_collapsed:MISSING->UNKNOWN" in result["errors"]


def test_undocumented_producer_change_blocks_pr():
    bad = load_release_contract(RELEASES / "breaking_undocumented_producer.json")
    result = decision(bad)
    assert result["status"] == "BLOCK"
    assert "undocumented_producer_change:order-ingestion->order-api-v2" in result["errors"]


def test_documented_producer_change_can_pass_producer_rule():
    candidate = load_release_contract(RELEASES / "breaking_undocumented_producer.json")
    candidate["producer_change_documentation"] = {
        "reason": "service ownership migration", "ticket": "P09-3301", "approved_by": "commerce-platform"
    }
    assert producer_change_errors(V2, candidate, True) == []


def test_short_deprecation_window_blocks_pr():
    candidate = deepcopy(GOOD)
    candidate["prior_version_deprecation"]["sunset_date"] = "2026-09-30"
    result = decision(candidate)
    assert result["status"] == "BLOCK"
    assert "deprecation_window_too_short:14" in result["errors"]


def test_missing_consumer_owner_blocks_pr():
    candidate = deepcopy(GOOD)
    candidate["consumers"][0]["owner"] = ""
    result = decision(candidate)
    assert "consumer_owner_missing:order-mart" in result["errors"]


def test_missing_required_semantic_state_blocks_pr():
    candidate = deepcopy(GOOD)
    candidate["semantic_states"].remove("REDACTED")
    result = decision(candidate)
    assert "required_semantic_state_missing:REDACTED" in result["errors"]
    assert "semantic_state_removed:REDACTED" in result["errors"]


def test_nonsequential_contract_version_blocks_pr():
    candidate = deepcopy(GOOD)
    candidate["contract_version"] = 4
    assert "contract_version_not_sequential:expected_3" in decision(candidate)["errors"]


def test_supersedes_must_match_previous_version():
    candidate = deepcopy(GOOD)
    candidate["supersedes"] = 1
    assert "supersedes_mismatch" in decision(candidate)["errors"]


def test_policy_requires_pr_block_for_breaking_changes():
    assert POLICY["breaking_change_policy"] == "BLOCK_PR"
    assert POLICY["deprecation_policy"] == "NOTICE_BEFORE_SUNSET"
    assert POLICY["semantic_state_policy"] == "DISTINCT_STATES_MUST_NOT_COLLAPSE"


def test_ci_has_data_contract_release_gate():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8-sig")
    assert "data-contract-release-policy:" in ci
    assert "run_part33_pr_contract_checks.py" in ci
    assert "run_part33_failure_lab.py" in ci


def test_part33_runtime_does_not_overclaim_aws():
    assert POLICY["aws_runtime_status"].startswith("NOT_REQUIRED")
    assert POLICY["persistent_resources_created"] is False


def test_pr_evidence_contains_pass_and_block_examples():
    report_path = ROOT / "evidence" / "part-33" / "pr_contract_checks.json"
    if not report_path.exists():
        return
    report = json.loads(report_path.read_text(encoding="utf-8-sig"))
    assert report["results"]["compatible_v3"]["status"] == "PASS"
    assert report["results"]["semantic_state_collapse"]["status"] == "BLOCK"


def test_failure_lab_covers_required_roadmap_cases():
    lab_path = ROOT / "evidence" / "part-33" / "failure_lab.json"
    if not lab_path.exists():
        return
    lab = json.loads(lab_path.read_text(encoding="utf-8-sig"))
    for key in ("required_field_removal", "incompatible_type_change", "semantic_state_collapse", "undocumented_producer_change"):
        assert lab[key]["detected"] is True
