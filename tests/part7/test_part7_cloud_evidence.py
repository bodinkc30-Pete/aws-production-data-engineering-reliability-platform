from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
EVID = ROOT / 'evidence' / 'part-07' / 'part7_cloud_failure_proof.json'

def _cloud():
    return json.loads(EVID.read_text(encoding='utf-8-sig'))

def test_authenticated_aws_cloud_proof_passes():
    cloud = _cloud()
    assert cloud['authenticated'] is True
    assert cloud['cloud_runtime_service_proof'] is True

def test_three_low_cost_aws_failure_probes_observed():
    cloud = _cloud()
    assert len(cloud['probes']) == 3
    assert all(x['expected_failure_observed'] is True for x in cloud['probes'])
    assert {x['name'] for x in cloud['probes']} == {
        's3_missing_object',
        'glue_missing_job_start',
        'redshift_missing_workgroup_query',
    }
def test_cloud_failure_proof_created_no_compute():
    cloud = _cloud()
    assert cloud['compute_resources_created'] == 0
    assert 'no Glue DPU or Redshift Serverless compute' in cloud['cost_boundary']

def test_iam_access_denied_boundary_is_disclosed():
    cloud = _cloud()
    assert cloud['iam_access_denied_incident_mode'] == 'DETERMINISTIC_SIMULATION_ONLY'
    assert cloud['iam_access_denied_safe_cloud_probe'] == 'NOT_FORCED_WITH_CURRENT_BROAD_ROLE'
    assert 'iam_access_denied' in cloud['simulation_boundary']
