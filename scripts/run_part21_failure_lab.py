
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.replay.framework import ReplayRequest, initial_state, run_replay

SOURCE = [
    {"business_key": "A", "event_date": "2026-09-01", "amount": 10, "status": "PAID"},
    {"business_key": "B", "event_date": "2026-09-02", "amount": 20, "status": "PAID"},
    {"business_key": "C", "event_date": "2026-09-03", "amount": 0, "status": "VOID"},
]


def req(replay_id="r", **kw):
    base = dict(start_date="2026-09-01", end_date="2026-09-03", expected_checkpoint=100)
    base.update(kw)
    return ReplayRequest(replay_id=replay_id, **base)


def main() -> int:
    base = initial_state(checkpoint=100)
    before = {"row_count": len(base["target_rows"]), "checkpoint": base["checkpoint"]}

    overlap_state = initial_state(checkpoint=100, audit_ledger=[
        {"replay_id": "active", "start_date": "2026-09-02", "end_date": "2026-09-04", "keys": [], "status": "STARTED"}
    ])
    overlap = run_replay(SOURCE, overlap_state, req())

    committed = run_replay(SOURCE, base, req("r-first"))
    duplicate = run_replay(SOURCE, committed["state"], req("r-second"))
    partial = run_replay(SOURCE, base, req("r-partial"), fail_after=1)
    wrong_range = run_replay(SOURCE, base, req("r-range", start_date="2026-09-05", end_date="2026-09-01"))
    stale = run_replay(SOURCE, initial_state(checkpoint=101), req("r-stale", expected_checkpoint=100))

    after = {
        "row_count": len(committed["state"]["target_rows"]),
        "checkpoint": committed["state"]["checkpoint"],
        "amount": committed["reconciliation"]["actual_amount"],
    }
    report = {
        "part": 21,
        "runtime": "deterministic_simulation",
        "before": before,
        "after": after,
        "overlapping_replay_blocked": overlap["status"] == "REJECTED",
        "duplicate_output_prevented": duplicate["state"]["target_rows"] == committed["state"]["target_rows"],
        "partial_backfill_not_committed": partial["status"] == "FAILED_PARTIAL" and partial["state"]["target_rows"] == {},
        "wrong_date_range_blocked": wrong_range["status"] == "REJECTED",
        "stale_checkpoint_blocked": stale["status"] == "REJECTED",
        "checkpoint_preserved": after["checkpoint"] == 100,
        "exact_reconciliation_passed": committed["reconciliation"]["passed"],
    }
    report["passed"] = all(v for v in report.values() if isinstance(v, bool))
    out = ROOT / "evidence" / "part-21" / "failure_lab.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
