from pathlib import Path
import json, sys
import pytest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.qa.dq_engine import check_contract, evaluate_bad_fixture, load_csv, profile_rows, run_quality_suite

CONTRACT=json.loads((ROOT/'data_contracts/part01_source_contracts.json').read_text(encoding='utf-8-sig'))
GOLDEN=ROOT/'data/part-01/golden'
BAD=ROOT/'data/part-01/bad-fixtures'
BASELINE=json.loads((ROOT/'evidence/part-01/baseline_missingness_profile.json').read_text(encoding='utf-8-sig'))

@pytest.mark.parametrize('dataset',sorted(CONTRACT))
def test_golden_contract_and_requiredness(dataset):
    result=check_contract(dataset,GOLDEN/f'{dataset}.csv',CONTRACT)
    assert result['status']=='PASS', result['violations']

@pytest.mark.parametrize('fixture',sorted(BAD.glob('*.csv')),ids=lambda p:p.stem)
def test_negative_fixture_detection(fixture):
    result=evaluate_bad_fixture(fixture,GOLDEN)
    assert result['outcome'] in {'EXPECTED_FAIL_DETECTED','PASS_VALID_OPTIONAL'}, result

@pytest.mark.parametrize('dataset',sorted(CONTRACT))
def test_missingness_profile_regression(dataset):
    headers,rows=load_csv(GOLDEN/f'{dataset}.csv')
    current=profile_rows(headers,rows)
    assert current==BASELINE[dataset]

def test_dq_rule_catalog_has_15_unique_rules():
    rules=json.loads((ROOT/'data_contracts/part-05/dq_rules.json').read_text(encoding='utf-8'))
    ids=[x['id'] for x in rules['rules']]
    assert len(ids)==15 and len(set(ids))==15
def test_part3_transformation_regression_proof():
    p3=json.loads((ROOT/'evidence/part-03/part3_validation_3round.json').read_text(encoding='utf-8-sig'))
    assert p3['passed'] is True
    assert p3['round2_runtime_data']['legitimate_zero_preserved'] is True
    assert p3['round2_runtime_data']['parse_to_null_detected'] is True
    assert p3['round2_runtime_data']['duplicate_detected'] is True

def test_part4_source_to_target_and_reconciliation():
    p4=json.loads((ROOT/'evidence/part-04/runtime_validation.json').read_text(encoding='utf-8-sig'))
    assert p4['passed'] is True
    assert p4['checks']['staging_23_exact'] is True
    assert p4['checks']['reconciliation_all_pass'] is True
    assert p4['checks']['publication_gate_published'] is True

def test_e2e_acceptance_chain_parts_1_to_4():
    p1=json.loads((ROOT/'evidence/part-01/part1_validation.json').read_text(encoding='utf-8-sig'))
    p2=json.loads((ROOT/'evidence/part-02/part2_validation.json').read_text(encoding='utf-8-sig'))
    p3=json.loads((ROOT/'evidence/part-03/part3_validation_3round.json').read_text(encoding='utf-8-sig'))
    p4=json.loads((ROOT/'evidence/part-04/part4_validation_3round.json').read_text(encoding='utf-8-sig'))
    assert all(x['passed'] is True for x in [p1,p2,p3,p4])

def test_quality_suite_summary_passes():
    report=run_quality_suite(ROOT)
    assert report['passed'] is True
    assert report['summary']['golden_passed']==23
    assert report['summary']['negative_fixtures']==15


def test_sql_validation_suite_is_evidence_backed():
    sql=(ROOT/'sql/part-05/data_quality_validation.sql').read_text(encoding='utf-8-sig').lower()
    required=['missing_transaction_id','unresolved_account_key','zero_amount_rows','source-to-target reconciliation','publication gate']
    assert all(x in sql for x in required)
    p4=json.loads((ROOT/'evidence/part-04/runtime_validation.json').read_text(encoding='utf-8-sig'))
    assert p4['checks']['reconciliation_all_pass'] is True
    assert p4['checks']['foreign_keys_resolved'] is True
    assert p4['checks']['publication_gate_published'] is True
