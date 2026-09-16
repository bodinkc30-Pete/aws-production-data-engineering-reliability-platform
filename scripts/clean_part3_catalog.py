import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.runtime.aws_config import resolve_project_bucket
PROFILE = "project06-deployer"
REGION = "ap-southeast-1"
BUCKET = resolve_project_bucket(ROOT)
DATABASE = "p09_de_reliability"
ROLE = subprocess.run(
    ["terraform", "output", "-raw", "glue_role_arn"],
    cwd=ROOT / "infra" / "terraform",
    text=True, capture_output=True, check=True,
).stdout.strip()


def aws(*args, check=True):
    result = subprocess.run(
        ["aws", *args, "--profile", PROFILE, "--region", REGION, "--no-cli-pager"],
        text=True, capture_output=True,
    )
    if check and result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    return result

for layer in ("bronze", "silver"):
    targets = {"S3Targets": [{
        "Path": f"s3://{BUCKET}/{layer}/",
        "SampleSize": 1,
        "Exclusions": ["**/.keep", "**/_metrics/**"],
    }]}
    aws("glue", "update-crawler", "--name", f"p09-{layer}-crawler", "--role", ROLE,
        "--database-name", DATABASE, "--targets", json.dumps(targets), "--table-prefix", f"{layer}_")
for table in ("bronze__keep", "silver__keep", "silver__metrics"):
    aws("glue", "delete-table", "--database-name", DATABASE, "--name", table, check=False)

tables = json.loads(aws("glue", "get-tables", "--database-name", DATABASE, "--output", "json").stdout)
names = [table["Name"] for table in tables.get("TableList", [])]
summary = {
    "excluded_patterns": ["**/.keep", "**/_metrics/**"],
    "deleted_noise_tables": ["bronze__keep", "silver__keep", "silver__metrics"],
    "remaining_tables": names,
    "noise_removed": not any(name in names for name in ("bronze__keep", "silver__keep", "silver__metrics")),
}
print(json.dumps(summary, indent=2))
with (ROOT / "evidence" / "part-03" / "catalog_cleanup.json").open("w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)
