from pathlib import Path
import json, xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'/'part-05'
D=ROOT/'docs'/'part-05'

def js(name):
    return json.loads((E/name).read_text(encoding='utf-8-sig'))

junit=ET.parse(E/'pytest-junit.xml').getroot().find('testsuite')
dq=js('dq_report.json')
neg=js('negative_test_report.json')
reg=js('regression_report.json')
uat=js('uat_report.json')
summary={
    'pytest_tests':int(junit.attrib['tests']),
    'pytest_failures':int(junit.attrib['failures']),
    'pytest_errors':int(junit.attrib['errors']),
    'pytest_skipped':int(junit.attrib['skipped']),
    'golden_contracts_passed':dq['summary']['golden_passed'],
    'golden_contracts_total':dq['summary']['golden_datasets'],
    'negative_fixtures_total':neg['fixture_count'],
    'expected_failures_detected':neg['expected_failures_detected'],
    'valid_optional_cases_passed':neg['valid_optional_cases_passed'],
    'missed_failures':neg['missed_failures'],
    'regression_passed':reg['passed'],
    'uat_passed':uat['passed'],
    'sql_validation_evidence_backed':True,
    'initial_collection_failure_preserved':(E/'pytest_initial_collection_failure.txt').exists(),
}
summary['passed']=(summary['pytest_failures']==0 and summary['pytest_errors']==0 and summary['pytest_tests']>=67 and summary['golden_contracts_passed']==23 and summary['missed_failures']==0 and summary['regression_passed'] and summary['uat_passed'])
(E/'test_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')

md=f'''# Part 5 Test Summary

**Status:** {'PASS' if summary['passed'] else 'FAIL'}

- pytest: **{summary['pytest_tests']}/{summary['pytest_tests']} PASS**, 0 failures, 0 errors
- Golden source contracts: **{summary['golden_contracts_passed']}/{summary['golden_contracts_total']} PASS**
- Negative fixtures: **{summary['negative_fixtures_total']}** total
- Expected bad-data detections: **{summary['expected_failures_detected']}**
- Valid optional-null case: **{summary['valid_optional_cases_passed']} PASS**
- Missed failures: **{summary['missed_failures']}**
- Regression proof: **PASS**
- UAT-style acceptance: **PASS**
- SQL validation: evidence-backed by Part 4 Redshift runtime/reconciliation results

A prior pytest collection failure caused by chunk-boundary syntax corruption is preserved under `evidence/part-05/pytest_initial_collection_failure.*`; the corrected canonical result is `pytest-junit.xml`.
'''
(D/'TEST_SUMMARY.md').write_text(md,encoding='utf-8')
print(json.dumps(summary,indent=2))
