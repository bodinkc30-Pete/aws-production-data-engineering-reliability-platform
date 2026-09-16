from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import sys
import tempfile

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.reconciliation.cross_engine import reconcile_engines

POLICY = json.loads((ROOT / "config" / "cross_engine_reconciliation.json").read_text(encoding="utf-8"))
ROWS = [
    {"transaction_id": "T001", "business_date": "2026-09-01", "amount": Decimal("10.00"), "semantic_state": "SYNTHETIC", "status": "SETTLED", "is_synthetic": True},
    {"transaction_id": "T002", "business_date": "2026-09-01", "amount": Decimal("0.00"), "semantic_state": "ZERO", "status": "SETTLED", "is_synthetic": True},
    {"transaction_id": "T003", "business_date": "2026-09-01", "amount": None, "semantic_state": "MISSING", "status": "PENDING", "is_synthetic": True},
    {"transaction_id": "T004", "business_date": "2026-09-02", "amount": Decimal("25.50"), "semantic_state": "SYNTHETIC", "status": "SETTLED", "is_synthetic": True},
    {"transaction_id": "T005", "business_date": "2026-09-02", "amount": Decimal("7.25"), "semantic_state": "SYNTHETIC", "status": "SETTLED", "is_synthetic": True},
    {"transaction_id": "T006", "business_date": "2026-09-02", "amount": Decimal("3.10"), "semantic_state": "ESTIMATED", "status": "REVIEW", "is_synthetic": True},
]

SCHEMA = pa.schema([
    ("transaction_id", pa.string()),
    ("business_date", pa.string()),
    ("amount", pa.decimal128(18, 2)),
    ("semantic_state", pa.string()),
    ("status", pa.string()),
    ("is_synthetic", pa.bool_()),
])


def write_partitioned_parquet(root: Path) -> list[str]:
    partitions = sorted({row["business_date"] for row in ROWS})
    for partition in partitions:
        folder = root / f"p_{partition}"
        folder.mkdir(parents=True, exist_ok=True)
        subset = [row for row in ROWS if row["business_date"] == partition]
        pq.write_table(pa.Table.from_pylist(subset, schema=SCHEMA), folder / "part-000.parquet")
    return partitions


def read_s3_representation(root: Path) -> list[dict]:
    rows: list[dict] = []
    for file in sorted(root.glob("p_*/*.parquet")):
        rows.extend(pq.read_table(file).to_pylist())
    return rows


def relation_rows(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    result = con.execute(sql)
    columns = [item[0] for item in result.description]
    return [dict(zip(columns, row)) for row in result.fetchall()]


def read_athena_equivalent(con: duckdb.DuckDBPyConnection, root: Path) -> list[dict]:
    pattern = (root / "p_*" / "*.parquet").as_posix()
    return relation_rows(con, f"""
        select transaction_id, business_date, amount, semantic_state, status, is_synthetic
        from read_parquet('{pattern}')
        order by transaction_id
    """)


def load_redshift_equivalent(con: duckdb.DuckDBPyConnection, root: Path) -> list[dict]:
    pattern = (root / "p_*" / "*.parquet").as_posix()
    con.execute("drop table if exists redshift_fact_transaction")
    con.execute(f"""
        create table redshift_fact_transaction as
        select transaction_id, business_date, amount, semantic_state, status, is_synthetic
        from read_parquet('{pattern}')
    """)
    return relation_rows(con, "select * from redshift_fact_transaction order by transaction_id")


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="p09-part28-") as tmp:
        storage = Path(tmp) / "s3"
        storage.mkdir(parents=True, exist_ok=True)
        partitions = write_partitioned_parquet(storage)
        con = duckdb.connect()
        engine_rows = {
            "s3_parquet": read_s3_representation(storage),
            "athena_equivalent": read_athena_equivalent(con, storage),
            "redshift_equivalent": load_redshift_equivalent(con, storage),
        }
        manifests = {engine: partitions for engine in engine_rows}
        result = reconcile_engines(engine_rows, POLICY, manifests)
        result.update({
            "part": 28,
            "runtime": "actual_local_compatible_cross_engine",
            "pyarrow_version": pa.__version__,
            "duckdb_version": duckdb.__version__,
            "partition_count": len(partitions),
            "storage_files": len(list(storage.glob("p_*/*.parquet"))),
        })
        out = ROOT / "evidence" / "part-28" / "cross_engine_runtime.json"
        out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        print(json.dumps(result, indent=2, default=str))
        return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
