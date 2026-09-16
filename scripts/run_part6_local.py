from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.incremental.engine import initial_state, load_jsonl, process_batch, run_with_checkpoint, window_event_status, retry_transient, dependencies_satisfied

D=ROOT/'data'/'part-06'; E=ROOT/'evidence'/'part-06'; E.mkdir(parents=True,exist_ok=True)
b1=load_jsonl(D/'batch_01.jsonl'); b2=load_jsonl(D/'batch_02.jsonl'); late=load_jsonl(D/'late_batch.jsonl')
state0=initial_state()
r1=run_with_checkpoint(b1,state0)
state1=r1['state']
rerun=run_with_checkpoint(b1,state1)
r2=run_with_checkpoint(b2,state1)
state2=r2['state']
failed=run_with_checkpoint(late,state2,fail_before_checkpoint=True)
late_detect=process_batch(late,state2,allow_backfill=False)
backfill=run_with_checkpoint(late,state2,allow_backfill=True)

attempt={'n':0}
def flaky():
    attempt['n']+=1
    if attempt['n']<3: raise TimeoutError('synthetic transient')
    return 'ok'
retry=retry_transient(flaky,max_attempts=3)
deps={'incremental':['extract'],'reconcile':['incremental'],'publish':['reconcile']}
completed=['extract','incremental','reconcile']
proof={
 'batch1':{'accepted':len(r1['result']['accepted']),'duplicates':len(r1['result']['duplicates']),'late':len(r1['result']['late']),'watermark':state1['watermark']},
 'rerun':{'accepted':len(rerun['result']['accepted']),'duplicates':len(rerun['result']['duplicates']),'watermark':rerun['state']['watermark']},
 'batch2':{'accepted':len(r2['result']['accepted']),'duplicates':len(r2['result']['duplicates']),'watermark':state2['watermark']},
 'failed_before_checkpoint':{'status':failed['status'],'checkpoint_unchanged':failed['state']==state2},
 'late_detection':{'late_count':len(late_detect['late']),'accepted':len(late_detect['accepted'])},
 'backfill':{'status':backfill['status'],'accepted':len(backfill['result']['accepted']),'mode':backfill['result']['accepted'][0]['processing_mode'],'watermark_not_rewound':backfill['state']['watermark']==state2['watermark']},
 'event_semantics':{'zero_window':window_event_status(b1,'W_ZERO'),'missing_window':window_event_status(b1,'W_MISSING'),'observed_window':window_event_status(b1,'W_OBSERVED')},
 'retry':retry,
 'dependencies':{'publish_ready':dependencies_satisfied('publish',completed,deps),'reconcile_without_incremental':dependencies_satisfied('reconcile',['extract'],deps)},
}
checks={
 'batch1_three_accepted':proof['batch1']['accepted']==3,
 'rerun_no_new_rows':proof['rerun']['accepted']==0 and proof['rerun']['duplicates']==3,
 'batch2_one_new_one_duplicate':proof['batch2']['accepted']==1 and proof['batch2']['duplicates']==1,
 'checkpoint_unchanged_on_failure':proof['failed_before_checkpoint']['checkpoint_unchanged'],
 'late_detected_before_backfill':proof['late_detection']=={'late_count':1,'accepted':0},
 'backfill_accepts_without_rewinding_watermark':proof['backfill']['accepted']==1 and proof['backfill']['watermark_not_rewound'],
 'missing_event_not_zero_event':proof['event_semantics']['zero_window']=='ZERO_EVENT' and proof['event_semantics']['missing_window']=='MISSING_EVENT',
 'bounded_retry_succeeds_third_attempt':proof['retry']['attempts']==3,
 'dependency_order_enforced':proof['dependencies']['publish_ready'] and not proof['dependencies']['reconcile_without_incremental'],
}
proof['checks']=checks; proof['passed']=all(checks.values())
(E/'local_incremental_proof.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
(E/'watermark_final.json').write_text(json.dumps(backfill['state'],indent=2),encoding='utf-8')
print(json.dumps(proof,indent=2))
raise SystemExit(0 if proof['passed'] else 1)
