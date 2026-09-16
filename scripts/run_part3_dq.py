from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.runtime.aws_config import resolve_project_bucket
TF_DIR = ROOT / "infra" / "terraform"
EVID = ROOT / "evidence" / "part-03"
BUCKET = resolve_project_bucket(ROOT)
REGION = "ap-southeast-1"
DATABASE = "p09_de_reliability"


def run(cmd, cwd=ROOT, check=True):
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if check and result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    return result


def aws(profile, *parts, check=True):
    return run(["aws", *parts, "--profile", profile, "--region", REGION, "--no-cli-pager"], check=check)


def aws_json(profile, *parts):
    result = aws(profile, *parts, "--output", "json")
    return json.loads(result.stdout or "{}")


def role_arn():
    return run(["terraform", "output", "-raw", "glue_role_arn"], cwd=TF_DIR).stdout.strip()

def ensure_ruleset(profile: str, name: str, table: str, dqdl_path: Path) -> None:
    dqdl = dqdl_path.read_text(encoding="utf-8")
    existing = aws(profile, "glue", "get-data-quality-ruleset", "--name", name, check=False)
    if existing.returncode == 0:
        aws(profile, "glue", "update-data-quality-ruleset",
            "--name", name,
            "--ruleset", dqdl,
            "--description", f"Project 09 Part 3 rules for {table}")
    else:
        payload = {
            "Name": name,
            "Description": f"Project 09 Part 3 rules for {table}",
            "Ruleset": dqdl,
            "TargetTable": {"DatabaseName": DATABASE, "TableName": table},
            "Tags": {"Project": "P09", "Part": "3", "CostMode": "portfolio-bounded"},
        }
        aws(profile, "glue", "create-data-quality-ruleset", "--cli-input-json", json.dumps(payload))


def wait_evaluation(profile: str, run_id: str) -> dict:
    history = []
    deadline = time.time() + 420
    while time.time() < deadline:
        payload = aws_json(profile, "glue", "get-data-quality-ruleset-evaluation-run", "--run-id", run_id)
        status = payload["Status"]
        history.append({"status": status, "checked_at": dt.datetime.now(dt.timezone.utc).isoformat()})
        if status in {"SUCCEEDED", "FAILED", "STOPPED", "TIMEOUT"}:
            payload["poll_history"] = history
            return payload
        time.sleep(10)
    raise TimeoutError(f"DQ evaluation {run_id} exceeded local polling deadline")

def evaluate(profile: str, table: str, ruleset_name: str) -> dict:
    source = {"GlueTable": {"DatabaseName": DATABASE, "TableName": table}}
    options = {
        "CloudWatchMetricsEnabled": True,
        "ResultsS3Prefix": f"s3://{BUCKET}/dq-results/part-03/{table}/",
    }
    started = aws_json(
        profile,
        "glue", "start-data-quality-ruleset-evaluation-run",
        "--data-source", json.dumps(source),
        "--role", role_arn(),
        "--number-of-workers", "2",
        "--timeout", "5",
        "--additional-run-options", json.dumps(options),
        "--ruleset-names", json.dumps([ruleset_name]),
    )
    run_result = wait_evaluation(profile, started["RunId"])
    results = []
    for result_id in run_result.get("ResultIds", []):
        results.append(aws_json(profile, "glue", "get-data-quality-result", "--result-id", result_id))
    return {"evaluation": run_result, "results": results}


def outcomes(payload: dict) -> list[str]:
    values = []
    for result in payload.get("results", []):
        for rule in result.get("RuleResults", []):
            values.append(rule.get("Result", "UNKNOWN"))
    return values


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", required=True)
    args = parser.parse_args()
    pairs = [
        ("p09-bronze-payments-truth", "bronze_payments", ROOT / "data_contracts" / "part-03" / "bronze_payments_truth.dqdl"),
        ("p09-silver-payments-truth", "silver_payments", ROOT / "data_contracts" / "part-03" / "silver_payments_truth.dqdl"),
    ]
    evidence = {}
    for name, table, path in pairs:
        ensure_ruleset(args.profile, name, table, path)
        evidence[table] = evaluate(args.profile, table, name)

    bronze_outcomes = outcomes(evidence["bronze_payments"])
    silver_outcomes = outcomes(evidence["silver_payments"])
    summary = {
        "bronze_outcomes": bronze_outcomes,
        "silver_outcomes": silver_outcomes,
        "bronze_has_failure": any(x == "FAIL" for x in bronze_outcomes),
        "silver_all_passed": bool(silver_outcomes) and all(x == "PASS" for x in silver_outcomes),
    }
    payload = {"summary": summary, "evaluations": evidence}
    (EVID / "dq_evaluation.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["bronze_has_failure"] and summary["silver_all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
