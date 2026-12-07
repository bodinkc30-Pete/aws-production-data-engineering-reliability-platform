"""Run a bounded synthetic warehouse incident drill, entirely offline."""
import csv
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import sys
import tempfile
import uuid

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.monitoring.incident_ops import classify_retry
from src.warehouse.curated_handoff import load_curated, write_curated

RUN_ID = "p07-local-" + uuid.uuid4().hex[:12]


def emit(event, **fields):
    print(json.dumps({"run_id": RUN_ID, "utc": datetime.now(timezone.utc).isoformat(), "event": event, **fields}), flush=True)


def main():
    with (ROOT / "data/part-01/golden/vending_sales.csv").open(newline="", encoding="utf-8-sig") as f:
        rows = [{"sale_id": r["sale_id"], "machine_id": r["machine_id"], "amount": Decimal(r["amount"])} for r in csv.DictReader(f)]
    with tempfile.TemporaryDirectory(prefix="p07-ops-") as tmp:
        root = Path(tmp)
        batch = root / "initial"
        write_curated(batch, rows)
        database = root / "warehouse.duckdb"
        emit("START", mode="LOCAL_SYNTHETIC", input_rows=len(rows))
        with duckdb.connect(str(database)) as con:
            try:
                load_curated(con, batch, inject_failure=True)
            except RuntimeError as exc:
                if str(exc) != "INJECTED_LOAD_FAILURE":
                    raise
                count = con.execute("SELECT count(*) FROM curated_sales").fetchone()[0]
                assert count == 0
                policy = classify_retry("DB_UNAVAILABLE")
                emit("ALERT_LOCAL", attempt=1, error=str(exc), fault_model="DB_UNAVAILABLE", rolled_back_rows=count, retryable=policy["retryable"], max_retries=policy["max_retries"])
            else:
                raise AssertionError("Expected injected failure")
        assert policy["retryable"] and policy["max_retries"] >= 1
        with duckdb.connect(str(database)) as con:
            emit("RETRY_RECOVERED", attempt=2, **load_curated(con, batch))
            replay = load_curated(con, batch)
            assert replay["inserted"] == 0
            emit("RERUN", **replay)
            late = root / "late"
            write_curated(late, [{"sale_id": "LATE001", "machine_id": "MACHINE001", "amount": Decimal("50.00")}])
            emit("BACKFILL", **load_curated(con, late))
            conflict = root / "conflict"
            write_curated(conflict, [{**rows[0], "amount": Decimal("999.00")}])
            try:
                load_curated(con, conflict)
            except ValueError as exc:
                if str(exc) != "CONFLICTING_REPLAY":
                    raise
                decision = classify_retry("RECONCILIATION_MISMATCH")
                assert not decision["retryable"]
                emit("ALERT_LOCAL", error=str(exc), **decision)
            else:
                raise AssertionError("Expected conflicting replay rejection")
            count, total = con.execute("SELECT count(*), sum(amount) FROM curated_sales").fetchone()
            assert (count, total) == (3, Decimal("350.00"))
            emit("VERIFIED", rows=count, total=str(total), status="PASS", cloud_calls=0)


if __name__ == "__main__":
    main()
