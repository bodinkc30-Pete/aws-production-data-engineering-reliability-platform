from pathlib import Path
import json, re

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'evidence' / 'part-07'
D = ROOT / 'docs' / 'part-07'
README = (ROOT / 'README.md').read_text(encoding='utf-8-sig')
report = json.loads((E / 'part7_failure_lab_summary.json').read_text(encoding='utf-8-sig'))
test_summary = json.loads((E / 'part7_test_summary.json').read_text(encoding='utf-8-sig'))
cloud = json.loads((E / 'part7_cloud_failure_proof.json').read_text(encoding='utf-8-sig'))
resource_final = json.loads((E / 'part7_cloud_resource_final.json').read_text(encoding='utf-8-sig'))
resource_final = json.loads((E / 'part7_cloud_resource_final.json').read_text(encoding='utf-8-sig'))

required = [
    ROOT / 'src' / 'reliability' / 'failure_lab.py',
    ROOT / 'scripts' / 'run_part7_failure_lab.py',
    ROOT / 'scripts' / 'run_part7_cloud_proof.py',
    ROOT / 'tests' / 'part7' / 'test_part7_failure_lab.py',
    ROOT / 'tests' / 'part7' / 'test_part7_cloud_evidence.py',
    D / 'PART_07_PIPELINE_RELIABILITY_FAILURE_LAB.md',
    D / 'INCIDENT_MATRIX.md',
    D / 'PART_07_CLOSURE_REPORT.md',
    E / 'pytest-junit.xml',
    E / 'part7_failure_lab_summary.json',
    E / 'part7_cloud_failure_proof.json',
    E / 'part7_cloud_resource_final.json',
    E / 'part7_test_summary.json',
]
round1 = {
    'required_artifacts_exist': all(p.exists() for p in required),
    'incident_classes_17': report.get('incident_count') == 17,
    'incident_logs_17': len(list((E / 'incidents').glob('*.json'))) == 17,
    'missingness_cases_15': report.get('missingness_fixture_count') == 15,
    'incident_matrix_present': (D / 'INCIDENT_MATRIX.md').exists(),
    'signature_case_documented': all(
        x in (D / 'PART_07_PIPELINE_RELIABILITY_FAILURE_LAB.md').read_text(encoding='utf-8-sig')
        for x in ['technical execution = SUCCEEDED', 'DQ status = FAIL', 'Gold publication = BLOCKED']
    ),
}

round2 = {
    'pytest_11_pass': test_summary.get('pytest_tests') == 11 and test_summary.get('pytest_failures') == 0 and test_summary.get('pytest_errors') == 0,
    'all_incidents_detected': report.get('all_incidents_detected') is True,
    'missingness_coverage_passed': report.get('missingness_coverage_passed') is True,
    'signature_silent_failure_passed': report.get('signature_silent_failure_passed') is True,
    'service_simulation_count_6': report.get('service_simulation_count') == 6,
    'service_simulations_disclosed': all(
        x.get('details', {}).get('simulation_disclosure') is True
        for x in report.get('incidents', [])
        if x.get('execution_mode') == 'DETERMINISTIC_SERVICE_SIMULATION'
    ),
    'optional_null_not_false_positive': any(
        x.get('fixture', '').startswith('06_') and x.get('outcome') == 'PASS_VALID_OPTIONAL'
        for x in report.get('missingness_coverage', [])
    ),
}
visuals = [
    ROOT / 'docs' / 'images' / '08-incidents' / 'part7-failure-coverage.png',
    ROOT / 'docs' / 'images' / '08-incidents' / 'part7-silent-failure-signature.png',
    ROOT / 'docs' / 'images' / '08-incidents' / 'part7-incident-matrix.png',
    ROOT / 'docs' / 'images' / '08-incidents' / 'part7-authenticated-aws-failure-proof.png',
]
cloud_probe_names = {x.get('name') for x in cloud.get('probes', [])}
expected_cloud_probes = {
    's3_missing_object',
    'glue_missing_job_start',
    'redshift_missing_workgroup_query',
}

text_files = [
    ROOT / 'README.md',
    D / 'PART_07_PIPELINE_RELIABILITY_FAILURE_LAB.md',
    D / 'PART_07_CLOSURE_REPORT.md',
    D / 'INCIDENT_MATRIX.md',
]
secret_hits = []
patterns = [
    re.compile(r'AKIA[0-9A-Z]{16}'),
    re.compile(r'p09-de-rel-\d{12}-ap-southeast-1', re.I),
    re.compile(r'(?i)(aws_secret_access_key|aws_access_key_id|password|secret|token)\s*[:=]\s*[\"\'][^\"\']{8,}'),
]
for path in text_files:
    text = path.read_text(encoding='utf-8-sig')
    for rx in patterns:
        if rx.search(text):
            secret_hits.append(str(path.relative_to(ROOT)))
round3 = {
    'visual_evidence_four_png': all(p.exists() and p.stat().st_size > 10000 for p in visuals),
    'readme_embeds_all_visuals': all(p.name in README for p in visuals),
    'readme_part7_closed': '| Part 7 | Pipeline Reliability & Failure Lab | CLOSED - 3-round acceptance passed |' in README,
    'no_stale_cloud_pending_text': 'CLOUD PROOF PENDING' not in README and 'AWS CLI session is expired' not in (D / 'PART_07_PIPELINE_RELIABILITY_FAILURE_LAB.md').read_text(encoding='utf-8-sig'),
    'simulation_not_misrepresented': 'deterministic simulations' in README and 'IAM AccessDenied' in README,
    'authenticated_cloud_proof': cloud.get('authenticated') is True and cloud.get('cloud_runtime_service_proof') is True,
    'cloud_probes_3_of_3': cloud_probe_names == expected_cloud_probes and all(x.get('expected_failure_observed') is True for x in cloud.get('probes', [])),
    'zero_compute_created_to_fail': cloud.get('compute_resources_created') == 0,
    'live_part7_resources_zero': resource_final.get('passed') is True and resource_final.get('resources_remaining') == 0,
    'live_part7_resources_zero': resource_final.get('passed') is True and resource_final.get('resources_remaining') == 0,
    'iam_denial_not_forced': cloud.get('iam_access_denied_safe_cloud_probe') == 'NOT_FORCED_WITH_CURRENT_BROAD_ROLE',
    'sensitive_scan_clean': not secret_hits,
    'closure_report_closed': (D / 'PART_07_CLOSURE_REPORT.md').read_text(encoding='utf-8-sig').startswith('# Part 7 Closure Report — CLOSED'),
}

result = {
    'round1_requirements_structure': round1,
    'round2_runtime_failure_behavior': round2,
    'round3_evidence_security_cloud': round3,
    'secret_hits': secret_hits,
    'round1_passed': all(round1.values()),
    'round2_passed': all(round2.values()),
    'round3_passed': all(round3.values()),
}
result['passed'] = result['round1_passed'] and result['round2_passed'] and result['round3_passed']
(E / 'part7_validation_3round.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
raise SystemExit(0 if result['passed'] else 2)
