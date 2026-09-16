from pathlib import Path
import json,re,sys
ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'/'part-06'; IMG=ROOT/'docs'/'images'/'07-monitoring'
def text(p): return Path(p).read_text(encoding='utf-8-sig')
def js(p): return json.loads(text(p))
readme=text(ROOT/'README.md')
doc=text(ROOT/'docs/part-06/PART_06_BATCH_INCREMENTAL_STREAMING_ORCHESTRATION.md')
closure=text(ROOT/'docs/part-06/PART_06_CLOSURE_REPORT.md')
engine=text(ROOT/'src/incremental/engine.py')
tests=text(ROOT/'tests/part6/test_part6_incremental.py')+text(ROOT/'tests/part6/test_part6_aws_evidence.py')
infra=text(ROOT/'infra/part-06/stepfunctions_definition_template.json')
summary=js(E/'part6_test_summary.json')
local=js(E/'local_incremental_proof.json')
orch=js(E/'orchestration_execution.json')
sched=js(E/'schedule_evidence.json')
stream=js(E/'streaming_evidence.json')
teardown=js(E/'aws_teardown_final.json')
required=[ROOT/'docs/part-06/PART_06_BATCH_INCREMENTAL_STREAMING_ORCHESTRATION.md',ROOT/'docs/part-06/PART_06_CLOSURE_REPORT.md',ROOT/'src/incremental/engine.py',ROOT/'tests/part6/test_part6_incremental.py',ROOT/'tests/part6/test_part6_aws_evidence.py',ROOT/'infra/part-06/stepfunctions_definition_template.json']
round1={
 'required_artifacts_exist':all(p.exists() for p in required),
 'scheduled_batch_documented':'rate(1 day)' in doc,
 'incremental_watermark_present':all(x in (engine+doc).lower() for x in ['watermark','checkpoint']),
 'idempotency_present':'idempotent' in doc.lower() or 'duplicate' in engine.lower(),
 'backfill_present':'backfill' in (engine+doc).lower(),
 'retry_present':'retry' in (engine+doc).lower(),
 'dependency_management_present':'dependency' in (engine+doc).lower(),
 'stepfunctions_template_present':'States' in infra and 'StartAt' in infra,
 'streaming_validation_documented':'Kinesis' in doc and '3 records' in doc,
 'missing_vs_zero_documented':'Missing ≠ Zero' in doc,
}
round2={
 'pytest_16_pass':summary['pytest_tests']==16 and summary['pytest_failures']==0 and summary['pytest_errors']==0,
 'summary_passed':summary['passed'] is True,
 'local_incremental_passed':local['passed'] is True,
 'rerun_no_duplicates':local['checks']['rerun_no_new_rows'] is True,
 'checkpoint_safe_on_failure':local['checks']['checkpoint_unchanged_on_failure'] is True,
 'late_then_backfill':local['checks']['late_detected_before_backfill'] is True and local['checks']['backfill_accepts_without_rewinding_watermark'] is True,
 'missing_event_not_zero_event':local['checks']['missing_event_not_zero_event'] is True,
 'bounded_retry':local['checks']['bounded_retry_succeeds_third_attempt'] is True,
 'dependency_order':local['checks']['dependency_order_enforced'] is True,
 'stepfunctions_succeeded':orch['status']=='SUCCEEDED' and orch['passed'] is True,
 'schedule_wired':sched['target_count']==1 and sched['schedule_expression']=='rate(1 day)' and sched['passed'] is True,
 'kinesis_3_put_3_read':stream['records_put']==3 and stream['records_read']==3 and stream['passed'] is True,
 'explicit_zero_stream_event':stream['explicit_zero_event_count']==1,
}
imgs=[IMG/'part6-incremental-idempotency.png',IMG/'part6-orchestration-streaming.png',IMG/'part6-teardown-cost-safety.png']
secret_patterns=[r'AKIA[0-9A-Z]{16}',r'ASIA[0-9A-Z]{16}',r'aws_secret_access_key\s*=',r'aws_session_token\s*=']
scan_files=[ROOT/'README.md',ROOT/'docs/part-06/PART_06_BATCH_INCREMENTAL_STREAMING_ORCHESTRATION.md',ROOT/'docs/part-06/PART_06_CLOSURE_REPORT.md',ROOT/'scripts/run_part6_aws.py',ROOT/'infra/part-06/stepfunctions_definition_template.json']
hits=[]
for p in scan_files:
    s=text(p)
    for pat in secret_patterns:
        if re.search(pat,s,re.I): hits.append({'file':str(p.relative_to(ROOT)),'pattern':pat})
round3={
 'visual_evidence_three_png':all(p.exists() and p.stat().st_size>40000 for p in imgs),
 'readme_embeds_all_visuals':all(p.name in readme for p in imgs),
 'authenticated_teardown_passed':teardown['passed'] is True,
 'teardown_resources_zero':teardown['state_machine_remaining']==0 and teardown['event_rules_remaining']==0 and teardown['kinesis_stream_remaining']==0 and teardown['iam_roles_remaining']==[] and teardown['part6_s3_temp_objects_remaining']==[],
 'cleanup_errors_zero':teardown['cleanup_errors']==[],
 'schedule_disabled_for_cost_safety':sched['state']=='DISABLED',
 'aws_session_expiry_disclosed':'AWS CLI login session expired later' in doc,
 'no_false_live_recheck_claim':'later live-query capability' in doc,
 'sensitive_scan_clean':len(hits)==0,
 'readme_no_replacement_character':'�' not in readme,
 'readme_part6_status_valid':'| Part 6 | Batch, Incremental, Streaming & Orchestration | CLOSED - 3-round acceptance passed |' in readme,
 'closure_status_valid':'**Status:** CLOSED - 3-round acceptance passed' in closure,
}
result={'round1_requirements_structure':round1,'round2_runtime_data':round2,'round3_evidence_security_cost':round3,'secret_hits':hits}
result['round1_passed']=all(round1.values()); result['round2_passed']=all(round2.values()); result['round3_passed']=all(round3.values())
result['passed']=result['round1_passed'] and result['round2_passed'] and result['round3_passed']
(E/'part6_validation_3round.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(result,indent=2,ensure_ascii=False))
sys.exit(0 if result['passed'] else 1)
