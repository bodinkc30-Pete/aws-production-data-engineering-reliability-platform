from pathlib import Path
import base64, json, subprocess, tempfile, time, sys
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.runtime.aws_config import resolve_project_bucket
E=ROOT/'evidence'/'part-06'; E.mkdir(parents=True,exist_ok=True)
PROFILE='project06-deployer'; REGION='ap-southeast-1'
BUCKET=resolve_project_bucket(ROOT)
SF_ROLE='p09-part6-sfn-role'; EB_ROLE='p09-part6-events-role'
SM_NAME='p09-part6-orchestrator'; RULE_NAME='p09-part6-daily-batch'; STREAM='p09-part6-stream'
RUN_ID='p09-part6-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
created={'sf_role':False,'eb_role':False,'sm_arn':None,'rule':False,'stream':False,'s3_keys':[]}

def run(args, check=True):
    p=subprocess.run(args,capture_output=True,text=True)
    if check and p.returncode:
        raise RuntimeError(f"command failed: {' '.join(args)}\n{p.stderr}")
    return p

def awsj(service_args, check=True):
    p=run(['aws',*service_args,'--profile',PROFILE,'--output','json'],check=check)
    return json.loads(p.stdout or '{}') if p.returncode==0 else {'error':p.stderr,'returncode':p.returncode}

def save(name,obj):
    (E/name).write_text(json.dumps(obj,indent=2),encoding='utf-8')

def wait_until(fn, predicate, timeout=90, interval=2):
    deadline=time.time()+timeout; last=None
    while time.time()<deadline:
        last=fn()
        if predicate(last): return last
        time.sleep(interval)
    raise TimeoutError(f'timeout, last={last}')

