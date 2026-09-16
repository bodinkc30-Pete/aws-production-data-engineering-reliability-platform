from __future__ import annotations

import json
import os
import sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airflow import __version__ as airflow_version
from airflow.models import DagBag

from src.orchestration.mwaa_compat import validate_operator_imports

OUT = ROOT / "evidence" / "part-29" / "airflow_parse_runtime.json"
DAG_ID = "p09_part29_pipeline"

bag = DagBag(dag_folder=str(ROOT / "dags"))
dag = bag.get_dag(DAG_ID)
errors = {str(k): str(v) for k, v in bag.import_errors.items()}
operator_imports = validate_operator_imports()
required_tasks = {"validate_params", "source_ready", "ingest", "transform", "data_quality", "reconcile", "publish"}
payload = {
    "part": 29,
    "platform": os.name,
    "airflow_version": airflow_version,
    "amazon_provider_version": version("apache-airflow-providers-amazon"),
    "dag_found": dag is not None,
    "dag_import_errors": errors,
    "task_ids": sorted(dag.task_ids) if dag else [],
    "max_active_runs": dag.max_active_runs if dag else None,
    "max_active_tasks": dag.max_active_tasks if dag else None,
    "schedule": str(dag.schedule) if dag else None,
    "operator_imports": operator_imports,
}
payload["passed"] = all(
    [
        payload["airflow_version"] == "3.3.1",
        payload["amazon_provider_version"] == "9.34.0",
        payload["dag_found"],
        not payload["dag_import_errors"],
        required_tasks.issubset(set(payload["task_ids"])),
        payload["max_active_runs"] == 1,
        payload["max_active_tasks"] == 4,
        len(payload["operator_imports"]) == 4,
    ]
)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
print(json.dumps(payload, indent=2))
raise SystemExit(0 if payload["passed"] else 1)


