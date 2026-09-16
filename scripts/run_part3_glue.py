from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.runtime.aws_config import resolve_project_bucket
TF_DIR = ROOT / "infra" / "terraform"
EVID = ROOT / "evidence" / "part-03"
EVID.mkdir(parents=True, exist_ok=True)
BUCKET = resolve_project_bucket(ROOT)
REGION = "ap-southeast-1"
DATABASE = "p09_de_reliability"
JOB = "p09-bronze-silver"


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    if check and result.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(cmd)}\n{result.stderr}")
    return result


def aws(profile: str, *parts: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return run(["aws", *parts, "--profile", profile, "--region", REGION, "--no-cli-pager"], check=check)


def aws_json(profile: str, *parts: str) -> dict:
    transient_markers = ("Throttling", "ServiceUnavailable", "RequestTimeout", "TooManyRequests")
    last_error = None
    for attempt in range(3):
        result = aws(profile, *parts, "--output", "json", check=False)
        if result.returncode == 0:
            return json.loads(result.stdout or "{}")
        last_error = result.stderr.strip()
        if not any(marker in last_error for marker in transient_markers) or attempt == 2:
            raise RuntimeError(last_error)
        time.sleep(2 ** attempt)
    raise RuntimeError(last_error or "unknown AWS CLI error")

def tf_output(name: str) -> str:
    result = subprocess.run(
        ["terraform", "output", "-raw", name],
        cwd=TF_DIR,
        text=True,
        capture_output=True,
        check=True,
    )
    return result.stdout.strip()


def upload_fixture_and_script(profile: str) -> dict:
    now = dt.datetime.now(dt.timezone.utc)
    run_id = now.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    ingest_date = now.date().isoformat()
    fixture = ROOT / "data" / "part-03" / "integration-fixtures" / "payments_truth_cases.csv"
    script = ROOT / "src" / "glue" / "p09_bronze_silver.py"
    fixture_key = f"raw/payments/ingest_date={ingest_date}/run_id={run_id}/payments_truth_cases.csv"
    metadata = f"source=payments_part3_truth_cases,run_id={run_id},ingested_at={now.isoformat()}"
    aws(profile, "s3", "cp", str(fixture), f"s3://{BUCKET}/{fixture_key}", "--metadata", metadata)
    aws(profile, "s3", "cp", str(script), f"s3://{BUCKET}/scripts/p09_bronze_silver.py")
    return {"run_id": run_id, "fixture_key": fixture_key, "uploaded_at": now.isoformat()}


def ensure_database(profile: str) -> None:
    existing = aws(profile, "glue", "get-database", "--name", DATABASE, check=False)
    if existing.returncode != 0:
        aws(profile, "glue", "create-database", "--database-input", json.dumps({
            "Name": DATABASE,
            "Description": "Project 09 Glue Catalog for Bronze and Silver evidence",
        }))

def ensure_job(profile: str, role_arn: str) -> None:
    command = {
        "Name": "glueetl",
        "ScriptLocation": f"s3://{BUCKET}/scripts/p09_bronze_silver.py",
        "PythonVersion": "3",
    }
    defaults = {
        "--S3_BUCKET": BUCKET,
        "--job-language": "python",
        "--enable-metrics": "true",
        "--enable-observability-metrics": "true",
        "--TempDir": f"s3://{BUCKET}/tmp/glue/",
    }
    update = {
        "Role": role_arn,
        "Command": command,
        "DefaultArguments": defaults,
        "GlueVersion": "5.0",
        "WorkerType": "G.1X",
        "NumberOfWorkers": 2,
        "Timeout": 10,
        "MaxRetries": 0,
        "Description": "Project 09 Bronze to Silver truth-preserving transformation",
    }
    existing = aws(profile, "glue", "get-job", "--job-name", JOB, check=False)
    if existing.returncode == 0:
        aws(profile, "glue", "update-job", "--job-name", JOB, "--job-update", json.dumps(update))
    else:
        create = {"Name": JOB, **update}
        aws(profile, "glue", "create-job", "--cli-input-json", json.dumps(create))


def wait_for_job(profile: str, run_id: str) -> dict:
    history = []
    deadline = time.time() + 700
    while time.time() < deadline:
        payload = aws_json(profile, "glue", "get-job-run", "--job-name", JOB, "--run-id", run_id)
        job_run = payload["JobRun"]
        state = job_run["JobRunState"]
        history.append({"state": state, "checked_at": dt.datetime.now(dt.timezone.utc).isoformat()})
        if state in {"SUCCEEDED", "FAILED", "TIMEOUT", "STOPPED", "ERROR", "EXPIRED"}:
            return {"job_run": job_run, "history": history}
        time.sleep(10)
    raise TimeoutError(f"Glue job {run_id} did not finish before local polling deadline")

def ensure_crawler(profile: str, role_arn: str, layer: str) -> str:
    name = f"p09-{layer}-crawler"
    crawler = {
        "Role": role_arn,
        "DatabaseName": DATABASE,
        "Targets": {"S3Targets": [{"Path": f"s3://{BUCKET}/{layer}/", "Exclusions": ["**/.keep", "**/_metrics/**"]}]},
        "TablePrefix": f"{layer}_",
        "SchemaChangePolicy": {"UpdateBehavior": "UPDATE_IN_DATABASE", "DeleteBehavior": "LOG"},
        "RecrawlPolicy": {"RecrawlBehavior": "CRAWL_EVERYTHING"},
        "LineageConfiguration": {"CrawlerLineageSettings": "ENABLE"},
    }
    existing = aws(profile, "glue", "get-crawler", "--name", name, check=False)
    if existing.returncode == 0:
        aws(profile, "glue", "update-crawler", "--name", name,
            "--role", role_arn,
            "--database-name", DATABASE,
            "--targets", json.dumps(crawler["Targets"]),
            "--table-prefix", crawler["TablePrefix"],
            "--schema-change-policy", json.dumps(crawler["SchemaChangePolicy"]),
            "--recrawl-policy", json.dumps(crawler["RecrawlPolicy"]),
            "--lineage-configuration", json.dumps(crawler["LineageConfiguration"]))
    else:
        aws(profile, "glue", "create-crawler", "--name", name,
            "--role", role_arn,
            "--database-name", DATABASE,
            "--targets", json.dumps(crawler["Targets"]),
            "--table-prefix", crawler["TablePrefix"],
            "--schema-change-policy", json.dumps(crawler["SchemaChangePolicy"]),
            "--recrawl-policy", json.dumps(crawler["RecrawlPolicy"]),
            "--lineage-configuration", json.dumps(crawler["LineageConfiguration"]),
            "--tags", "Project=P09,CostMode=portfolio-bounded")
    return name

def run_crawler(profile: str, name: str) -> dict:
    aws(profile, "glue", "start-crawler", "--name", name)
    history = []
    deadline = time.time() + 600
    while time.time() < deadline:
        payload = aws_json(profile, "glue", "get-crawler", "--name", name)["Crawler"]
        state = payload["State"]
        history.append({"state": state, "checked_at": dt.datetime.now(dt.timezone.utc).isoformat()})
        if state == "READY" and payload.get("LastCrawl"):
            return {"crawler": payload, "history": history}
        time.sleep(10)
    raise TimeoutError(f"Crawler {name} did not finish before local polling deadline")


def cleanup_catalog_noise(profile: str) -> list[str]:
    noise = ["bronze__keep", "silver__keep", "silver__metrics"]
    deleted = []
    for table in noise:
        result = aws(profile, "glue", "delete-table", "--database-name", DATABASE, "--name", table, check=False)
        if result.returncode == 0:
            deleted.append(table)
    return deleted


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", required=True)
    args = parser.parse_args()
    role_arn = tf_output("glue_role_arn")
    upload = upload_fixture_and_script(args.profile)
    ensure_database(args.profile)
    ensure_job(args.profile, role_arn)
    started = aws_json(args.profile, "glue", "start-job-run", "--job-name", JOB)
    job_result = wait_for_job(args.profile, started["JobRunId"])
    evidence = {"upload": upload, "job": job_result}
    (EVID / "glue_job_run.json").write_text(json.dumps(evidence, indent=2, default=str), encoding="utf-8")
    if job_result["job_run"]["JobRunState"] != "SUCCEEDED":
        print(json.dumps(evidence, indent=2, default=str))
        return 1

    crawlers = {}
    for layer in ("bronze", "silver"):
        crawler_name = ensure_crawler(args.profile, role_arn, layer)
        crawlers[layer] = run_crawler(args.profile, crawler_name)
    deleted_noise = cleanup_catalog_noise(args.profile)
    tables = aws_json(args.profile, "glue", "get-tables", "--database-name", DATABASE)
    catalog = {"database": DATABASE, "crawlers": crawlers, "deleted_noise_tables": deleted_noise, "tables": tables.get("TableList", [])}
    (EVID / "glue_catalog.json").write_text(json.dumps(catalog, indent=2, default=str), encoding="utf-8")
    print(json.dumps({
        "job_state": job_result["job_run"]["JobRunState"],
        "execution_time_seconds": job_result["job_run"].get("ExecutionTime"),
        "table_names": [t["Name"] for t in tables.get("TableList", [])],
        "fixture_run_id": upload["run_id"],
    }, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
