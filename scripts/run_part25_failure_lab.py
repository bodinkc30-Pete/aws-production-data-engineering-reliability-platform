from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "analytics" / "dbt" / "p09_analytics"
EVIDENCE = ROOT / "evidence" / "part-25"
EVIDENCE.mkdir(parents=True, exist_ok=True)
DBT = os.environ.get("P09_DBT_BIN") or shutil.which("dbt")
if not DBT:
    raise SystemExit("dbt executable not found")


def run_dbt(args: list[str], db_path: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["P09_DBT_DUCKDB_PATH"] = str(db_path)
    return subprocess.run(
        [DBT, *args, "--profiles-dir", str(PROJECT)],
        cwd=PROJECT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )


def bootstrap_base(base_db: Path) -> None:
    if base_db.exists():
        base_db.unlink()
    seed = run_dbt(["seed", "--no-partial-parse"], base_db)
    model = run_dbt(["run", "--no-partial-parse"], base_db)
    if seed.returncode != 0 or model.returncode != 0:
        raise RuntimeError("failed to bootstrap dbt failure-lab base database")


def clone_db(base_db: Path, name: str, root: Path) -> Path:
    dst = root / f"{name}.duckdb"
    shutil.copy2(base_db, dst)
    return dst


def inject(db_path: Path, sql: str) -> None:
    con = duckdb.connect(str(db_path))
    try:
        con.execute(sql)
    finally:
        con.close()


def expect_test_failure(db_path: Path, marker: str) -> dict:
    proc = run_dbt(["test", "--no-partial-parse", "--select", "stg_orders"], db_path)
    return {
        "return_code": proc.returncode,
        "expected_marker": marker,
        "marker_seen": marker in proc.stdout,
        "failed_as_expected": proc.returncode != 0 and marker in proc.stdout,
    }


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="p09-part25-") as tmp:
        tmpdir = Path(tmp)
        base = tmpdir / "base.duckdb"
        bootstrap_base(base)

        duplicate_db = clone_db(base, "duplicate", tmpdir)
        inject(duplicate_db, "insert into raw.raw_orders select * from raw.raw_orders where order_id='O001'")
        uniqueness = expect_test_failure(duplicate_db, "unique_stg_orders_order_id")

        null_db = clone_db(base, "null", tmpdir)
        inject(null_db, "insert into raw.raw_orders values (NULL,'C001','2026-09-03 09:00:00',10.00,'PAID',TRUE)")
        not_null = expect_test_failure(null_db, "not_null_stg_orders_order_id")

        relationship_db = clone_db(base, "relationship", tmpdir)
        inject(relationship_db, "insert into raw.raw_orders values ('O999','C999','2026-09-03 10:00:00',10.00,'PAID',TRUE)")
        relationship = expect_test_failure(relationship_db, "relationships_stg_orders_customer_id")

        schema_db = clone_db(base, "schema", tmpdir)
        inject(schema_db, "alter table raw.raw_orders drop column customer_id")
        broken = run_dbt(["run", "--no-partial-parse", "--select", "stg_orders"], schema_db)
        breaking_source = {
            "return_code": broken.returncode,
            "failed_as_expected": broken.returncode != 0,
            "missing_column_seen": "customer_id" in broken.stdout,
        }

        good_test = run_dbt(["test", "--no-partial-parse"], base)
        report = {
            "part": 25,
            "runtime": "dbt_core_duckdb_local_compatible",
            "uniqueness_failure": uniqueness,
            "not_null_failure": not_null,
            "relationship_failure": relationship,
            "breaking_source_schema": breaking_source,
            "good_path_still_passes": good_test.returncode == 0,
        }
        report["passed"] = all([
            uniqueness["failed_as_expected"],
            not_null["failed_as_expected"],
            relationship["failed_as_expected"],
            breaking_source["failed_as_expected"],
            breaking_source["missing_column_seen"],
            report["good_path_still_passes"],
        ])
        (EVIDENCE / "failure_lab.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
