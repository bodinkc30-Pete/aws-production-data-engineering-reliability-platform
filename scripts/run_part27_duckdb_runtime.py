from pathlib import Path
import json
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb

from src.warehouse.workload import (
    MaterializedViewState,
    compare_workload,
    evaluate_mv_state,
    query_guard,
    refresh_mv,
    tuning_outcome,
)

OUT = ROOT / "evidence" / "part-27" / "duckdb_runtime.json"


def timed(con, sql: str, rounds: int = 12) -> dict:
    samples = []
    result = None
    for _ in range(rounds):
        start = time.perf_counter()
        result = con.execute(sql).fetchall()
        samples.append((time.perf_counter() - start) * 1000.0)
    ordered = sorted(samples)
    return {
        "median_ms": round(statistics.median(samples), 4),
        "p95_ms": round(ordered[max(0, int(round(0.95 * (len(ordered) - 1))))], 4),
        "rows_returned": len(result or []),
    }


def main() -> int:
    con = duckdb.connect(":memory:")
    con.execute("""
        create table fact_transaction as
        select
            i::bigint as transaction_id,
            date '2026-01-01' + cast(i % 90 as integer) as business_date,
            'R' || cast(i % 4 as varchar) as region,
            cast(((i % 10000) + 1) / 100.0 as decimal(18,2)) as amount
        from range(500000) t(i)
    """)
    con.execute("""
        create table mv_daily as
        select business_date, count(*) as transaction_count, sum(amount) as transaction_amount
        from fact_transaction
        group by business_date
    """)

    base_sql = """
        select business_date, count(*) as transaction_count, sum(amount) as transaction_amount
        from fact_transaction
        where business_date between date '2026-01-15' and date '2026-02-15'
        group by business_date order by business_date
    """
    mv_sql = """
        select business_date, transaction_count, transaction_amount
        from mv_daily
        where business_date between date '2026-01-15' and date '2026-02-15'
        order by business_date
    """

    base_metrics = timed(con, base_sql)
    mv_metrics = timed(con, mv_sql)
    base_plan = con.execute("explain " + base_sql).fetchall()
    mv_plan = con.execute("explain " + mv_sql).fetchall()

    before_sum = con.execute("select sum(transaction_amount) from mv_daily").fetchone()[0]
    state = MaterializedViewState(base_version=1, refreshed_version=1)
    con.execute("""
        insert into fact_transaction
        select 600000 + i, date '2026-02-01', 'R0', 10.00
        from range(10) t(i)
    """)
    state = MaterializedViewState(base_version=2, refreshed_version=1)
    stale_sum = con.execute("select sum(transaction_amount) from mv_daily").fetchone()[0]
    actual_sum = con.execute("select sum(amount) from fact_transaction").fetchone()[0]
    stale_detected = evaluate_mv_state(state.base_version, state.refreshed_version) == "STALE"

    refresh_failure_rolled_back = False
    try:
        con.execute("begin")
        con.execute("delete from mv_daily")
        con.execute("select * from table_that_does_not_exist")
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        refresh_failure_rolled_back = con.execute("select count(*) from mv_daily").fetchone()[0] > 0

    con.execute("delete from mv_daily")
    con.execute("insert into mv_daily select business_date, count(*), sum(amount) from fact_transaction group by business_date")
    state = refresh_mv(state)
    refreshed_sum = con.execute("select sum(transaction_amount) from mv_daily").fetchone()[0]

    workload = compare_workload([250.0] * 16, primary_slots=4, secondary_slots=4)
    guard = query_guard(6_000_000, 10.0, max_rows=5_000_000, max_seconds=60.0)
    report = {
        "part": 27,
        "runtime": "actual_local_duckdb",
        "duckdb_version": duckdb.__version__,
        "base_query": base_metrics,
        "mv_equivalent_query": mv_metrics,
        "tuning_outcome": tuning_outcome(base_metrics["median_ms"], mv_metrics["median_ms"]),
        "base_plan": [row[-1] for row in base_plan],
        "mv_plan": [row[-1] for row in mv_plan],
        "stale_mv_detected": stale_detected,
        "stale_mv_sum_unchanged": str(stale_sum) == str(before_sum),
        "base_changed_while_mv_stale": str(actual_sum) != str(stale_sum),
        "refresh_failure_rolled_back": refresh_failure_rolled_back,
        "refresh_restored_freshness": state.is_fresh and str(refreshed_sum) == str(actual_sum),
        "expensive_query_guard": guard,
        "concurrency_spike": workload,
    }
    report["passed"] = all([
        report["stale_mv_detected"],
        report["stale_mv_sum_unchanged"],
        report["base_changed_while_mv_stale"],
        report["refresh_failure_rolled_back"],
        report["refresh_restored_freshness"],
        guard == "ABORT_MAX_SCAN_ROWS",
        workload["queue_reduction_ms"] > 0,
    ])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
