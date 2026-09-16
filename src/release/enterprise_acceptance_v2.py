from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def closure_record_passed(record: dict) -> bool:
    if record.get("all_rounds_passed") is True:
        return True
    if record.get("overall_passed") is True:
        return True
    if str(record.get("overall", "")).upper() == "PASS":
        return True
    return False


def failure_lab_record_passed(record: dict) -> bool:
    if record.get("passed") is not True:
        return False
    cases = record.get("failure_cases", {})
    return all(case.get("detected") is True for case in cases.values()) if cases else True


def validate_phase2_closures(root: Path, parts: Iterable[int]) -> dict:
    missing_or_failed = []
    checked = 0
    for part in parts:
        checked += 1
        path = root / "evidence" / f"part-{part}" / f"part{part}_validation_3round.json"
        if not path.exists() or not closure_record_passed(load_json(path)):
            missing_or_failed.append(part)
    return {
        "passed": not missing_or_failed,
        "checked_count": checked,
        "closed_count": checked - len(missing_or_failed),
        "missing_or_failed_parts": missing_or_failed,
    }


def validate_failure_evidence(root: Path, parts: Iterable[int]) -> dict:
    missing_or_failed = []
    checked = 0
    for part in parts:
        checked += 1
        path = root / "evidence" / f"part-{part}" / "failure_lab.json"
        if not path.exists() or not failure_lab_record_passed(load_json(path)):
            missing_or_failed.append(part)
    return {
        "passed": not missing_or_failed,
        "checked_count": checked,
        "verified_count": checked - len(missing_or_failed),
        "missing_or_failed_parts": missing_or_failed,
    }


def validate_claim_record(record: dict) -> dict:
    violations = []
    if not record.get("billing_data_verified", False) and record.get("exact_bill_claimed", False):
        violations.append("UNSUPPORTED_BILLING_CLAIM")
    if not record.get("credits_verified", False) and record.get("credit_balance_claimed", False):
        violations.append("UNSUPPORTED_CREDIT_CLAIM")
    if record.get("real_enterprise_production_claim", False):
        violations.append("UNSUPPORTED_PRODUCTION_OWNERSHIP_CLAIM")
    if record.get("all_phase2_authenticated_aws_runtime_claim", False):
        violations.append("UNSUPPORTED_ALL_RUNTIME_CLAIM")
    return {"passed": not violations, "violations": violations}


def evaluate_release_inputs(closures_ok: bool, failures_ok: bool, regression_ok: bool, docs_ok: bool, claims_ok: bool) -> dict:
    ordered = [
        (closures_ok, "PART_CLOSURE_INCOMPLETE"),
        (failures_ok, "FAILURE_EVIDENCE_MISSING"),
        (regression_ok, "CROSS_WAVE_REGRESSION_FAILED"),
        (docs_ok, "PORTFOLIO_PACKAGE_INCOMPLETE"),
        (claims_ok, "CLAIM_BOUNDARY_VIOLATION"),
    ]
    for passed, reason in ordered:
        if not passed:
            return {"status": "BLOCKED", "reason": reason, "passed": False}
    return {"status": "ACCEPTED", "reason": "ENTERPRISE_ACCEPTANCE_PASSED", "passed": True}


def junit_counts(path: Path) -> dict:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    return {
        "tests": sum(int(s.attrib.get("tests", 0)) for s in suites),
        "failures": sum(int(s.attrib.get("failures", 0)) for s in suites),
        "errors": sum(int(s.attrib.get("errors", 0)) for s in suites),
        "skipped": sum(int(s.attrib.get("skipped", 0)) for s in suites),
    }


def validate_portfolio_docs(root: Path, required_docs: Iterable[str]) -> dict:
    doc_root = root / "docs" / "part-38"
    missing = [name for name in required_docs if not (doc_root / name).exists()]
    if not (root / "RELEASE_NOTES_PHASE2_v2.0.0.md").exists():
        missing.append("RELEASE_NOTES_PHASE2_v2.0.0.md")
    return {"passed": not missing, "missing": missing}


def evaluate_repository(root: Path, policy: dict, regression_junit: Path) -> dict:
    closures = validate_phase2_closures(root, policy["required_closed_parts"])
    failures = validate_failure_evidence(root, policy["failure_evidence_parts"])
    regression = junit_counts(regression_junit)
    regression_ok = (
        regression["tests"] >= policy["minimum_full_regression_tests"]
        and regression["failures"] == 0 and regression["errors"] == 0
    )
    docs = validate_portfolio_docs(root, policy["required_portfolio_docs"])
    truth = policy["truth_boundary"]
    claims = validate_claim_record({
        "billing_data_verified": False,
        "exact_bill_claimed": truth["exact_aws_bill_claim"],
        "credits_verified": False,
        "credit_balance_claimed": truth["credit_balance_claim"],
        "real_enterprise_production_claim": truth["real_enterprise_production_claim"],
        "all_phase2_authenticated_aws_runtime_claim": truth["all_phase2_authenticated_aws_runtime_claim"],
    })
    decision = evaluate_release_inputs(closures["passed"], failures["passed"], regression_ok, docs["passed"], claims["passed"])
    return {
        "part": 38,
        "closures": closures,
        "failure_evidence": failures,
        "full_regression": regression,
        "regression_passed": regression_ok,
        "portfolio_docs": docs,
        "claim_boundary": claims,
        "truth_boundary": truth,
        "decision": decision,
        "passed": decision["passed"],
    }
