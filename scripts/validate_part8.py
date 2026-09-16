from pathlib import Path
import json, re

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence" / "part-08"
D = ROOT / "docs" / "part-08"
README = (ROOT / "README.md").read_text(encoding="utf-8-sig")
scenario = json.loads((E / "incident_recovery_scenario.json").read_text(encoding="utf-8-sig"))
local = json.loads((E / "part8_local_summary.json").read_text(encoding="utf-8-sig"))
summary = json.loads((E / "part8_test_summary.json").read_text(encoding="utf-8-sig")) if (E / "part8_test_summary.json").exists() else {}
cloud = json.loads((E / "cloudwatch_runtime.json").read_text(encoding="utf-8-sig")) if (E / "cloudwatch_runtime.json").exists() else {}
teardown = json.loads((E / "cloudwatch_teardown.json").read_text(encoding="utf-8-sig")) if (E / "cloudwatch_teardown.json").exists() else {}
resource_final = json.loads((E / "cloudwatch_resource_final.json").read_text(encoding="utf-8-sig")) if (E / "cloudwatch_resource_final.json").exists() else {}
required = [
    ROOT / "src" / "monitoring" / "incident_ops.py",
    ROOT / "scripts" / "run_part8_local.py",
    ROOT / "scripts" / "run_part8_cloudwatch.py",
    D / "PART_08_MONITORING_INCIDENT_RCA_RECOVERY.md",
    D / "INCIDENT_RCA.md",
    D / "RUNBOOK.md",
    D / "RETRY_CLASSIFICATION_MATRIX.md",
    E / "incident_recovery_scenario.json",
]
round1 = {
    "required_artifacts_exist": all(p.exists() for p in required),
    "technical_data_status_separated": scenario["incident_run"]["technical_status"] == "SUCCEEDED" and scenario["incident_run"]["data_status"] == "FAIL",
    "monitoring_fields_present": all(k in scenario["incident_run"] for k in ["duration_seconds","rows_read","rows_written","rows_rejected","dq_pass_rate","freshness_seconds","retry_count","failure_step","error_type","last_success_run_id"]),
    "null_empty_invalid_metrics_present": all(k in scenario["incident_profile"] for k in ["null_rate","empty_rate","invalid_rate","missing_rate"]),
    "runbook_present": (D / "RUNBOOK.md").exists(),
    "retry_matrix_present": (D / "RETRY_CLASSIFICATION_MATRIX.md").exists(),
    "rca_present": (D / "INCIDENT_RCA.md").exists(),
}
round2 = {
    "local_scenario_passed": local.get("passed") is True,
    "technical_success_but_data_fail": local.get("technical_success_but_data_fail") is True,
    "publication_blocked": local.get("publication_blocked") is True,
    "missing_rate_anomaly_detected": local.get("missing_rate_anomaly_detected") is True,
    "no_retry_for_data_defect": local.get("no_retry_for_data_defect") is True,
    "recovery_published": local.get("recovery_published") is True,
    "post_recovery_reconciliation_passed": local.get("post_recovery_reconciliation_passed") is True,
    "recovery_missing_zero": scenario["recovery_profile"]["missing_amount_count"] == 0,
    "recovery_amount_350": scenario["recovery_profile"]["amount_total"] == "350.00",
}
visuals = [
    ROOT / "docs" / "images" / "09-recovery" / "part8-monitoring-incident-dashboard.png",
    ROOT / "docs" / "images" / "09-recovery" / "part8-incident-rca-recovery.png",
    ROOT / "docs" / "images" / "09-recovery" / "part8-cloudwatch-alarm-recovery.png",
]
text_files = [ROOT / "README.md", D / "PART_08_MONITORING_INCIDENT_RCA_RECOVERY.md", D / "INCIDENT_RCA.md", D / "RUNBOOK.md", D / "RETRY_CLASSIFICATION_MATRIX.md"]
patterns = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"p09-de-rel-\d{12}-ap-southeast-1", re.I),
    re.compile(r"(?i)(aws_secret_access_key|aws_access_key_id|password|secret|token)\s*[:=]\s*[\"'][^\"']{8,}"),
]
secret_hits = []
for path in text_files:
    if not path.exists():
        continue
    text = path.read_text(encoding="utf-8-sig")
    for rx in patterns:
        if rx.search(text):
            secret_hits.append(str(path.relative_to(ROOT)))
round3 = {
    "pytest_final_pass": summary.get("pytest_failures") == 0 and summary.get("pytest_errors") == 0 and summary.get("pytest_tests", 0) >= 13,
    "cloudwatch_runtime_passed": cloud.get("passed") is True,
    "alarm_state_observed": cloud.get("incident_alarm", {}).get("observed") is True,
    "recovery_ok_observed": cloud.get("recovery_alarm", {}).get("observed") is True,
    "cloudwatch_logs_retained": len(cloud.get("log_events", [])) >= 2,
    "teardown_zero": teardown.get("passed") is True and teardown.get("alarms_remaining") == 0 and teardown.get("log_groups_remaining") == 0,
    "live_resources_zero": resource_final.get("passed") is True and resource_final.get("resources_remaining") == 0,
    "visual_evidence_three_png": all(p.exists() and p.stat().st_size > 10000 for p in visuals),
    "readme_embeds_all_visuals": all(p.name in README for p in visuals),
    "readme_part8_closed": "Part 8 | Monitoring, Incident, RCA & Recovery | CLOSED" in README,
    "no_stale_cloudwatch_pending_text": "CLOUDWATCH PROOF PENDING" not in README and "still pending authenticated AWS evidence" not in README,
    "closure_report_closed": (D / "PART_08_CLOSURE_REPORT.md").exists() and "`CLOSED`" in (D / "PART_08_CLOSURE_REPORT.md").read_text(encoding="utf-8-sig"),
    "sensitive_scan_clean": not secret_hits,
}
result = {
    "round1_requirements_structure": round1,
    "round2_runtime_recovery": round2,
    "round3_evidence_security_cloud": round3,
    "secret_hits": secret_hits,
    "round1_passed": all(round1.values()),
    "round2_passed": all(round2.values()),
    "round3_passed": all(round3.values()),
}
result["passed"] = result["round1_passed"] and result["round2_passed"] and result["round3_passed"]
(E / "part8_validation_3round.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 2)
