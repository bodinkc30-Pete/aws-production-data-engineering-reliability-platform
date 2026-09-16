from pathlib import Path
from datetime import datetime, timezone
import json, os, subprocess, sys, uuid

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "part-01" / "golden"
EVID = ROOT / "evidence" / "part-02"
EVID.mkdir(parents=True, exist_ok=True)
BUCKET = os.getenv("P09_BUCKET")
REGION = os.getenv("AWS_REGION", "ap-southeast-1")

if not BUCKET:
    raise SystemExit("P09_BUCKET is required. Do not deploy until AWS authentication is verified.")

run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
ingested_at = datetime.now(timezone.utc).isoformat()
records = []

for path in sorted(GOLD.glob("*.csv")):
    dataset = path.stem
    key = f"raw/{dataset}/ingest_date={ingested_at[:10]}/run_id={run_id}/{path.name}"
    cmd = [
        "aws", "s3api", "put-object",
        "--bucket", BUCKET,
        "--key", key,
        "--body", str(path),
        "--server-side-encryption", "AES256",
        "--metadata", f"source={dataset},run_id={run_id},ingested_at={ingested_at}",
        "--region", REGION,
        "--output", "json",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        records.append({"dataset":dataset,"object_key":key,"status":"FAILED","error":proc.stderr.strip()})
        break
    records.append({"dataset":dataset,"object_key":key,"status":"UPLOADED","source":dataset,"run_id":run_id,"ingested_at":ingested_at})

result = {
    "bucket": BUCKET,
    "region": REGION,
    "run_id": run_id,
    "ingested_at": ingested_at,
    "attempted": len(records),
    "uploaded": sum(r["status"] == "UPLOADED" for r in records),
    "records": records,
}
(EVID / "raw_ingestion_run.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
if any(r["status"] == "FAILED" for r in records):
    sys.exit(1)