def main():
    identity=awsj(['sts','get-caller-identity'])
    account=identity['Account']
    base=f'raw/part6_incremental/run_id={RUN_ID}'
    local_files=['batch_01.jsonl','batch_02.jsonl','late_batch.jsonl']
    s3_heads=[]
    for name in local_files:
        key=f'{base}/{name}'
        awsj(['s3api','put-object','--bucket',BUCKET,'--key',key,'--body',str(ROOT/'data'/'part-06'/name),'--metadata',f'part=6,run_id={RUN_ID}','--region',REGION])
        created['s3_keys'].append(key)
        h=awsj(['s3api','head-object','--bucket',BUCKET,'--key',key,'--region',REGION])
        s3_heads.append({'key':key,'size':h.get('ContentLength'),'metadata':h.get('Metadata',{})})
    wm_key=f'gold/part6_control/run_id={RUN_ID}/watermark_final.json'
    awsj(['s3api','put-object','--bucket',BUCKET,'--key',wm_key,'--body',str(E/'watermark_final.json'),'--metadata',f'part=6,run_id={RUN_ID}','--region',REGION])
    created['s3_keys'].append(wm_key)
    h=awsj(['s3api','head-object','--bucket',BUCKET,'--key',wm_key,'--region',REGION])
    s3_heads.append({'key':wm_key,'size':h.get('ContentLength'),'metadata':h.get('Metadata',{})})
    save('s3_incremental_source_evidence.json',{'run_id':RUN_ID,'bucket':'REDACTED_PROJECT_BUCKET','objects':s3_heads,'passed':len(s3_heads)==4})
    dependency_key=f'{base}/batch_01.jsonl'

    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        sf_trust=ROOT/'infra'/'part-06'/'stepfunctions_trust_policy.json'
        eb_trust=ROOT/'infra'/'part-06'/'eventbridge_trust_policy.json'
        sf_role=awsj(['iam','create-role','--role-name',SF_ROLE,'--assume-role-policy-document',f'file://{sf_trust}','--description','P09 Part 6 temporary Step Functions role'])['Role']
        created['sf_role']=True
        sf_role_arn=sf_role['Arn']
        sf_policy={'Version':'2012-10-17','Statement':[{'Effect':'Allow','Action':['s3:GetObject'],'Resource':f'arn:aws:s3:::{BUCKET}/{dependency_key}'}]}
        sf_policy_path=td/'sf_policy.json'; sf_policy_path.write_text(json.dumps(sf_policy),encoding='utf-8')
        awsj(['iam','put-role-policy','--role-name',SF_ROLE,'--policy-name','p09-part6-s3-head','--policy-document',f'file://{sf_policy_path}'])
        time.sleep(8)

        template=json.loads((ROOT/'infra'/'part-06'/'stepfunctions_definition_template.json').read_text(encoding='utf-8-sig'))
        dep=template['States']['DependencyCheck']['Parameters']; dep['Bucket']=BUCKET; dep['Key']=dependency_key
        definition_path=td/'definition.json'; definition_path.write_text(json.dumps(template),encoding='utf-8')
        sm=awsj(['stepfunctions','create-state-machine','--name',SM_NAME,'--definition',f'file://{definition_path}','--role-arn',sf_role_arn,'--type','STANDARD','--region',REGION])
        sm_arn=sm['stateMachineArn']; created['sm_arn']=sm_arn
        execution_name='evidence-'+datetime.now(timezone.utc).strftime('%H%M%S')
        ex=awsj(['stepfunctions','start-execution','--state-machine-arn',sm_arn,'--name',execution_name,'--input','{"trigger":"manual_evidence"}','--region',REGION])
        ex_arn=ex['executionArn']
        final=wait_until(lambda: awsj(['stepfunctions','describe-execution','--execution-arn',ex_arn,'--region',REGION]),lambda x:x.get('status') in {'SUCCEEDED','FAILED','TIMED_OUT','ABORTED'},timeout=60,interval=2)
        save('orchestration_execution.json',{'state_machine':SM_NAME,'execution_name':execution_name,'status':final.get('status'),'input':json.loads(final.get('input','{}')),'output':json.loads(final.get('output','{}')) if final.get('output') else None,'passed':final.get('status')=='SUCCEEDED'})

        eb_role=awsj(['iam','create-role','--role-name',EB_ROLE,'--assume-role-policy-document',f'file://{eb_trust}','--description','P09 Part 6 temporary EventBridge role'])['Role']
        created['eb_role']=True; eb_role_arn=eb_role['Arn']
        eb_policy={'Version':'2012-10-17','Statement':[{'Effect':'Allow','Action':['states:StartExecution'],'Resource':sm_arn}]}
        eb_policy_path=td/'eb_policy.json'; eb_policy_path.write_text(json.dumps(eb_policy),encoding='utf-8')
        awsj(['iam','put-role-policy','--role-name',EB_ROLE,'--policy-name','p09-part6-start-execution','--policy-document',f'file://{eb_policy_path}'])
        time.sleep(6)
        rule=awsj(['events','put-rule','--name',RULE_NAME,'--schedule-expression','rate(1 day)','--state','DISABLED','--description','P09 Part 6 daily batch schedule - disabled after evidence','--region',REGION])
        created['rule']=True
        targets=[{'Id':'p09-part6-target','Arn':sm_arn,'RoleArn':eb_role_arn,'Input':'{"trigger":"scheduled_batch"}'}]
        targets_path=td/'targets.json'; targets_path.write_text(json.dumps(targets),encoding='utf-8')
        awsj(['events','put-targets','--rule',RULE_NAME,'--targets',f'file://{targets_path}','--region',REGION])
        rule_desc=awsj(['events','describe-rule','--name',RULE_NAME,'--region',REGION])
        target_desc=awsj(['events','list-targets-by-rule','--rule',RULE_NAME,'--region',REGION])
        save('schedule_evidence.json',{'name':RULE_NAME,'schedule_expression':rule_desc.get('ScheduleExpression'),'state':rule_desc.get('State'),'target_count':len(target_desc.get('Targets',[])),'target_state_machine':SM_NAME,'manual_execution_used_for_deterministic_evidence':True,'passed':rule_desc.get('ScheduleExpression')=='rate(1 day)' and len(target_desc.get('Targets',[]))==1})

        awsj(['kinesis','create-stream','--stream-name',STREAM,'--stream-mode-details','StreamMode=ON_DEMAND','--region',REGION])
        created['stream']=True
        stream=wait_until(lambda: awsj(['kinesis','describe-stream-summary','--stream-name',STREAM,'--region',REGION]),lambda x:x.get('StreamDescriptionSummary',{}).get('StreamStatus')=='ACTIVE',timeout=90,interval=3)
        payloads=[
            {'event_id':'KS001','window_id':'W_STREAM','event_count':1,'amount':10.0},
            {'event_id':'KS002','window_id':'W_STREAM_ZERO','event_count':0,'amount':0.0},
            {'event_id':'KS003','window_id':'W_STREAM','event_count':1,'amount':20.0},
        ]
        put_results=[]
        for i,payload in enumerate(payloads,1):
            pf=td/f'kinesis_{i}.json'; pf.write_text(json.dumps(payload),encoding='utf-8')
            r=awsj(['kinesis','put-record','--stream-name',STREAM,'--partition-key','p09-part6','--data',f'fileb://{pf}','--cli-binary-format','raw-in-base64-out','--region',REGION])
            put_results.append({'sequence_number_present':bool(r.get('SequenceNumber')),'shard_id':r.get('ShardId')})
        shards=awsj(['kinesis','list-shards','--stream-name',STREAM,'--region',REGION]).get('Shards',[])
        decoded=[]
        for shard in shards:
            it=awsj(['kinesis','get-shard-iterator','--stream-name',STREAM,'--shard-id',shard['ShardId'],'--shard-iterator-type','TRIM_HORIZON','--region',REGION]).get('ShardIterator')
            for _ in range(8):
                got=awsj(['kinesis','get-records','--shard-iterator',it,'--limit','20','--region',REGION])
                it=got.get('NextShardIterator',it)
                for rec in got.get('Records',[]):
                    try: decoded.append(json.loads(base64.b64decode(rec['Data']).decode('utf-8')))
                    except Exception: pass
                if len(decoded)>=len(payloads): break
                time.sleep(1)
            if len(decoded)>=len(payloads): break
        ids={x.get('event_id') for x in decoded}; zero=[x for x in decoded if x.get('event_count')==0]
        save('streaming_evidence.json',{'stream':STREAM,'mode':stream.get('StreamDescriptionSummary',{}).get('StreamModeDetails',{}).get('StreamMode'),'records_put':len(payloads),'put_acknowledged':sum(x['sequence_number_present'] for x in put_results),'records_read':len(decoded),'event_ids':sorted(x for x in ids if x),'explicit_zero_event_count':len(zero),'decoded_events':decoded,'passed':len(ids.intersection({'KS001','KS002','KS003'}))==3 and len(zero)>=1})
        save('part6_aws_runtime_summary.json',{'run_id':RUN_ID,'s3_incremental_objects':4,'orchestration_succeeded':final.get('status')=='SUCCEEDED','schedule_configured':rule_desc.get('ScheduleExpression')=='rate(1 day)','schedule_state_during_evidence':rule_desc.get('State'),'stream_records_validated':len(ids.intersection({'KS001','KS002','KS003'}))==3,'passed':final.get('status')=='SUCCEEDED' and len(ids.intersection({'KS001','KS002','KS003'}))==3})
        print(json.dumps({'orchestration':final.get('status'),'schedule':rule_desc.get('State'),'stream_records':len(decoded)},indent=2))

