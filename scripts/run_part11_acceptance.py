from pathlib import Path
import json
import os
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence"
OUT = E / "part-11"
OUT.mkdir(parents=True, exist_ok=True)

def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))

def junit_counts(path):
    root = ET.parse(ROOT / path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    return {
        "tests": sum(int(x.attrib.get("tests", 0)) for x in suites),
        "failures": sum(int(x.attrib.get("failures", 0)) for x in suites),
        "errors": sum(int(x.attrib.get("errors", 0)) for x in suites),
    }

golden = sorted((ROOT / "data/part-01/golden").glob("*.csv"))
bad = sorted((ROOT / "data/part-01/bad-fixtures").glob("*.csv"))
p5 = load("evidence/part-05/test_summary.json")
p8 = load("evidence/part-08/part8_local_summary.json")
p9 = load("evidence/part-09/part9_test_summary.json")
p10 = load("evidence/part10_test_summary.json")
junit_path = os.environ.get("P09_REGRESSION_JUNIT", "evidence/part-11/final_full_regression.xml")
reg = junit_counts(junit_path)
checks = {
    "golden_dataset_count_23": len(golden) == 23,
    "negative_fixture_count_15": len(bad) == 15,
    "part5_quality_passed": p5["passed"],
    "part5_regression_passed": p5["regression_passed"],
    "part5_uat_passed": p5["uat_passed"],
    "silent_failure_detected": p8["technical_success_but_data_fail"],
    "publication_blocked_on_data_fail": p8["publication_blocked"],
    "recovery_and_reconciliation_passed": p8["recovery_published"] and p8["post_recovery_reconciliation_passed"],
    "performance_evidence_passed": p9["passed"],
    "security_governance_passed": p10["passed"],
    "full_regression_minimum_155_passed": reg["tests"] >= 155 and reg["failures"] == 0 and reg["errors"] == 0,
}
report = {
    "run_type": "production-style portfolio acceptance using synthetic/local and previously authenticated AWS evidence",
    "real_bank_production_claim": False,
    "golden_datasets": len(golden),
    "negative_fixtures": len(bad),
    "full_regression": reg,
    "checks": checks,
    "passed": all(checks.values()),
}
(OUT / "e2e_acceptance.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
