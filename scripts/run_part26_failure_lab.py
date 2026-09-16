from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.warehouse.scd2 import DimensionChange, SCD2Dimension


def upsert(event_id, customer_id, ts, segment, kyc="VERIFIED", profile="ACTIVE"):
    return DimensionChange.build(
        event_id,
        customer_id,
        ts,
        "UPSERT",
        customer_segment=segment,
        kyc_status=kyc,
        profile_status=profile,
        is_synthetic=False,
    )


def row_view(row):
    return {
        "customer_sk": row.customer_sk,
        "customer_id": row.customer_id,
        "segment": row.customer_segment,
        "kyc_status": row.kyc_status,
        "effective_from": str(row.effective_from),
        "effective_to": str(row.effective_to) if row.effective_to else None,
        "is_current": row.is_current,
        "is_deleted": row.is_deleted,
        "source_event_id": row.source_event_id,
    }


def main():
    dim = SCD2Dimension()
    dim.apply(upsert("e1", "C001", "2026-01-01T00:00:00", "RETAIL", "PENDING"))
    dim.apply(upsert("e2", "C001", "2026-03-01T00:00:00", "PREMIUM"))
    before_late = [row_view(row) for row in dim.history("C001")]

    duplicate = dim.apply(upsert("e2", "C001", "2026-03-01T00:00:00", "PREMIUM"))
    late = dim.apply(upsert("e3", "C001", "2026-02-01T00:00:00", "RETAIL"))
    after_late = [row_view(row) for row in dim.history("C001")]

    valid_rows = dim.history("C001")
    malformed = [
        replace(valid_rows[0], effective_to=valid_rows[1].effective_from + timedelta(days=1)),
        *valid_rows[1:],
    ]
    overlap_detected = bool(dim.find_overlaps(malformed))

    dim.apply(upsert("e4", "C002", "2026-01-10T00:00:00", "SMB"))
    deleted = dim.apply(DimensionChange.build("e5", "C002", "2026-02-10T00:00:00", "DELETE"))
    deleted_row = dim.history("C002")[-1]
    recon = dim.reconciliation()

    report = {
        "part": 26,
        "runtime": "deterministic_failure_lab",
        "before_late_correction": before_late,
        "after_late_correction": after_late,
        "duplicate_update_status": duplicate.status,
        "out_of_order_status": late.status,
        "out_of_order_history_valid": dim.validate_history()["passed"],
        "overlapping_validity_detected": overlap_detected,
        "deleted_source_status": deleted.status,
        "deleted_source_tombstone_current": deleted_row.is_current and deleted_row.is_deleted,
        "deleted_entity_excluded_from_active_current": all(r.customer_id != "C002" for r in dim.current_rows(False)),
        "source_to_target_reconciliation": recon,
    }
    report["passed"] = all([
        duplicate.status == "DUPLICATE_EVENT_IGNORED",
        late.status == "APPLIED_LATE_CHANGE",
        dim.validate_history()["passed"],
        overlap_detected,
        deleted.status == "APPLIED",
        deleted_row.is_current and deleted_row.is_deleted,
        all(r.customer_id != "C002" for r in dim.current_rows(False)),
        recon["passed"],
        recon["canonical_events"] == recon["target_history_rows"],
    ])
    out = ROOT / "evidence" / "part-26" / "failure_lab.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
