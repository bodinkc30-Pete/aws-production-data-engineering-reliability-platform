from pathlib import Path
import json, xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'/'part-06'
local=json.loads((E/'local_incremental_proof.json').read_text(encoding='utf-8-sig'))
aws=json.loads((E/'part6_aws_runtime_summary.json').read_text(encoding='utf-8-sig'))
orch=json.loads((E/'orchestration_execution.json').read_text(encoding='utf-8-sig'))
sched=json.loads((E/'schedule_evidence.json').read_text(encoding='utf-8-sig'))
stream=json.loads((E/'streaming_evidence.json').read_text(encoding='utf-8-sig'))
teardown=json.loads((E/'aws_teardown_final.json').read_text(encoding='utf-8-sig'))
root=ET.parse(E/'pytest-junit.xml').getroot()
suite=root.find('testsuite') if root.tag=='testsuites' else root
summary={
 'pytest_tests':int(suite.attrib.get('tests',0)),
 'pytest_failures':int(suite.attrib.get('failures',0)),
 'pytest_errors':int(suite.attrib.get('errors',0)),
 'local_incremental_passed':local['passed'],
 'orchestration_succeeded':orch['status']=='SUCCEEDED',
 'scheduled_batch_configured':sched['target_count']==1 and sched['schedule_expression']=='rate(1 day)',
 'schedule_disabled_for_cost_safety':sched['state']=='DISABLED',
 'stream_records_put':stream['records_put'],
 'stream_records_read':stream['records_read'],
 'explicit_zero_event_count':stream['explicit_zero_event_count'],
 'aws_runtime_passed':aws['passed'],
 'teardown_passed':teardown['passed'],
 'resources_remaining':teardown['state_machine_remaining']+teardown['event_rules_remaining']+teardown['kinesis_stream_remaining']+len(teardown['iam_roles_remaining'])+len(teardown['part6_s3_temp_objects_remaining']),
 'watermark_rerun_idempotent':local['checks']['rerun_no_new_rows'],
 'checkpoint_safe_on_failure':local['checks']['checkpoint_unchanged_on_failure'],
 'late_record_detected':local['checks']['late_detected_before_backfill'],
 'backfill_safe':local['checks']['backfill_accepts_without_rewinding_watermark'],
 'missing_event_not_zero_event':local['checks']['missing_event_not_zero_event'],
 'retry_bounded':local['checks']['bounded_retry_succeeds_third_attempt'],
 'dependency_order_enforced':local['checks']['dependency_order_enforced'],
}
summary['passed']=summary['pytest_tests']==16 and summary['pytest_failures']==0 and summary['pytest_errors']==0 and all(v for k,v in summary.items() if isinstance(v,bool)) and summary['stream_records_put']==3 and summary['stream_records_read']==3 and summary['resources_remaining']==0
(E/'part6_test_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
raise SystemExit(0 if summary['passed'] else 1)
