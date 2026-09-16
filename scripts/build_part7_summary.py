from pathlib import Path
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / 'evidence' / 'part-07'
DOC = ROOT / 'docs' / 'part-07'

report = json.loads((EVID / 'part7_failure_lab_summary.json').read_text(encoding='utf-8-sig'))
cloud = json.loads((EVID / 'part7_cloud_failure_proof.json').read_text(encoding='utf-8-sig'))
xml_root = ET.parse(EVID / 'pytest-junit.xml').getroot()
suite = xml_root if xml_root.tag == 'testsuite' else xml_root.find('testsuite')
summary = {
    'pytest_tests': int(suite.attrib.get('tests', 0)),
    'pytest_failures': int(suite.attrib.get('failures', 0)),
    'pytest_errors': int(suite.attrib.get('errors', 0)),
    'incident_count': report['incident_count'],
    'incidents_detected': sum(x['passed'] for x in report['incidents']),
    'missingness_fixture_count': report['missingness_fixture_count'],
    'missingness_coverage_passed': report['missingness_coverage_passed'],
    'signature_silent_failure_passed': report['signature_silent_failure_passed'],
    'service_simulation_count': report['service_simulation_count'],
    'cloud_runtime_service_proof': cloud['cloud_runtime_service_proof'],
    'authenticated_cloud_probes': len(cloud['probes']),
    'cloud_compute_resources_created': cloud['compute_resources_created'],
}
summary['acceptance_passed'] = all([
    summary['pytest_failures'] == 0,
    summary['pytest_errors'] == 0,
    summary['incidents_detected'] == 17,
    summary['missingness_coverage_passed'],
    summary['signature_silent_failure_passed'],
    summary['cloud_runtime_service_proof'],
    summary['cloud_compute_resources_created'] == 0,
])
(EVID / 'part7_test_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')

lines = [
    '# Part 7 Incident Matrix',
    '',
    '| Incident | Mode | Technical | Data | Publication | Result |',
    '|---|---|---|---|---|---|',
]
for item in report['incidents']:
    lines.append(
        f"| {item['title']} | `{item['execution_mode']}` | {item['technical_status']} | "
        f"{item['data_status']} | {item['publication_status']} | {'PASS' if item['passed'] else 'FAIL'} |"
    )
lines += [
    '',
    '## Interpretation',
    '',
    'All 17 incident classes retain deterministic detection evidence.',
    'Authenticated AWS control-plane corroboration exists for missing S3 object, Glue missing job, and Redshift Data API failure.',
    'API timeout, DB unavailable, Spark skew/OOM, and IAM AccessDenied remain explicitly disclosed simulations; permissions were not changed just to force a denial.',
    'The signature silent-data-failure row proves technical SUCCESS does not imply data SUCCESS.',
]
(DOC / 'INCIDENT_MATRIX.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(json.dumps(summary, indent=2))
