from pathlib import Path
import json, re, subprocess, sys
ROOT=Path(r"D:\Neo-Workspace\01-Active-Projects\PROJECT-09-AWS-PRODUCTION-DATA-ENGINEERING-RELIABILITY-PLATFORM")
E=ROOT/'evidence'/'part-04'
IMG=ROOT/'docs'/'images'/'05-warehouse'
OUT=E/'part4_validation_3round.json'
def text(p): return p.read_text(encoding='utf-8-sig')
def js(p): return json.loads(text(p))
def aws_json(args):
    p=subprocess.run(['aws',*args,'--profile','project06-deployer','--output','json'],capture_output=True,text=True)
    if p.returncode: raise RuntimeError(p.stderr.strip())
    return json.loads(p.stdout or '[]')

ddl=text(ROOT/'sql/part-04/00_schema_and_tables.sql')
copy=text(ROOT/'sql/part-04/01_copy_staging.sql')
transform=text(ROOT/'sql/part-04/02_transform_core_and_marts.sql')
queries=text(ROOT/'sql/part-04/03_validation_and_business_queries.sql')
model=text(ROOT/'docs/part-04/MODELING_DECISIONS.md')
erd=text(ROOT/'docs/part-04/ERD.md')
readme=text(ROOT/'README.md')
closure=text(ROOT/'docs/part-04/PART_04_CLOSURE_REPORT.md')
target_core=['dim_date','dim_product','dim_sku','dim_store','dim_machine','dim_creator','fact_order_item','fact_shop_daily','fact_campaign_daily','fact_vending_sale','fact_vending_event','fact_inventory_movement','fact_creator_payment','dim_customer','dim_account','dim_merchant','dim_financial_product','dim_channel','dim_branch','fact_transaction','fact_card_transaction','fact_payment','fact_settlement','fact_account_balance_daily','fact_deposit_balance','fact_loan','fact_loan_repayment']
required_files=[ROOT/'docs/part-04/ERD.md',ROOT/'docs/part-04/MODELING_DECISIONS.md',ROOT/'docs/part-04/PART_04_CLOSURE_REPORT.md',ROOT/'sql/part-04/00_schema_and_tables.sql',ROOT/'sql/part-04/01_copy_staging.sql',ROOT/'sql/part-04/02_transform_core_and_marts.sql',ROOT/'sql/part-04/03_validation_and_business_queries.sql']
round1={
 'required_artifacts_exist': all(p.exists() for p in required_files),
 'staging_tables_23': len(re.findall(r'CREATE TABLE IF NOT EXISTS staging\.',ddl,re.I))==23,
 'copy_statements_23': len(re.findall(r'\bCOPY\s+staging\.',copy,re.I))==23,
 'exact_s3_object_loading': len(re.findall(r"s3://[^']+\.csv'",copy,re.I))==23,
 'all_master_core_targets_present': all(re.search(rf'\b{re.escape(n)}\b',ddl,re.I) for n in target_core),
 'staging_core_marts_audit_schemas': all(x in ddl.lower() for x in ['create schema if not exists staging','create schema if not exists core','create schema if not exists mart','create schema if not exists audit']),
 'business_marts_present': all(x in transform for x in ['mart.daily_commerce','mart.vending_daily','mart.financial_daily','mart.creator_payment_summary']),
 'audit_control_publication_gate': all(x in (ddl+transform).lower() for x in ['reconciliation','publication_gate']),
 'erd_present': 'erDiagram' in erd and 'DIM_DATE' in erd and 'FACT_TRANSACTION' in erd and 'FACT_VENDING_SALE' in erd,
 'truth_model_limits_documented': all(x in model for x in ['SOURCE_NOT_PROVIDED_NO_BRANCH_INVENTED','SNAPSHOT_DERIVED_NOT_TRUE_MOVEMENT']),
 'try_cast_present': 'TRY_CAST' in transform.upper(),
 'query_examples_present': len(queries.strip())>100,
}
runtime=js(E/'runtime_validation.json')
inv=js(E/'model_inventory_validation.json')
ddl_sum=js(E/'ddl_batch_summary.json'); copy_sum=js(E/'copy_batch_summary.json'); tr_sum=js(E/'transform_batch_summary.json')
baseline=js(E/'expected_baseline.json'); objmap=js(E/'golden_s3_object_map.json')
round2={
 'runtime_validation_passed': runtime.get('passed') is True,
 'model_inventory_validation_passed': inv.get('passed') is True and inv.get('inventory_count')==57,
 'core_targets_27_nonempty': inv.get('checks',{}).get('core_target_27') is True and inv.get('checks',{}).get('all_core_targets_nonempty') is True,
 'ddl_batches_all_finished': ddl_sum.get('chunks')==6 and all(x=='FINISHED' for x in ddl_sum.get('statuses',[])),
 'copy_batches_all_finished': copy_sum.get('chunks')==4 and all(x=='FINISHED' for x in copy_sum.get('statuses',[])),
 'transform_batches_all_finished': tr_sum.get('chunks')==6 and all(x=='FINISHED' for x in tr_sum.get('statuses',[])),
 'baseline_23_sources': baseline.get('source_count')==23,
 'golden_object_map_23_unique': len(objmap)==23 and len(set(objmap.values()))==23,
 'staging_counts_exact': runtime.get('checks',{}).get('staging_23_exact') is True,
 'reconciliation_all_pass': runtime.get('checks',{}).get('reconciliation_all_pass') is True,
 'publication_gate_published': runtime.get('checks',{}).get('publication_gate_published') is True,
 'foreign_keys_resolved': runtime.get('checks',{}).get('foreign_keys_resolved') is True,
 'business_outputs_present': runtime.get('checks',{}).get('business_outputs_present') is True,
 'branch_truth_preserved': runtime.get('checks',{}).get('branch_truth_preserved') is True,
}
teardown=js(E/'teardown_final.json')
imgs=[IMG/'part4-redshift-runtime-evidence.png',IMG/'part4-reconciliation-publication.png',IMG/'part4-warehouse-erd.png']
workgroups=aws_json(['redshift-serverless','list-workgroups','--region','ap-southeast-1']).get('workgroups',[])
namespaces=aws_json(['redshift-serverless','list-namespaces','--region','ap-southeast-1']).get('namespaces',[])
p09_wg=[x for x in workgroups if x.get('workgroupName')=='p09-dev-wg']
p09_ns=[x for x in namespaces if x.get('namespaceName')=='p09-dev-ns']
role=subprocess.run(['aws','iam','get-role','--role-name','p09-dev-redshift-role','--profile','project06-deployer','--output','json'],capture_output=True,text=True)
secret_patterns=[r'AKIA[0-9A-Z]{16}',r'ASIA[0-9A-Z]{16}',r'aws_secret_access_key\s*=',r'aws_session_token\s*=']
scan_files=[ROOT/'README.md',ROOT/'docs/part-04/PART_04_CLOSURE_REPORT.md',*list((ROOT/'sql/part-04').glob('*.sql'))]
secret_hits=[]
for p in scan_files:
    s=text(p)
    for pat in secret_patterns:
        if re.search(pat,s,re.I): secret_hits.append({'file':str(p.relative_to(ROOT)),'pattern':pat})
