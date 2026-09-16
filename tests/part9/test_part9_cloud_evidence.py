from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / "evidence" / "part-09"

def load(name):
    return json.loads((E / name).read_text(encoding="utf-8-sig"))

def test_glue_spark_runtime():
    g = load("glue_spark_benchmark.json")
    assert g["passed"] is True
    assert g["job_state"] == "SUCCEEDED"
    assert g["source_rows"] == 1_000_000
    assert g["spark_metrics"]["target_partitions"] == 10
    assert g["s3_output"]["partition_directory_count"] == 10

def test_glue_teardown():
    t = load("glue_spark_teardown.json")
    assert t["passed"] is True
    assert t["job_absent"] is True
    assert t["objects_remaining"] == 0
def test_redshift_runtime_and_consistency():
    r = load("redshift_benchmark.json")
    assert r["passed"] is True
    assert r["baseline_rows"] == r["tuned_rows"] == 1_000_000
    assert abs(r["baseline_amount_sum"] - r["tuned_amount_sum"]) < 0.001
    assert r["baseline_median_ms"] > 0
    assert r["tuned_median_ms"] > 0
    assert r["benchmark_runs_per_table"] == 7

def test_redshift_teardown():
    t = load("redshift_teardown.json")
    assert t["passed"] is True
    assert t["workgroup_absent"] is True
    assert t["namespace_absent"] is True
    assert t["role_absent"] is True
    assert t["objects_remaining"] == 0
    assert not t["cleanup_errors"]
