from __future__ import annotations

from datetime import timedelta

from pendulum import datetime
from airflow.sdk import DAG, Param, get_current_context, task

DAG_ID = "p09_part29_pipeline"
POOL = "p09_data_platform_pool"

DEFAULT_ARGS = {
    "owner": "p09-data-platform",
    "retries": 2,
    "retry_delay": timedelta(seconds=5),
}

with DAG(
    dag_id=DAG_ID,
    schedule="0 2 * * *",
    start_date=datetime(2026, 9, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    max_active_tasks=4,
    default_args=DEFAULT_ARGS,
    params={
        "environment": Param("dev", enum=["dev", "test", "prod"]),
        "business_date": Param("2026-09-15", type="string"),
        "run_mode": Param("scheduled", enum=["scheduled", "backfill"]),
        "failure_mode": Param("none", enum=["none", "upstream", "transient", "deterministic"]),
    },
    tags=["p09", "part29", "mwaa-compatible"],
) as dag:

    @task(task_id="validate_params", retries=0, pool=POOL)
    def validate_params() -> dict:
        context = get_current_context()
        params = context["params"]
        business_date = params["business_date"]
        if len(business_date) != 10:
            raise ValueError("business_date must be YYYY-MM-DD")
        return {
            "environment": params["environment"],
            "business_date": business_date,
            "run_mode": params["run_mode"],
            "failure_mode": params["failure_mode"],
        }

    @task(task_id="source_ready", retries=0, pool=POOL)
    def source_ready(meta: dict) -> dict:
        if meta["failure_mode"] == "upstream":
            raise RuntimeError("injected upstream source failure")
        return {**meta, "source_ready": True}

    @task(task_id="ingest", retries=2, retry_delay=timedelta(seconds=5), pool=POOL, pool_slots=2)
    def ingest(meta: dict) -> dict:
        return {**meta, "ingested_rows": 6}

    @task(task_id="transform", retries=1, pool=POOL, pool_slots=2)
    def transform(meta: dict) -> dict:
        return {**meta, "transformed_rows": meta["ingested_rows"]}

    @task(task_id="data_quality", retries=0, pool=POOL)
    def data_quality(meta: dict) -> dict:
        if meta["failure_mode"] == "deterministic":
            raise ValueError("injected deterministic data-quality failure")
        return {**meta, "dq_passed": True}

    @task(task_id="reconcile", retries=0, pool=POOL)
    def reconcile(meta: dict) -> dict:
        if meta["ingested_rows"] != meta["transformed_rows"]:
            raise ValueError("reconciliation mismatch")
        return {**meta, "reconciliation_passed": True}

    @task(task_id="publish", retries=0, pool=POOL)
    def publish(meta: dict) -> dict:
        if not meta.get("dq_passed") or not meta.get("reconciliation_passed"):
            raise ValueError("publication blocked")
        return {**meta, "publication_status": "PUBLISHED"}

    validated = validate_params()
    ready = source_ready(validated)
    ingested = ingest(ready)
    transformed = transform(ingested)
    checked = data_quality(transformed)
    reconciled = reconcile(checked)
    publish(reconciled)
