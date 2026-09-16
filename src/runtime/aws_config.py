from __future__ import annotations
from pathlib import Path
import json, os, subprocess

def resolve_project_bucket(root: Path) -> str:
    env = os.getenv("P09_BUCKET", "").strip()
    if env:
        return env
    tf_dir = root / "infra" / "terraform"
    try:
        p = subprocess.run(
            ["terraform", "output", "-raw", "bucket_name"],
            cwd=tf_dir, text=True, capture_output=True, check=False,
        )
        value = p.stdout.strip()
        if p.returncode == 0 and value and "REDACTED" not in value:
            return value
    except OSError:
        pass
    evidence = root / "evidence" / "part-02" / "raw_ingestion_run.json"
    if evidence.exists():
        try:
            value = json.loads(evidence.read_text(encoding="utf-8-sig")).get("bucket", "").strip()
            if value and "REDACTED" not in value:
                return value
        except (json.JSONDecodeError, OSError, AttributeError):
            pass
    raise RuntimeError(
        "Project bucket is unavailable. Set P09_BUCKET or run Terraform so "
        "`terraform output -raw bucket_name` is available."
    )
