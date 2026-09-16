from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb

from src.warehouse.scd2 import DimensionChange, SCD2Dimension


def upsert(event_id: str, customer_id: str, ts: str, segment, kyc, profile, synthetic=False):
    return DimensionChange.build(
        event_id,
        customer_id,
        ts,
        "UPSERT",
        customer_segment=segment,
        kyc_status=kyc,
        profile_status=profile,
        is_synthetic=synthetic,
    )


def build_runtime_state():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00", "RETAIL", "PENDING", "ACTIVE"))
    dim.apply(upsert("e2", "C002", "2026-01-05T00:00:00", "SMB", "VERIFIED", "ACTIVE"))
    dim.apply(upsert("e3", "C003", "2026-01-07T00:00:00", None, "VERIFIED", "ACTIVE"))
    dim.apply(upsert("e4", "C001", "2026-03-01T00:00:00", "PREMIUM", "VERIFIED", "ACTIVE"))
    before_late = [row.__dict__ for row in dim.history("C001")]
    late_result = dim.apply(upsert("e5", "C001", "2026-02-01T00:00:00", "RETAIL", "VERIFIED", "ACTIVE"))
    duplicate_result = dim.apply(upsert("e4", "C001", "2026-03-01T00:00:00", "PREMIUM", "VERIFIED", "ACTIVE"))
    delete_result = dim.apply(DimensionChange.build("e6", "C002", "2026-02-20T00:00:00", "DELETE"))
    return dim, before_late, late_result, duplicate_result, delete_result


def load_duckdb(dim: SCD2Dimension):
    con = duckdb.connect(":memory:")
    con.execute("""
        create table dim_customer_scd2(
            customer_sk bigint,
            customer_id varchar,
            customer_segment varchar,
            kyc_status varchar,
            profile_status varchar,
            is_synthetic boolean,
            effective_from timestamp,
            effective_to timestamp,
            is_current boolean,
            is_deleted boolean,
            source_event_id varchar,
            row_hash varchar
        )
    """)
    rows = [(
        r.customer_sk, r.customer_id, r.customer_segment, r.kyc_status,
        r.profile_status, r.is_synthetic, r.effective_from, r.effective_to,
        r.is_current, r.is_deleted, r.source_event_id, r.row_hash,
    ) for r in dim.all_history()]
    con.executemany("insert into dim_customer_scd2 values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    con.execute("""
        create table dim_customer_current(
            customer_id varchar primary key,
            customer_sk bigint,
            customer_segment varchar,
            kyc_status varchar,
            profile_status varchar,
            is_synthetic boolean,
            is_deleted boolean,
            effective_from timestamp,
            row_hash varchar
        )
    """)
    return con


def merge_current(con):
    con.execute("drop table if exists stage_current")
    con.execute("""
        create temp table stage_current as
        select customer_id, customer_sk, customer_segment, kyc_status,
               profile_status, is_synthetic, is_deleted, effective_from, row_hash
        from dim_customer_scd2
        where is_current
    """)
    con.execute("""
        merge into dim_customer_current as target
        using stage_current as source
        on target.customer_id = source.customer_id
        when matched then update set
            customer_sk = source.customer_sk,
            customer_segment = source.customer_segment,
            kyc_status = source.kyc_status,
            profile_status = source.profile_status,
            is_synthetic = source.is_synthetic,
            is_deleted = source.is_deleted,
            effective_from = source.effective_from,
            row_hash = source.row_hash
        when not matched then insert (
            customer_id, customer_sk, customer_segment, kyc_status,
            profile_status, is_synthetic, is_deleted, effective_from, row_hash
        ) values (
            source.customer_id, source.customer_sk, source.customer_segment,
            source.kyc_status, source.profile_status, source.is_synthetic,
            source.is_deleted, source.effective_from, source.row_hash
        )
    """)


def main():
    dim, before_late, late_result, duplicate_result, delete_result = build_runtime_state()
    con = load_duckdb(dim)
    merge_current(con)
    history_count = con.execute("select count(*) from dim_customer_scd2").fetchone()[0]
    current_count = con.execute("select count(*) from dim_customer_current").fetchone()[0]
    active_count = con.execute("select count(*) from dim_customer_current where not is_deleted").fetchone()[0]
    deleted_count = con.execute("select count(*) from dim_customer_current where is_deleted").fetchone()[0]
    null_segment = con.execute("select customer_segment is null from dim_customer_current where customer_id='C003'").fetchone()[0]
    con.execute("update dim_customer_current set kyc_status='STALE' where customer_id='C001'")
    merge_current(con)
    merge_restored = con.execute("select kyc_status from dim_customer_current where customer_id='C001'").fetchone()[0]
    overlap_count = con.execute("""
        with ordered as (
            select customer_id, effective_from, effective_to,
                   lead(effective_from) over(partition by customer_id order by effective_from, source_event_id) next_from
            from dim_customer_scd2
        )
        select count(*) from ordered
        where next_from is not null and (effective_to is null or effective_to > next_from)
    """).fetchone()[0]

    after_late = [row.__dict__ for row in dim.history("C001")]
    reconciliation = dim.reconciliation()
    report = {
        "part": 26,
        "runtime": "actual_local_duckdb",
        "duckdb_version": duckdb.__version__,
        "before_late_correction": before_late,
        "after_late_correction": after_late,
        "late_change_status": late_result.status,
        "duplicate_change_status": duplicate_result.status,
        "delete_status": delete_result.status,
        "history_rows": history_count,
        "current_rows": current_count,
        "active_current_rows": active_count,
        "deleted_current_rows": deleted_count,
        "null_preserved": bool(null_segment),
        "merge_matched_update_restored": merge_restored == "VERIFIED",
        "overlap_count": overlap_count,
        "reconciliation": reconciliation,
    }
    report["passed"] = all([
        late_result.status == "APPLIED_LATE_CHANGE",
        duplicate_result.status == "DUPLICATE_EVENT_IGNORED",
        history_count == 6,
        current_count == 3,
        active_count == 2,
        deleted_count == 1,
        bool(null_segment),
        merge_restored == "VERIFIED",
        overlap_count == 0,
        reconciliation["passed"],
    ])
    out = ROOT / "evidence" / "part-26" / "duckdb_runtime.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
