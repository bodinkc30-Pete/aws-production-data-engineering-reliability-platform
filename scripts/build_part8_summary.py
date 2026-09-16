from pathlib import Path
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence" / "part-08"
scenario = json.loads((E / "incident_recovery_scenario.json").read_text(encoding="utf-8-sig"))
local = json.loads((E / "part8_local_summary.json").read_text(encoding="utf-8-sig"))
cloud = json.loads((E / "cloudwatch_runtime.json").read_text(encoding="utf-8-sig"))
teardown = json.loads((E / "cloudwatch_teardown.json").read_text(encoding="utf-8-sig"))
xml_root = ET.parse(E / "pytest-junit.xml").getroot()
suite = xml_root if xml_root.tag == "testsuite" else xml_root.find("testsuite")
summary = {
    "pytest_tests": int(suite.attrib.get("tests", 0)),
    "pytest_failures": int(suite.attrib.get("failures", 0)),
    "pytest_errors": int(suite.attrib.get("errors", 0)),
    "technical_success_but_data_fail": local["technical_success_but_data_fail"],
    "publication_blocked": local["publication_blocked"],
    "missing_rate_anomaly_detected": local["missing_rate_anomaly_detected"],
    "no_retry_for_data_defect": local["no_retry_for_data_defect"],
    "post_recovery_reconciliation_passed": local["post_recovery_reconciliation_passed"],
}
summary.update({
    "cloudwatch_runtime_passed": cloud.get("passed") is True,
    "incident_alarm_observed": cloud.get("incident_alarm", {}).get("observed") is True,
    "recovery_alarm_ok": cloud.get("recovery_alarm", {}).get("observed") is True,
    "cloudwatch_log_events": len(cloud.get("log_events", [])),
    "cloud_compute_resources_created": cloud.get("compute_resources_created"),
    "teardown_passed": teardown.get("passed") is True,
    "alarms_remaining": teardown.get("alarms_remaining"),
    "log_groups_remaining": teardown.get("log_groups_remaining"),
    "baseline_amount": scenario["baseline_profile"]["amount_total"],
    "recovery_amount": scenario["recovery_profile"]["amount_total"],
    "recovery_rows": scenario["recovery_profile"]["row_count"],
    "incident_empty_rate": scenario["incident_profile"]["empty_rate"],
    "incident_missing_rate": scenario["incident_profile"]["missing_rate"],
})
summary["passed"] = all([
    summary["pytest_failures"] == 0,
    summary["pytest_errors"] == 0,
    summary["technical_success_but_data_fail"],
    summary["publication_blocked"],
    summary["post_recovery_reconciliation_passed"],
    summary["cloudwatch_runtime_passed"],
    summary["teardown_passed"],
])
(E / "part8_test_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