round3={
 'visual_evidence_three_png': all(p.exists() and p.stat().st_size>50000 for p in imgs),
 'readme_embeds_all_visuals': all(p.name in readme for p in imgs),
 'closure_report_closed': 'Status:** CLOSED' in closure,
 'teardown_record_passed': teardown.get('passed') is True and teardown.get('redshift_runtime_resources_remaining')==0,
 'live_project_workgroups_zero': len(p09_wg)==0,
 'live_project_namespaces_zero': len(p09_ns)==0,
 'live_temporary_role_absent': role.returncode!=0,
 'sensitive_scan_clean': len(secret_hits)==0,
 'cost_guardrails_documented': all(x in closure for x in ['4 RPU','1 RPU-hour','publiclyAccessible=false']),
 'visuals_labeled_as_evidence_summaries': 'not fabricated console screenshots' in closure,
}
result={'round1_requirements_structure':round1,'round2_runtime_data':round2,'round3_evidence_security_cost':round3,'secret_hits':secret_hits}
result['round1_passed']=all(round1.values())
result['round2_passed']=all(round2.values())
result['round3_passed']=all(round3.values())
result['passed']=result['round1_passed'] and result['round2_passed'] and result['round3_passed']
OUT.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
sys.exit(0 if result['passed'] else 1)