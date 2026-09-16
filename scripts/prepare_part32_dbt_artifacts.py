from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "analytics" / "dbt" / "p09_analytics"
TARGET = PROJECT / "target"
DB_PATH = Path(os.environ.get("P09_DBT_DUCKDB_PATH", ROOT / "tmp" / "part32-lineage.duckdb"))


def run_dbt(*args: str) -> None:
    command = [sys.executable, "-m", "dbt.cli.main", *args, "--profiles-dir", "."]
    result = subprocess.run(command, cwd=PROJECT, env=os.environ.copy(), text=True)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    os.environ["P09_DBT_DUCKDB_PATH"] = str(DB_PATH)
    shutil.rmtree(TARGET, ignore_errors=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    for command in (("seed",), ("run",), ("test",), ("docs", "generate")):
        run_dbt(*command)

    required = [TARGET / "manifest.json", TARGET / "catalog.json"]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise SystemExit(f"missing_generated_artifacts={missing}")
    print(f"PART32_DBT_ARTIFACTS_READY manifest={required[0]} catalog={required[1]}")


if __name__ == "__main__":
    main()
