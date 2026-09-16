from pathlib import Path
import json, re, subprocess, sys, xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'/'part-05'; D=ROOT/'docs'/'part-05'; IMG=ROOT/'docs'/'images'/'06-testing'
OUT=E/'part5_validation_3round.json'
def text(p): return p.read_text(encoding='utf-8-sig')
def js(p): return json.loads(text(p))
def aws_json(args):
    p=subprocess.run(['aws',*args,'--profile','project06-deployer','--output','json'],capture_output=True,text=True)
    if p.returncode: return {}
    return json.loads(p.stdout or '{}')

strategy=text(D/'TEST_STRATEGY.md'); plan=text(D/'TEST_PLAN.md'); scenarios=text(D/'TEST_SCENARIOS.md')
cases=text(D/'TEST_CASES.md'); defect=text(D/'DEFECT_TEMPLATE.md'); uatdoc=text(D/'UAT_CHECKLIST.md')
closure=text(D/'PART_05_CLOSURE_REPORT.md'); readme=text(ROOT/'README.md')
sql=text(ROOT/'sql'/'part-05'/'data_quality_validation.sql')
rules=js(ROOT/'data_contracts'/'part-05'/'dq_rules.json')['rules']
required=[D/'TEST_STRATEGY.md',D/'TEST_PLAN.md',D/'TEST_SCENARIOS.md',D/'TEST_CASES.md',D/'DEFECT_TEMPLATE.md',D/'DEFECT_EXAMPLE_ZERO_TO_NULL.md',D/'UAT_CHECKLIST.md',D/'TEST_SUMMARY.md',D/'PART_05_CLOSURE_REPORT.md',ROOT/'tests'/'part5'/'test_part5_quality.py',ROOT/'src'/'qa'/'dq_engine.py',ROOT/'sql'/'part-05'/'data_quality_validation.sql']
round1={
 'required_artifacts_exist':all(p.exists() for p in required),
 'test_strategy_present':'Test Strategy' in strategy,
 'test_plan_present':'Test Plan' in plan,
 'test_scenarios_present':'Test Scenarios' in scenarios,
 'test_cases_present':'Test Cases' in cases,
 'defect_template_present':'Defect' in defect,
 'uat_checklist_present':'UAT' in uatdoc,
 'dq_rule_catalog_15':len(rules)==15 and len({x['id'] for x in rules})==15,
 'sql_validation_present':all(x in sql.lower() for x in ['required-key completeness','referential integrity','source-to-target reconciliation','publication gate']),
 'pytest_automation_present':'pytest' in text(ROOT/'tests'/'part5'/'test_part5_quality.py'),
 'master_test_types_documented':all(x.lower() in (strategy+plan+scenarios+cases).lower() for x in ['schema','contract','transformation','reconciliation','integration','e2e','negative','regression','uat']),
}
summary=js(E/'test_summary.json'); neg=js(E/'negative_test_report.json'); reg=js(E/'regression_report.json'); uat=js(E/'uat_report.json'); dq=js(E/'dq_report.json')
ts=ET.parse(E/'pytest-junit.xml').getroot().find('testsuite')
round2={
 'pytest_67_pass':int(ts.attrib['tests'])==67 and int(ts.attrib['failures'])==0 and int(ts.attrib['errors'])==0 and int(ts.attrib['skipped'])==0,
 'test_summary_passed':summary.get('passed') is True,
 'golden_contracts_23_pass':dq['summary']['golden_datasets']==23 and dq['summary']['golden_passed']==23,
 'negative_fixture_count_15':neg.get('fixture_count')==15,
 'expected_failures_detected_14':neg.get('expected_failures_detected')==14,
 'valid_optional_case_passed':neg.get('valid_optional_cases_passed')==1,
 'missed_failures_zero':neg.get('missed_failures')==0,
 'negative_report_passed':neg.get('passed') is True,
 'regression_report_passed':reg.get('passed') is True,
 'uat_report_passed':uat.get('passed') is True,
 'source_to_target_reconciled':uat.get('source_to_target_reconciled') is True,
 'publication_gate_published':uat.get('publication_gate_published') is True,
 'sql_evidence_backed':summary.get('sql_validation_evidence_backed') is True,
 'initial_failure_preserved':(E/'pytest_initial_collection_failure.txt').exists() and (E/'pytest_initial_collection_failure.xml').exists(),
}
imgs=[IMG/'part5-quality-test-summary.png',IMG/'part5-negative-test-lab.png',IMG/'part5-defect-regression-proof.png']
workgroups=aws_json(['redshift-serverless','list-workgroups','--region','ap-southeast-1']).get('workgroups',[])
namespaces=aws_json(['redshift-serverless','list-namespaces','--region','ap-southeast-1']).get('namespaces',[])
p09wg=[x for x in workgroups if x.get('workgroupName')=='p09-dev-wg']; p09ns=[x for x in namespaces if x.get('namespaceName')=='p09-dev-ns']
secret_patterns=[r'AKIA[0-9A-Z]{16}',r'ASIA[0-9A-Z]{16}',r'aws_secret_access_key\s*=',r'aws_session_token\s*=']
scan_files=[ROOT/'README.md',*list(D.glob('*.md')),ROOT/'src'/'qa'/'dq_engine.py',ROOT/'tests'/'part5'/'test_part5_quality.py',ROOT/'sql'/'part-05'/'data_quality_validation.sql',ROOT/'scripts'/'run_part5_quality.py',ROOT/'scripts'/'build_part5_summary.py',ROOT/'scripts'/'render_part5_evidence.py']
secret_hits=[]
for p in scan_files:
    s=text(p)
    for pat in secret_patterns:
        if re.search(pat,s,re.I): secret_hits.append({'file':str(p.relative_to(ROOT)),'pattern':pat})
round3={
 'visual_evidence_three_png':all(p.exists() and p.stat().st_size>50000 for p in imgs),
 'readme_embeds_all_visuals':all(p.name in readme for p in imgs),
 'visuals_labeled_as_evidence_summary':'Evidence summary' in text(ROOT/'scripts'/'render_part5_evidence.py'),
 'closure_has_cost_boundary':'Part 5 is local QA automation' in closure,
 'live_part4_redshift_workgroup_absent':len(p09wg)==0,
 'live_part4_redshift_namespace_absent':len(p09ns)==0,
 'sensitive_scan_clean':len(secret_hits)==0,
 'readme_part5_status_valid':(('Part 5 | Data Testing, QA & Data Quality Engineering | ACCEPTANCE CANDIDATE' in readme) or ('Part 5 | Data Testing, QA & Data Quality Engineering | CLOSED' in readme)),
 'initial_failure_not_misrepresented':('failed during collection' in closure.lower() and 'failure is retained' in closure.lower()),
}
result={'round1_requirements_structure':round1,'round2_runtime_data':round2,'round3_evidence_security_cost':round3,'secret_hits':secret_hits}
result['round1_passed']=all(round1.values()); result['round2_passed']=all(round2.values()); result['round3_passed']=all(round3.values())
result['passed']=result['round1_passed'] and result['round2_passed'] and result['round3_passed']
OUT.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
sys.exit(0 if result['passed'] else 1)
