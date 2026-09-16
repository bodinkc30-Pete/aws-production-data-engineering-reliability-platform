from __future__ import annotations
import argparse,json,subprocess,time,uuid
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.runtime.aws_config import resolve_project_bucket
EVID=ROOT/'evidence'/'part-04'; EVID.mkdir(parents=True,exist_ok=True)
PROFILE='project06-deployer'; REGION='ap-southeast-1'; WG='p09-dev-wg'; DB='p09db'
PHASE_FILES={'ddl':'00_schema_and_tables.sql','copy':'01_copy_staging.sql','transform':'02_transform_core_and_marts.sql'}

def aws(*args,check=True):
 p=subprocess.run(['aws',*args,'--profile',PROFILE,'--region',REGION,'--no-cli-pager'],text=True,capture_output=True)
 if check and p.returncode: raise RuntimeError(p.stderr.strip() or p.stdout.strip())
 return p

def split_sql(text):
 return [s.strip()+';' for s in text.split(';') if s.strip()]

def blocks_for(phase,text):
 if phase=='copy':
  blocks=[]
  for block in text.split('\n\n'):
   ss=split_sql(block)
   if ss: blocks.append(ss)
  return blocks
 ss=split_sql(text)
 return [[s] for s in ss]

def chunk_blocks(blocks,max_statements=12):
 out=[]; cur=[]
 for b in blocks:
  if cur and len(cur)+len(b)>max_statements: out.append(cur); cur=[]
  cur.extend(b)
 if cur: out.append(cur)
 return out

def run_batch(sqls,name):
 token=uuid.uuid4().hex
 payload={'Sqls':sqls,'Database':DB,'WorkgroupName':WG,'StatementName':name,'ClientToken':token,'ExecutionMode':'TRANSACTION','ResultFormat':'JSON'}
 payload_path=EVID/f'{name}_payload.json'; payload_path.write_text(json.dumps(payload,indent=2),encoding='utf-8')
 p=aws('redshift-data','batch-execute-statement','--cli-input-json',f'file://{payload_path}')
 sid=json.loads(p.stdout)['Id']
 for _ in range(180):
  d=json.loads(aws('redshift-data','describe-statement','--id',sid).stdout)
  if d['Status'] in {'FINISHED','FAILED','ABORTED'}: break
  time.sleep(2)
 else: raise TimeoutError(name)
 (EVID/f'{name}_describe.json').write_text(json.dumps(d,indent=2),encoding='utf-8')
 print(name,d['Status'],d.get('Duration'),d.get('Error',''))
 if d['Status']!='FINISHED':
  for sub in d.get('SubStatements',[]): print('SUB',sub.get('Status'),sub.get('Error',''),sub.get('QueryString','')[:180])
  raise SystemExit(2)
 return d

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--phase',choices=PHASE_FILES,required=True); ap.add_argument('--run-id',default='p09-part4-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())); a=ap.parse_args()
 text=(ROOT/'sql'/'part-04'/PHASE_FILES[a.phase]).read_text(encoding='utf-8-sig').replace('{RUN_ID}',a.run_id)
 if 'REDACTED_PROJECT_BUCKET' in text:
  text=text.replace('REDACTED_PROJECT_BUCKET',resolve_project_bucket(ROOT))
 chunks=chunk_blocks(blocks_for(a.phase,text))
 print('phase',a.phase,'chunks',len(chunks),'statements',sum(map(len,chunks)))
 results=[]
 for i,sqls in enumerate(chunks,1): results.append(run_batch(sqls,f'p09-part4-{a.phase}-{i:02d}'))
 (EVID/f'{a.phase}_batch_summary.json').write_text(json.dumps({'phase':a.phase,'run_id':a.run_id,'chunks':len(chunks),'statuses':[x['Status'] for x in results]},indent=2),encoding='utf-8')
 print('PHASE_OK',a.phase,a.run_id)
if __name__=='__main__': main()
