import json, subprocess, time
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.runtime.aws_config import resolve_project_bucket
PROFILE = 'project06-deployer'
REGION = 'ap-southeast-1'
BUCKET = resolve_project_bucket(ROOT)
DATABASE = 'p09_de_reliability'
ROLE = 'p09-dev-glue-role'
EVID = ROOT / 'evidence' / 'part-03'
EVID.mkdir(parents=True, exist_ok=True)


def aws(*args, check=True):
    cmd = ['aws', *args, '--profile', PROFILE, '--region', REGION, '--output', 'json']
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    if check and p.returncode:
        raise RuntimeError(p.stderr.strip())
    return json.loads(p.stdout) if p.stdout.strip() else {}


def update_and_run(layer):
    name = f'p09-{layer}-crawler'
    targets = {'S3Targets': [{'Path': f's3://{BUCKET}/{layer}/', 'Exclusions': ['**/.keep', '**/_metrics/**']}]}
    aws('glue','update-crawler','--name',name,'--role',ROLE,'--database-name',DATABASE,
        '--targets',json.dumps(targets),'--table-prefix',f'{layer}_')
    aws('glue','start-crawler','--name',name)
    return name

def wait_ready(name):
    history = []
    for _ in range(60):
        crawler = aws('glue','get-crawler','--name',name)['Crawler']
        state = crawler['State']
        history.append({'state': state, 'last_crawl': crawler.get('LastCrawl', {})})
        if state == 'READY' and crawler.get('LastCrawl'):
            return crawler, history
        time.sleep(5)
    raise TimeoutError(name)


results = {}
for layer in ('bronze','silver'):
    name = update_and_run(layer)
    crawler, history = wait_ready(name)
    results[layer] = {'crawler': crawler, 'history': history}

tables = aws('glue','get-tables','--database-name',DATABASE).get('TableList', [])
summary = {
    'tables': sorted(t['Name'] for t in tables),
    'bronze_payments_record_count': next(t for t in tables if t['Name']=='bronze_payments').get('Parameters',{}).get('recordCount'),
    'silver_payments_record_count': next(t for t in tables if t['Name']=='silver_payments').get('Parameters',{}).get('recordCount'),
}
(EVID/'catalog_recrawl.json').write_text(json.dumps({'results':results,'summary':summary}, indent=2, default=str), encoding='utf-8')
print(json.dumps(summary, indent=2))
