"""Local-only curated Parquet handoff; no AWS SDK or network calls."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

SCHEMA = pa.schema([
    ("sale_id", pa.string()),
    ("machine_id", pa.string()),
    ("amount", pa.decimal128(18, 2)),
])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_curated(folder, rows):
    """Produce an immutable single-file synthetic batch in a new folder."""
    folder.mkdir(parents=True, exist_ok=False)
    table = pa.Table.from_pylist(rows, schema=SCHEMA)
    path = folder / "sales.parquet"
    pq.write_table(table, path)
    manifest = {"sha256": digest(path), "rows": table.num_rows}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def load_curated(con, folder, *, inject_failure=False):
    """Verify exact object, validate content, and atomically load by key."""
    path = folder / "sales.parquet"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["sha256"] != digest(path):
        raise ValueError("HASH_MISMATCH")
    table = pq.read_table(path)
    if table.schema != SCHEMA or table.num_rows != manifest["rows"] or table.num_rows == 0:
        raise ValueError("SCHEMA_OR_COUNT_MISMATCH")
    rows = table.to_pylist()
    ids = set()
    for row in rows:
        key, machine, amount = row["sale_id"], row["machine_id"], row["amount"]
        if not key or not key.strip() or not machine or not machine.strip() or key in ids or amount is None or amount < Decimal(0):
            raise ValueError("INVALID_CURATED_ROW")
        ids.add(key)
    con.execute("CREATE TABLE IF NOT EXISTS curated_sales (sale_id VARCHAR PRIMARY KEY, machine_id VARCHAR NOT NULL, amount DECIMAL(18,2) NOT NULL)")
    con.execute("BEGIN TRANSACTION")
    inserted = 0
    try:
        for row in rows:
            values = (row["sale_id"], row["machine_id"], row["amount"])
            existing = con.execute("SELECT sale_id, machine_id, amount FROM curated_sales WHERE sale_id = ?", [values[0]]).fetchone()
            if existing is not None:
                if existing != values:
                    raise ValueError("CONFLICTING_REPLAY")
            else:
                con.execute("INSERT INTO curated_sales VALUES (?, ?, ?)", values)
                inserted += 1
            if inject_failure:
                raise RuntimeError("INJECTED_LOAD_FAILURE")
        for row in rows:
            actual = con.execute("SELECT machine_id, amount FROM curated_sales WHERE sale_id = ?", [row["sale_id"]]).fetchone()
            if actual != (row["machine_id"], row["amount"]):
                raise ValueError("RECONCILIATION_FAILED")
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise
    return {"rows": len(rows), "inserted": inserted, "replayed": len(rows) - inserted, "amount": str(sum(r["amount"] for r in rows)), "status": "PASS"}
