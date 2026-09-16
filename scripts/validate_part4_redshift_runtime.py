from __future__ import annotations
import json,subprocess,time,decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; E=ROOT/'evidence'/'part-04'
PROFILE='project06-deployer'; REGION='ap-southeast-1'; WG='p09-dev-wg'; DB='p09db'; RUN_ID='p09-part4-20260911'
def aws(*args):
 p=subprocess.run(['aws',*args,'--profile',PROFILE,'--region',REGION,'--no-cli-pager'],text=True,capture_output=True)
 if p.returncode: raise RuntimeError(p.stderr.strip() or p.stdout.strip())
 return p.stdout
def query(name,sql):
 sid=json.loads(aws('redshift-data','execute-statement','--workgroup-name',WG,'--database',DB,'--sql',sql,'--statement-name',f'p09-part4-{name}'))['Id']
 for _ in range(120):
  d=json.loads(aws('redshift-data','describe-statement','--id',sid))
  if d['Status'] in {'FINISHED','FAILED','ABORTED'}: break
  time.sleep(1)
 (E/f'query_{name}_describe.json').write_text(json.dumps(d,indent=2),encoding='utf-8')
 if d['Status']!='FINISHED': raise RuntimeError(f'{name}: {d.get("Error")}')
 r=json.loads(aws('redshift-data','get-statement-result','--id',sid))
 (E/f'query_{name}_result.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
 cols=[c['name'] for c in r['ColumnMetadata']]
 rows=[]
 for rec in r['Records']:
  vals=[]
  for cell in rec:
   if cell.get('isNull'): vals.append(None)
   else: vals.append(next((v for k,v in cell.items() if k.endswith('Value')),None))
  rows.append(dict(zip(cols,vals)))
 return rows
base=json.loads((E/'expected_baseline.json').read_text())
sources=list(base['source_row_counts'])
q=' union all '.join([f"select '{s}' source_name,count(*)::bigint row_count from staging.{s}" for s in sources])+' order by source_name'
staging=query('staging_counts',q)
totals=query('core_totals',"select (select coalesce(sum(gross_amount),0) from core.fact_order_item) orders_gross,(select coalesce(sum(amount),0) from core.fact_payment) payments_amount,(select coalesce(sum(amount),0) from core.fact_transaction) transactions_amount,(select coalesce(sum(settlement_amount),0) from core.fact_settlement) settlements_amount,(select coalesce(sum(amount),0) from core.fact_vending_sale) vending_amount")
recon=query('reconciliation',f"select check_name,source_value,target_value,difference_value,status from audit.ctl_reconciliation where run_id='{RUN_ID}' order by check_name")
gate=query('publication_gate',f"select layer_name,dq_status,reconciliation_status,publication_status,reason from audit.ctl_publication_gate where run_id='{RUN_ID}'")
fk=query('fk_nulls',"select (select count(*) from core.fact_order_item where product_key is null)::bigint order_product_null,(select count(*) from core.fact_vending_sale where machine_key is null or product_key is null)::bigint vending_fk_null,(select count(*) from core.fact_transaction where account_key is null or merchant_key is null)::bigint transaction_fk_null,(select count(*) from core.fact_loan where customer_key is null or financial_product_key is null)::bigint loan_fk_null")
marts=query('mart_counts',"select (select count(*) from mart.daily_commerce)::bigint daily_commerce,(select count(*) from mart.vending_daily)::bigint vending_daily,(select count(*) from mart.financial_daily)::bigint financial_daily,(select count(*) from mart.creator_payment_summary)::bigint creator_payment_summary")
branch=query('branch_truth',"select branch_code,value_status,source_status from core.dim_branch")
business=query('business_outputs',"select 'commerce' mart,date_key::varchar k,orders::varchar m1,gross_revenue::varchar m2 from mart.daily_commerce union all select 'vending',date_key::varchar,sales_count::varchar,sales_amount::varchar from mart.vending_daily union all select 'financial',date_key::varchar,transaction_count::varchar,transaction_amount::varchar from mart.financial_daily order by 1,2")
actual={r['source_name']:int(r['row_count']) for r in staging}
expected=base['source_row_counts']
checks={
 'staging_23_exact': actual==expected,
 'orders_total_300': decimal.Decimal(str(totals[0]['orders_gross']))==decimal.Decimal('300.00'),
 'payments_total_300': decimal.Decimal(str(totals[0]['payments_amount']))==decimal.Decimal('300.00'),
 'transactions_total_300': decimal.Decimal(str(totals[0]['transactions_amount']))==decimal.Decimal('300.00'),
 'settlements_total_300': decimal.Decimal(str(totals[0]['settlements_amount']))==decimal.Decimal('300.00'),
 'vending_total_300': decimal.Decimal(str(totals[0]['vending_amount']))==decimal.Decimal('300.00'),
 'reconciliation_all_pass': len(recon)>=3 and all(r['status']=='PASS' and decimal.Decimal(str(r['difference_value']))==0 for r in recon),
 'publication_gate_published': len(gate)==1 and gate[0]['publication_status']=='PUBLISHED' and gate[0]['reconciliation_status']=='PASS',
 'foreign_keys_resolved': all(int(v)==0 for v in fk[0].values()),
 'all_marts_nonempty': all(int(v)>0 for v in marts[0].values()),
 'branch_truth_preserved': branch==[{'branch_code':'N/A','value_status':'NOT_APPLICABLE','source_status':'SOURCE_NOT_PROVIDED_NO_BRANCH_INVENTED'}],
 'business_outputs_present': len(business)>0,
}
report={'checks':checks,'passed':all(checks.values()),'staging_counts':staging,'totals':totals,'reconciliation':recon,'publication_gate':gate,'fk_nulls':fk,'mart_counts':marts,'branch_truth':branch,'business_outputs':business}
(E/'runtime_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2)); raise SystemExit(0 if report['passed'] else 2)
