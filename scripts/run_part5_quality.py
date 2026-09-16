from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.qa.dq_engine import run_quality_suite

E=ROOT/'evidence'/'part-05'; E.mkdir(parents=True,exist_ok=True)
report=run_quality_suite(ROOT)
(E/'dq_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
neg=report['negative_fixtures']
negative={
    'fixture_count':len(neg),
    'expected_failures_detected':sum(x['outcome']=='EXPECTED_FAIL_DETECTED' for x in neg),
    'valid_optional_cases_passed':sum(x['outcome']=='PASS_VALID_OPTIONAL' for x in neg),
    'missed_failures':sum(x['outcome']=='MISSED_FAILURE' for x in neg),
    'cases':neg,
}
negative['passed']=negative['missed_failures']==0 and negative['expected_failures_detected']==14 and negative['valid_optional_cases_passed']==1
(E/'negative_test_report.json').write_text(json.dumps(negative,indent=2),encoding='utf-8')

p3=json.loads((ROOT/'evidence/part-03/part3_validation_3round.json').read_text(encoding='utf-8-sig'))
p4=json.loads((ROOT/'evidence/part-04/runtime_validation.json').read_text(encoding='utf-8-sig'))
regression={
    'legitimate_zero_preserved':p3['round2_runtime_data']['legitimate_zero_preserved'],
    'parse_to_null_detected':p3['round2_runtime_data']['parse_to_null_detected'],
    'duplicate_detected':p3['round2_runtime_data']['duplicate_detected'],
    'catalog_exact_12_tables':p3['round2_runtime_data']['final_catalog_exact_12_tables'],
    'warehouse_23_source_counts_exact':p4['checks']['staging_23_exact'],
    'warehouse_reconciliation_pass':p4['checks']['reconciliation_all_pass'],
    'warehouse_publication_gate':p4['checks']['publication_gate_published'],
    'branch_truth_preserved':p4['checks']['branch_truth_preserved'],
}
regression['passed']=all(regression.values())
(E/'regression_report.json').write_text(json.dumps(regression,indent=2),encoding='utf-8')
uat={
    'synthetic_data_only':True,
    'all_23_golden_contracts_pass':report['summary']['golden_passed']==23,
    'negative_behaviour_verified':report['summary']['expected_negative_behaviour_verified'],
    'source_to_target_reconciled':p4['checks']['reconciliation_all_pass'],
    'business_outputs_present':p4['checks']['business_outputs_present'],
    'publication_gate_published':p4['checks']['publication_gate_published'],
    'no_redshift_runtime_left':json.loads((ROOT/'evidence/part-04/teardown_final.json').read_text(encoding='utf-8-sig'))['passed'],
}
uat['passed']=all(uat.values())
(E/'uat_report.json').write_text(json.dumps(uat,indent=2),encoding='utf-8')
print(json.dumps({'dq_passed':report['passed'],'negative':negative['passed'],'regression':regression['passed'],'uat':uat['passed']},indent=2))
raise SystemExit(0 if all([report['passed'],negative['passed'],regression['passed'],uat['passed']]) else 1)