def cleanup():
    errors=[]
    try:
        if created.get('rule'):
            run(['aws','events','remove-targets','--rule',RULE_NAME,'--ids','p09-part6-target','--region',REGION,'--profile',PROFILE],check=False)
            run(['aws','events','delete-rule','--name',RULE_NAME,'--region',REGION,'--profile',PROFILE],check=False)
    except Exception as e: errors.append('eventbridge:'+str(e))
    try:
        if created.get('sm_arn'):
            run(['aws','stepfunctions','delete-state-machine','--state-machine-arn',created['sm_arn'],'--region',REGION,'--profile',PROFILE],check=False)
    except Exception as e: errors.append('stepfunctions:'+str(e))
    try:
        if created.get('stream'):
            run(['aws','kinesis','delete-stream','--stream-name',STREAM,'--enforce-consumer-deletion','--region',REGION,'--profile',PROFILE],check=False)
    except Exception as e: errors.append('kinesis:'+str(e))
    for role,policy,flag in [(EB_ROLE,'p09-part6-start-execution','eb_role'),(SF_ROLE,'p09-part6-s3-head','sf_role')]:
        try:
            if created.get(flag):
                run(['aws','iam','delete-role-policy','--role-name',role,'--policy-name',policy,'--profile',PROFILE],check=False)
                run(['aws','iam','delete-role','--role-name',role,'--profile',PROFILE],check=False)
        except Exception as e: errors.append(role+':'+str(e))
    for key in created.get('s3_keys',[]):
        try: run(['aws','s3api','delete-object','--bucket',BUCKET,'--key',key,'--region',REGION,'--profile',PROFILE],check=False)
        except Exception as e: errors.append('s3:'+key+':'+str(e))
    # wait briefly for asynchronous stream/state-machine deletion
    for _ in range(20):
        streams=awsj(['kinesis','list-streams','--region',REGION],check=False).get('StreamNames',[])
        sms=awsj(['stepfunctions','list-state-machines','--region',REGION],check=False).get('stateMachines',[])
        if STREAM not in streams and not any(x.get('name')==SM_NAME for x in sms): break
        time.sleep(2)
    streams=awsj(['kinesis','list-streams','--region',REGION],check=False).get('StreamNames',[])
    sms=awsj(['stepfunctions','list-state-machines','--region',REGION],check=False).get('stateMachines',[])
    rules=awsj(['events','list-rules','--name-prefix',RULE_NAME,'--region',REGION],check=False).get('Rules',[])
    roles=[]
    for role in [SF_ROLE,EB_ROLE]:
        p=run(['aws','iam','get-role','--role-name',role,'--profile',PROFILE,'--output','json'],check=False)
        if p.returncode==0: roles.append(role)
    remaining_objects=[]
    for key in created.get('s3_keys',[]):
        p=run(['aws','s3api','head-object','--bucket',BUCKET,'--key',key,'--region',REGION,'--profile',PROFILE],check=False)
        if p.returncode==0: remaining_objects.append(key)
    final={'state_machine_remaining':sum(x.get('name')==SM_NAME for x in sms),'event_rules_remaining':len(rules),'kinesis_stream_remaining':int(STREAM in streams),'iam_roles_remaining':roles,'part6_s3_temp_objects_remaining':remaining_objects,'cleanup_errors':errors}
    final['passed']=not any([final['state_machine_remaining'],final['event_rules_remaining'],final['kinesis_stream_remaining'],final['iam_roles_remaining'],final['part6_s3_temp_objects_remaining'],errors])
    save('aws_teardown_final.json',final)
    return final

if __name__=='__main__':
    main_error=None
    try:
        main()
    except Exception as e:
        main_error=str(e)
        save('aws_runtime_error.json',{'error':main_error})
        print('PART6_AWS_RUNTIME_ERROR',main_error,file=sys.stderr)
    finally:
        final=cleanup()
        print('TEARDOWN',json.dumps(final,indent=2))
    sys.exit(0 if main_error is None and final.get('passed') else 1)
