from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.incremental.engine import initial_state, load_jsonl, process_batch, run_with_checkpoint, window_event_status, retry_transient, dependencies_satisfied
D=ROOT/'data'/'part-06'
B1=load_jsonl(D/'batch_01.jsonl'); B2=load_jsonl(D/'batch_02.jsonl'); LATE=load_jsonl(D/'late_batch.jsonl')

def test_first_batch_advances_watermark():
    r=run_with_checkpoint(B1,initial_state())
    assert r['status']=='COMMITTED' and len(r['result']['accepted'])==3
    assert r['state']['watermark'].startswith('2026-09-01T12:00:00')

def test_rerun_is_idempotent():
    s=run_with_checkpoint(B1,initial_state())['state']
    r=run_with_checkpoint(B1,s)
    assert len(r['result']['accepted'])==0 and len(r['result']['duplicates'])==3

def test_second_batch_only_loads_new_record():
    s=run_with_checkpoint(B1,initial_state())['state']
    r=run_with_checkpoint(B2,s)
    assert len(r['result']['accepted'])==1 and len(r['result']['duplicates'])==1

def test_checkpoint_not_advanced_on_failure():
    s=run_with_checkpoint(B1,initial_state())['state']
    f=run_with_checkpoint(LATE,s,fail_before_checkpoint=True)
    assert f['status']=='FAILED_BEFORE_CHECKPOINT' and f['state']==s

def test_late_record_detected_before_backfill():
    s=run_with_checkpoint(B1,initial_state())['state']
    r=process_batch(LATE,s,allow_backfill=False)
    assert len(r['late'])==1 and len(r['accepted'])==0

def test_backfill_accepts_late_record_without_rewinding_watermark():
    s=run_with_checkpoint(B1,initial_state())['state']
    r=run_with_checkpoint(LATE,s,allow_backfill=True)
    assert r['result']['accepted'][0]['processing_mode']=='BACKFILL'
    assert r['state']['watermark']==s['watermark']

def test_zero_event_is_not_missing_event():
    assert window_event_status(B1,'W_ZERO')=='ZERO_EVENT'
    assert window_event_status(B1,'W_MISSING')=='MISSING_EVENT'
    assert window_event_status(B1,'W_OBSERVED')=='OBSERVED_EVENT'

def test_retry_is_bounded_and_recovers():
    state={'n':0}
    def op():
        state['n']+=1
        if state['n']<3: raise TimeoutError('transient')
        return 'ok'
    r=retry_transient(op,max_attempts=3)
    assert r['status']=='SUCCESS' and r['attempts']==3 and r['value']=='ok'

def test_retry_raises_after_max_attempts():
    def op(): raise ConnectionError('still down')
    try:
        retry_transient(op,max_attempts=2)
    except ConnectionError:
        pass
    else:
        raise AssertionError('expected ConnectionError')

def test_dependency_management_blocks_early_step():
    deps={'incremental':['extract'],'reconcile':['incremental'],'publish':['reconcile']}
    assert dependencies_satisfied('incremental',['extract'],deps)
    assert not dependencies_satisfied('reconcile',['extract'],deps)
    assert dependencies_satisfied('publish',['extract','incremental','reconcile'],deps)
