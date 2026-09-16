from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / "evidence" / "part-09" / "local_benchmark.json"


def _data():
    return json.loads(E.read_text(encoding="utf-8-sig"))


def test_required_scales_are_real_results():
    data = _data()
    assert [x["rows"] for x in data["scales"]] == [100_000, 1_000_000, 10_000_000]
    assert all(x["query_unpartitioned_s"] > 0 for x in data["scales"])
    assert all(x["query_partitioned_s"] > 0 for x in data["scales"])


def test_partitioning_reduces_target_bytes():
    data = _data()
    assert all(x["bytes_reduction_pct"] > 80 for x in data["scales"])
    assert all(x["target_partition_bytes"] < x["unpartitioned_bytes"] for x in data["scales"])


def test_partitioned_queries_are_faster_at_all_scales():
    data = _data()
    assert all(x["query_speedup"] > 1.0 for x in data["scales"])


def test_dq_overhead_is_measured_not_hidden():
    data = _data()
    assert all(x["dq_scan_s"] > 0 for x in data["scales"])
    assert all("dq_overhead_pct" in x for x in data["scales"])


def test_skew_salting_improves_balance():
    skew = _data()["skew"]
    assert skew["hot_key_share"] == 0.8
    assert skew["salted_max_to_mean"] < skew["baseline_max_to_mean"]
    assert skew["improvement_pct"] > 50


def test_runtime_dataset_cleanup_happened():
    assert not (ROOT / "data" / "part-09-runtime").exists()
