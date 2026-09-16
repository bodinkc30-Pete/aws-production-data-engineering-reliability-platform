from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.orchestration.policy import (
    TaskPolicy,
    downstream_status,
    missed_schedules,
    pool_waves,
    simulate_task,
    validate_backfill_window,
)

OUT = ROOT / "evidence" / "part-29" / "failure_lab.json"

upstream = simulate_task(TaskPolicy("source_ready", 0), "UNKNOWN")
transient = simulate_task(TaskPolicy("ingest", 2), "TIMEOUT", recover_on_attempt=2)
deterministic = simulate_task(TaskPolicy("data_quality", 2), "DQ_FAILED")
missing = missed_schedules(date(2026, 9, 10), date(2026, 9, 12), [date(2026, 9, 10), date(2026, 9, 12)])
overlap = validate_backfill_window(date(2026, 9, 10), date(2026, 9, 12), [(date(2026, 9, 11), date(2026, 9, 13))])
waves = pool_waves([1, 1, 2, 1], capacity=2)

payload = {
    "part": 29,
    "runtime": "deterministic_failure_lab",
    "upstream_failure_blocked_downstream": downstream_status(upstream.status) == "UPSTREAM_BLOCKED",
    "retryable_task_recovered": transient.status == "SUCCESS" and transient.attempts == 2,
    "retry_timeline": transient.timeline,
    "deterministic_data_failure_no_retry": deterministic.status == "FAILED" and deterministic.attempts == 1,
    "missed_schedule_detected": [d.isoformat() for d in missing],
    "backfill_overlap": overlap,
    "pool_waves": waves,
}
payload["passed"] = all(
    [
        payload["upstream_failure_blocked_downstream"],
        payload["retryable_task_recovered"],
        payload["deterministic_data_failure_no_retry"],
        payload["missed_schedule_detected"] == ["2026-09-11"],
        payload["backfill_overlap"] == "REJECT_OVERLAP",
    ]
)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
print(json.dumps(payload, indent=2))
raise SystemExit(0 if payload["passed"] else 1)

