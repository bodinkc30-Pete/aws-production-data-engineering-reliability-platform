import json,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; E=ROOT/'evidence'/'part-04'
P='project06-deployer'; R='ap-southeast-1'; W='p09-dev-wg'; D='p09db'
def aws(*a):
 p=subprocess.run(['aws',*a,'--profile',P,'--region',R,'--no-cli-pager'],text=True,capture_output=True)
 if p.returncode: raise RuntimeError(p.stderr); return p.stdout
 return p.stdout
def q(name,sql):
 sid=json.loads(aws('redshift-data','execute-statement','--workgroup-name',W,'--database',D,'--sql',sql,'--statement-name','p09-'+name))['Id']
 for _ in range(120):
  d=json.loads(aws('redshift-data','describe-statement','--id',sid))
  if d['Status'] in {'FINISHED','FAILED','ABORTED'}: break
  time.sleep(1)
 if d['Status']!='FINISHED': raise RuntimeError(d.get('Error'))
 r=json.loads(aws('redshift-data','get-statement-result','--id',sid)); (E/f'{name}.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
 cols=[c['name'] for c in r['ColumnMetadata']]; out=[]
 for rec in r['Records']:
  vals=[]
  for cell in rec: vals.append(None if cell.get('isNull') else next((v for k,v in cell.items() if k.endswith('Value')),None))
  out.append(dict(zip(cols,vals)))
 return out
inv=q('model_inventory',"select table_schema,table_name from information_schema.tables where table_schema in ('staging','core','mart','audit') order by 1,2")
core=['dim_date','dim_product','dim_sku','dim_store','dim_machine','dim_creator','fact_order_item','fact_shop_daily','fact_campaign_daily','fact_vending_sale','fact_vending_event','fact_inventory_movement','fact_creator_payment','dim_customer','dim_account','dim_merchant','dim_financial_product','dim_channel','dim_branch','fact_transaction','fact_card_transaction','fact_payment','fact_settlement','fact_account_balance_daily','fact_deposit_balance','fact_loan','fact_loan_repayment']
rows=q('core_target_counts',' union all '.join([f"select '{x}' object_name,count(*)::bigint row_count from core.{x}" for x in core])+' order by object_name')
expected=23+27+4+3
checks={'warehouse_table_inventory_57':len(inv)==expected,'core_target_27':len(rows)==27,'all_core_targets_nonempty':all(int(r['row_count'])>0 for r in rows)}
report={'checks':checks,'passed':all(checks.values()),'inventory_count':len(inv),'core_counts':rows}; (E/'model_inventory_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2)); raise SystemExit(0 if report['passed'] else 2)
