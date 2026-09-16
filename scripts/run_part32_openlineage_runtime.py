from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openlineage.client.event_v2 import Dataset, DatasetEvent, InputDataset, Job, OutputDataset, Run, RunEvent
from openlineage.client.serde import Serde

from src.metadata.lineage import (
    attach_job_lineage,
    build_dataset_event,
    build_run_event,
    change_impact_report,
    load_dbt_lineage,
    validate_graph,
)

EVIDENCE = ROOT / "evidence" / "part-32"
EVIDENCE.mkdir(parents=True, exist_ok=True)
cfg = json.loads((ROOT / "config" / "lineage_metadata.json").read_text(encoding="utf-8-sig"))
graph = load_dbt_lineage(
    ROOT / "analytics/dbt/p09_analytics/target/manifest.json",
    ROOT / "analytics/dbt/p09_analytics/target/catalog.json",
    ROOT / "config/lineage_contract.json",
)
now = datetime.now(timezone.utc)
event_time = now.isoformat().replace("+00:00", "Z")
validation = validate_graph(graph, cfg["max_metadata_age_hours"], now)


def serialize_run(raw: dict) -> dict:
    event = RunEvent(
        eventTime=raw["eventTime"], producer=raw["producer"], eventType=raw["eventType"],
        run=Run(runId=raw["run"]["runId"]),
        job=Job(namespace=raw["job"]["namespace"], name=raw["job"]["name"], facets=raw["job"]["facets"]),
        inputs=[InputDataset(namespace=x["namespace"], name=x["name"], facets=x["facets"]) for x in raw["inputs"]],
        outputs=[OutputDataset(namespace=x["namespace"], name=x["name"], facets=x["facets"]) for x in raw["outputs"]],
    )
    return Serde.to_dict(event)


def serialize_dataset(raw: dict) -> dict:
    event = DatasetEvent(
        eventTime=raw["eventTime"], producer=raw["producer"],
        dataset=Dataset(namespace=raw["dataset"]["namespace"], name=raw["dataset"]["name"], facets=raw["dataset"]["facets"]),
    )
    return Serde.to_dict(event)
model_nodes = sorted(node for node, meta in graph.nodes.items() if meta["kind"] == "MODEL")
run_events = []
dataset_events = []
for node in model_nodes:
    raw_run = build_run_event(
        graph, node, event_time=event_time, producer=cfg["producer"],
        job_namespace=cfg["job_namespace"], dataset_namespace=cfg["dataset_namespace"],
    )
    attach_job_lineage(raw_run, graph, node, cfg["dataset_namespace"], cfg["producer"])
    run_events.append(serialize_run(raw_run))
    raw_dataset = build_dataset_event(
        graph, node, event_time=event_time, producer=cfg["producer"],
        dataset_namespace=cfg["dataset_namespace"],
    )
    dataset_events.append(serialize_dataset(raw_dataset))

impact = change_impact_report(
    graph,
    "source.p09_analytics.raw.raw_orders",
    "amount",
    "order_amount",
)

graph_export = {
    "generated_at": graph.generated_at,
    "nodes": graph.nodes,
    "edges": [{"upstream": e.upstream, "downstream": e.downstream} for e in sorted(graph.edges, key=lambda x: (x.upstream, x.downstream))],
    "field_edges": [e.__dict__ for e in graph.field_edges],
}
summary = {
    "part": 32,
    "runtime": "actual_openlineage_python_1_53_0_over_real_dbt_artifacts",
    "models_emitted": len(model_nodes),
    "run_events_serialized": len(run_events),
    "dataset_events_serialized": len(dataset_events),
    "graph_nodes": len(graph.nodes),
    "graph_edges": len(graph.edges),
    "field_edges": len(graph.field_edges),
    "metadata_validation": validation,
    "change_impact_approval": impact["approval"],
    "passed": bool(validation["passed"] and run_events and dataset_events and impact["affected_fields"]),
}
(EVIDENCE / "openlineage_events.json").write_text(json.dumps({"run_events": run_events, "dataset_events": dataset_events}, indent=2), encoding="utf-8")
(EVIDENCE / "lineage_graph.json").write_text(json.dumps(graph_export, indent=2), encoding="utf-8")
(EVIDENCE / "change_impact_walkthrough.json").write_text(json.dumps(impact, indent=2), encoding="utf-8")
(EVIDENCE / "openlineage_runtime.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
raise SystemExit(0 if summary["passed"] else 1)
