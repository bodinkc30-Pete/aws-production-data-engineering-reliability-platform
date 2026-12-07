"""Local Parquet-to-DuckDB acceptance, not an AWS runtime test."""
from decimal import Decimal
import csv
from pathlib import Path

import duckdb
import pytest

from src.warehouse.curated_handoff import load_curated, write_curated

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def rows():
    with (ROOT / "data/part-01/golden/vending_sales.csv").open(newline="", encoding="utf-8-sig") as f:
        return [{"sale_id": r["sale_id"], "machine_id": r["machine_id"], "amount": Decimal(r["amount"])} for r in csv.DictReader(f)]


@pytest.fixture
def con():
    with duckdb.connect() as db:
        yield db


def test_load_replay_and_backfill(tmp_path, con, rows):
    batch = tmp_path / "initial"
    write_curated(batch, rows)
    assert load_curated(con, batch) == {"rows": 2, "inserted": 2, "replayed": 0, "amount": "300.00", "status": "PASS"}
    assert load_curated(con, batch)["inserted"] == 0
    late = tmp_path / "late"
    write_curated(late, [{"sale_id": "LATE001", "machine_id": "MACHINE001", "amount": Decimal("50.00")}])
    assert load_curated(con, late)["inserted"] == 1
    assert con.execute("SELECT count(*), sum(amount) FROM curated_sales").fetchone() == (3, Decimal("350.00"))


def test_failure_rollback_and_rerun(tmp_path, con, rows):
    batch = tmp_path / "initial"
    write_curated(batch, rows)
    with pytest.raises(RuntimeError, match="INJECTED_LOAD_FAILURE"):
        load_curated(con, batch, inject_failure=True)
    assert con.execute("SELECT count(*) FROM curated_sales").fetchone() == (0,)
    assert load_curated(con, batch)["inserted"] == 2


def test_tampered_parquet(tmp_path, con, rows):
    batch = tmp_path / "initial"
    write_curated(batch, rows)
    with (batch / "sales.parquet").open("ab") as f:
        f.write(b"tampered")
    with pytest.raises(ValueError, match="HASH_MISMATCH"):
        load_curated(con, batch)


def test_conflicting_replay(tmp_path, con, rows):
    batch = tmp_path / "initial"
    write_curated(batch, rows)
    load_curated(con, batch)
    conflict = tmp_path / "conflict"
    write_curated(conflict, [{**rows[0], "amount": Decimal("999.00")}])
    with pytest.raises(ValueError, match="CONFLICTING_REPLAY"):
        load_curated(con, conflict)
    assert con.execute("SELECT sum(amount) FROM curated_sales").fetchone()[0] == Decimal("300.00")


def test_duplicate_key_rejected(tmp_path, con, rows):
    batch = tmp_path / "duplicate"
    write_curated(batch, rows + rows[:1])
    with pytest.raises(ValueError, match="INVALID_CURATED_ROW"):
        load_curated(con, batch)


def test_null_amount_rejected(tmp_path, con, rows):
    batch = tmp_path / "null"
    write_curated(batch, [{**rows[0], "amount": None}])
    with pytest.raises(ValueError, match="INVALID_CURATED_ROW"):
        load_curated(con, batch)
