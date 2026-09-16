from pathlib import Path
import json, os, subprocess, sys

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / "evidence" / "part-02"
BUCKET = os.getenv("P09_BUCKET")
REGION = os.getenv("AWS_REGION", "ap-southeast-1")
if not BUCKET:
    raise SystemExit("P09_BUCKET is required")

proc = subprocess.run([
    "aws", "s3api", "list-objects-v2",
    "--bucket", BUCKET,
    "--prefix", "raw/",
    "--region", REGION,
    "--output", "json",
], capture_output=True, text=True)
if proc.returncode != 0:
    print(proc.stderr)
    sys.exit(proc.returncode)

data = json.loads(proc.stdout)
objects = [o for o in data.get("Contents", []) if not o["Key"].endswith(".keep")]
checks = {
    "raw_object_count_at_least_23": len(objects) >= 23,
    "all_objects_under_raw": all(o["Key"].startswith("raw/") for o in objects),
    "nonzero_objects": all(o.get("Size", 0) > 0 for o in objects),
}
metadata_checks = []
for obj in objects[:23]:
    head = subprocess.run([
        "aws", "s3api", "head-object", "--bucket", BUCKET,
        "--key", obj["Key"], "--region", REGION, "--output", "json",
    ], capture_output=True, text=True)
    if head.returncode != 0:
        metadata_checks.append(False); continue
    meta = json.loads(head.stdout).get("Metadata", {})
    metadata_checks.append(all(k in meta for k in ["source","run_id","ingested_at"]))
checks["audit_metadata_present"] = bool(metadata_checks) and all(metadata_checks)

result = {"bucket":BUCKET,"region":REGION,"object_count":len(objects),"checks":checks,"passed":all(checks.values())}
EVID.mkdir(parents=True, exist_ok=True)
(EVID / "raw_landing_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 1)
