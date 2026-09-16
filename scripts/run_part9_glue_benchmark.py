from __future__ import annotations
from pathlib import Path
import json
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.performance.local_benchmark import _make_table
from src.runtime.aws_config import resolve_project_bucket
import pyarrow.parquet as pq

PROFILE = "project06-deployer"
REGION = "ap-southeast-1"
JOB = "p09-part9-spark-performance"
PREFIX = "part-09/runtime"
EVID = ROOT / "evidence" / "part-09"
RUNTIME = ROOT / "data" / "part-09-runtime"


def run(*args, check=True, cwd=None):
    p = subprocess.run(list(args), text=True, capture_output=True, cwd=cwd)
    if check and p.returncode:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    return p


def aws(*args, check=True):
    return run("aws", *args, "--profile", PROFILE, "--region", REGION, "--no-cli-pager", check=check)


def awsj(*args, check=True):
    p = aws(*args, check=check)
    if p.returncode != 0:
        return {"error": p.stderr, "returncode": p.returncode}
    return json.loads(p.stdout or "{}")


def tf_output(name: str) -> str:
    p = run("terraform", "output", "-raw", name, cwd=ROOT / "infra" / "terraform")
    return p.stdout.strip()


def build_source(path: Path) -> int:
    RUNTIME.mkdir(parents=True, exist_ok=True)
    table = _make_table(0, 1_000_000)
    pq.write_table(table, path, compression="zstd", row_group_size=100_000)
    return path.stat().st_size


def wait_job(run_id: str, timeout_s: int = 600) -> dict:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        data = awsj("glue", "get-job-run", "--job-name", JOB, "--run-id", run_id)
        run_data = data.get("JobRun", {})
        state = run_data.get("JobRunState")
        if state in {"SUCCEEDED", "FAILED", "STOPPED", "TIMEOUT", "ERROR"}:
            return run_data
        time.sleep(10)
    raise TimeoutError("Glue performance job did not finish within timeout")


def cleanup(bucket: str) -> dict[str, object]:
    aws("glue", "delete-job", "--job-name", JOB, check=False)
    aws("s3", "rm", f"s3://{bucket}/{PREFIX}/", "--recursive", check=False)
    job_check = aws("glue", "get-job", "--job-name", JOB, check=False)
    objects = awsj("s3api", "list-objects-v2", "--bucket", bucket, "--prefix", f"{PREFIX}/")
    return {
        "job_absent": job_check.returncode != 0,
        "objects_remaining": int(objects.get("KeyCount", 0)),
    }


def output_stats(bucket: str, output_prefix: str) -> dict[str, object]:
    data = awsj("s3api", "list-objects-v2", "--bucket", bucket, "--prefix", output_prefix)
    contents = data.get("Contents", [])
    keys = [item["Key"] for item in contents]
    partitions = sorted({
        part for key in keys for part in key.split("/") if part.startswith("event_date=")
    })
    return {
        "object_count": len(contents),
        "output_bytes": sum(int(item.get("Size", 0)) for item in contents),
        "partition_directory_count": len(partitions),
        "partition_names": partitions,
    }


def main() -> int:
    EVID.mkdir(parents=True, exist_ok=True)
    bucket = resolve_project_bucket(ROOT)
    cleanup(bucket)
    source_file = RUNTIME / "perf_1m.parquet"
    source_bytes = build_source(source_file)
    script_key = f"{PREFIX}/scripts/p09_part9_spark_partition.py"
    source_key = f"{PREFIX}/input/perf_1m.parquet"
    output_prefix = f"{PREFIX}/output/"
    metrics_key = f"{PREFIX}/metrics/spark_metrics.json"
    script_path = ROOT / "src" / "glue" / "p09_part9_spark_partition.py"
    aws("s3", "cp", str(script_path), f"s3://{bucket}/{script_key}")
    aws("s3", "cp", str(source_file), f"s3://{bucket}/{source_key}")
    role_arn = tf_output("glue_role_arn")
    command = json.dumps({
        "Name": "glueetl",
        "ScriptLocation": f"s3://{bucket}/{script_key}",
        "PythonVersion": "3",
    })
    aws(
        "glue", "create-job",
        "--name", JOB,
        "--role", role_arn,
        "--command", command,
        "--glue-version", "5.0",
        "--worker-type", "G.1X",
        "--number-of-workers", "2",
        "--timeout", "10",
        "--max-retries", "0",
    )
    arguments = json.dumps({
        "--SOURCE_URI": f"s3://{bucket}/{source_key}",
        "--OUTPUT_URI": f"s3://{bucket}/{output_prefix}",
        "--METRICS_BUCKET": bucket,
        "--METRICS_KEY": metrics_key,
    })
    started = awsj("glue", "start-job-run", "--job-name", JOB, "--arguments", arguments)
    run_id = started["JobRunId"]
    evidence: dict[str, object] = {
        "authenticated": True,
        "source_rows": 1_000_000,
        "source_bytes_local": source_bytes,
        "glue_version": "5.0",
        "worker_type": "G.1X",
        "workers": 2,
        "timeout_minutes": 10,
        "max_retries": 0,
    }
    try:
        job_run = wait_job(run_id)
        evidence["job_state"] = job_run.get("JobRunState")
        evidence["execution_time_seconds"] = job_run.get("ExecutionTime")
        evidence["dpu_seconds"] = job_run.get("DPUSeconds")
        evidence["job_error_message"] = job_run.get("ErrorMessage")
        if evidence["job_state"] != "SUCCEEDED":
            raise RuntimeError(f"Glue job failed: {evidence['job_state']} {evidence['job_error_message']}")
        metric_local = RUNTIME / "spark_metrics.json"
        aws("s3", "cp", f"s3://{bucket}/{metrics_key}", str(metric_local))
        evidence["spark_metrics"] = json.loads(metric_local.read_text(encoding="utf-8"))
        evidence["s3_output"] = output_stats(bucket, output_prefix)
        evidence["passed"] = all([
            evidence["spark_metrics"].get("rows") == 1_000_000,
            evidence["spark_metrics"].get("repartitioned_partitions") == 10,
            evidence["s3_output"].get("partition_directory_count") == 10,
        ])
        (EVID / "glue_spark_benchmark.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    finally:
        final = cleanup(bucket)
        final["passed"] = final["job_absent"] and final["objects_remaining"] == 0
        (EVID / "glue_spark_teardown.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
        shutil.rmtree(RUNTIME, ignore_errors=True)
    print(json.dumps({"glue_benchmark_passed": evidence.get("passed"), "teardown": final}, indent=2))
    return 0 if evidence.get("passed") and final["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
