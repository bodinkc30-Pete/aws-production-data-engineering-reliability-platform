from __future__ import annotations
from pathlib import Path
import json, re, subprocess, sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.runtime.aws_config import resolve_project_bucket
PROFILE = 'project06-deployer'
REGION = 'ap-southeast-1'
EVID = ROOT / 'evidence' / 'part-07'
EVID.mkdir(parents=True, exist_ok=True)

def run(*args):
    return subprocess.run(
        ['aws', *args, '--profile', PROFILE, '--region', REGION, '--no-cli-pager'],
        capture_output=True, text=True
    )

def error_code(text):
    patterns = [
        r'\(([^)]+)\) when calling',
        r'An error occurred \(([^)]+)\)',
        r'\b(EntityNotFoundException|ResourceNotFoundException|ValidationException|NotFound|404)\b',
    ]
    for pat in patterns:
        m = re.search(pat, text or '', re.I)
        if m:
            return m.group(1)
    return 'UNKNOWN'
def probe(name, cmd, expected_codes):
    p = run(*cmd)
    text = (p.stderr or '') + '\n' + (p.stdout or '')
    code = error_code(text)
    return {
        'name': name,
        'returncode': p.returncode,
        'error_code': code,
        'expected_failure_observed': (
            p.returncode != 0 and any(
                x.lower() in code.lower() or x.lower() in text.lower()
                for x in expected_codes
            )
        ),
    }

def main():
    sts = run('sts', 'get-caller-identity', '--output', 'json')
    if sts.returncode != 0:
        raise SystemExit('AWS authentication failed before cloud proof')
    bucket = resolve_project_bucket(ROOT)
    probes = [
        probe('s3_missing_object', ['s3api','head-object','--bucket',bucket,'--key','part-07/failure-lab/definitely-missing.csv'], ['404','Not Found']),
        probe('glue_missing_job_start', ['glue','start-job-run','--job-name','p09-part7-does-not-exist'], ['EntityNotFoundException']),
        probe('redshift_missing_workgroup_query', ['redshift-data','execute-statement','--workgroup-name','p09-part7-does-not-exist','--database','p09db','--sql','select 1'], ['ResourceNotFoundException','ValidationException']),
    ]
    report = {
        'authenticated': True,
        'principal': 'ASSUMED_ROLE_REDACTED',
        'region': REGION,
        'probes': probes,
        'cloud_runtime_service_proof': all(x['expected_failure_observed'] for x in probes),
        'compute_resources_created': 0,
        'cost_boundary': 'Authenticated AWS control-plane failures only; no Glue DPU or Redshift Serverless compute created solely to fail.',
        'iam_access_denied_incident_mode': 'DETERMINISTIC_SIMULATION_ONLY',
        'iam_access_denied_safe_cloud_probe': 'NOT_FORCED_WITH_CURRENT_BROAD_ROLE',
        'simulation_boundary': [
            'api_timeout_5xx',
            'db_unavailable',
            'spark_skew_oom',
            'iam_access_denied',
        ],
    }
    (EVID/'part7_cloud_failure_proof.json').write_text(
        json.dumps(report, indent=2), encoding='utf-8'
    )
    print(json.dumps(report, indent=2))
    return 0 if report['cloud_runtime_service_proof'] else 2

if __name__ == '__main__':
    raise SystemExit(main())
