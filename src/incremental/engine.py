from __future__ import annotations
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import json


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace('Z','+00:00'))


def initial_state():
    return {'watermark': None, 'processed_ids': []}


def load_jsonl(path: Path):
    rows=[]
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if line.strip(): rows.append(json.loads(line))
    return rows


def process_batch(records, state, allow_backfill=False):
    next_state=deepcopy(state)
    processed=set(next_state.get('processed_ids',[]))
    watermark=parse_ts(next_state['watermark']) if next_state.get('watermark') else None
    accepted=[]; duplicates=[]; late=[]
    for row in records:
        event_id=row['event_id']; event_ts=parse_ts(row['event_ts'])
        if event_id in processed:
            duplicates.append(row); continue
        is_late=watermark is not None and event_ts <= watermark
        if is_late and not allow_backfill:
            late.append(row); continue
        accepted.append({**row,'processing_mode':'BACKFILL' if is_late else 'INCREMENTAL'})
        processed.add(event_id)
        if watermark is None or event_ts > watermark:
            watermark=event_ts
    next_state['processed_ids']=sorted(processed)
    next_state['watermark']=watermark.isoformat() if watermark else None
    return {'accepted':accepted,'duplicates':duplicates,'late':late,'state':next_state}


def run_with_checkpoint(records, state, fail_before_checkpoint=False, allow_backfill=False):
    result=process_batch(records,state,allow_backfill=allow_backfill)
    if fail_before_checkpoint:
        return {'status':'FAILED_BEFORE_CHECKPOINT','state':deepcopy(state),'result':result}
    return {'status':'COMMITTED','state':result['state'],'result':result}


def window_event_status(records, window_id):
    matches=[r for r in records if r.get('window_id')==window_id]
    if not matches:
        return 'MISSING_EVENT'
    total=sum(int(r.get('event_count',0)) for r in matches)
    return 'ZERO_EVENT' if total==0 else 'OBSERVED_EVENT'


def retry_transient(operation, max_attempts=3):
    attempts=0
    while True:
        attempts += 1
        try:
            return {'value':operation(), 'attempts':attempts, 'status':'SUCCESS'}
        except (TimeoutError, ConnectionError):
            if attempts >= max_attempts:
                raise


def dependencies_satisfied(step, completed, dependencies):
    return all(dep in completed for dep in dependencies.get(step,[]))
