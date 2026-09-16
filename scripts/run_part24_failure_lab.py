from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.query.athena_optimizer import (
    QuerySpec,
    build_demo_dataset,
    compact_files,
    enforce_workgroup_cutoff,
    estimate_scan_bytes,
    estimated_scan_cost_usd,
    file_size_report,
)

OUT = ROOT / "evidence" / "part-24" / "failure_lab.json"


def main() -> int:
    ds = build_demo_dataset()
    full_query = QuerySpec(selected_columns=ds.columns)
    baseline = estimate_scan_bytes(ds, full_query)
    full_guard = enforce_workgroup_cutoff(ds, full_query)

    optimized_query = QuerySpec(
        selected_columns=("amount", "status"),
        event_date="2026-08-15",
        region="ap-southeast-1",
        predicate_column="amount",
        predicate_block_fraction=0.25,
        expected_catalog_version=1,
    )
    optimized_before = estimate_scan_bytes(ds, optimized_query)

    compacted = compact_files(ds, target_mib=128)
    optimized_after = estimate_scan_bytes(
        compacted,
        QuerySpec(
            selected_columns=("amount", "status"),
            event_date="2026-08-15",
            region="ap-southeast-1",
            predicate_column="amount",
            predicate_block_fraction=0.25,
            expected_catalog_version=2,
        ),
    )

    missing = estimate_scan_bytes(
        ds,
        QuerySpec(selected_columns=("amount",), event_date="2026-09-01", region="ap-southeast-1"),
    )
    malformed_ds = build_demo_dataset(malformed_partition=("2026-08-15", "ap-southeast-1"))
    malformed = estimate_scan_bytes(
        malformed_ds,
        QuerySpec(selected_columns=("amount",), event_date="2026-08-15", region="ap-southeast-1"),
    )
    stale = estimate_scan_bytes(
        ds,
        QuerySpec(selected_columns=("amount",), event_date="2026-08-15", region="ap-southeast-1", expected_catalog_version=0),
    )

    before_files = file_size_report(ds)
    after_files = file_size_report(compacted)
    scan_reduction_pct = round(
        (1 - optimized_before["bytes_scanned"] / baseline["bytes_scanned"]) * 100,
        6,
    )
    duration_reduction_pct = round(
        (1 - optimized_after["estimated_duration_ms"] / baseline["estimated_duration_ms"]) * 100,
        6,
    )

    evidence = {
        "part": 24,
        "runtime": "deterministic_simulation",
        "baseline_full_scan": {
            **baseline,
            "estimated_scan_cost_usd": estimated_scan_cost_usd(baseline["bytes_scanned"]),
        },
        "optimized_before_compaction": {
            **optimized_before,
            "estimated_scan_cost_usd": estimated_scan_cost_usd(optimized_before["bytes_scanned"]),
        },
        "optimized_after_compaction": {
            **optimized_after,
            "estimated_scan_cost_usd": estimated_scan_cost_usd(optimized_after["bytes_scanned"]),
        },
        "file_strategy_before": before_files,
        "file_strategy_after": after_files,
        "scan_reduction_pct": scan_reduction_pct,
        "duration_reduction_pct": duration_reduction_pct,
        "full_scan_guard": full_guard["status"],
        "missing_partition": missing["status"],
        "malformed_parquet": malformed["status"],
        "stale_catalog": stale["status"],
    }

    evidence["passed"] = all([
        full_guard["status"] == "BYTES_CUTOFF_BLOCKED",
        missing["status"] == "MISSING_PARTITION",
        malformed["status"] == "MALFORMED_PARQUET",
        stale["status"] == "STALE_CATALOG",
        optimized_before["bytes_scanned"] < baseline["bytes_scanned"],
        optimized_after["bytes_scanned"] == optimized_before["bytes_scanned"],
        optimized_after["estimated_duration_ms"] < optimized_before["estimated_duration_ms"],
        before_files["file_count"] == 240,
        after_files["file_count"] == 60,
    ])
    OUT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
