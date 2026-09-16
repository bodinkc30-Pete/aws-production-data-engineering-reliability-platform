from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import json
from typing import Any, Iterable
from uuid import NAMESPACE_URL, uuid5


@dataclass(frozen=True)
class Edge:
    upstream: str
    downstream: str


@dataclass(frozen=True)
class FieldEdge:
    upstream: str
    upstream_field: str
    downstream: str
    downstream_field: str
    transformation: str


@dataclass
class LineageGraph:
    nodes: dict[str, dict[str, Any]]
    edges: set[Edge]
    field_edges: list[FieldEdge]
    generated_at: str
def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _catalog_names(catalog: dict[str, Any]) -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    for group in ("nodes", "sources"):
        for unique_id, item in catalog.get(group, {}).items():
            meta = item.get("metadata", {})
            schema = meta.get("schema") or "unknown"
            name = meta.get("name") or unique_id.rsplit(".", 1)[-1]
            out[unique_id] = (schema, name)
    return out


def _node_kind(unique_id: str) -> str:
    if unique_id.startswith("source."):
        return "SOURCE"
    if unique_id.startswith("model."):
        return "MODEL"
    if unique_id.startswith("exposure."):
        return "EXPOSURE"
    return "OTHER"


def _dataset_name(unique_id: str, names: dict[str, tuple[str, str]]) -> str:
    if unique_id in names:
        schema, name = names[unique_id]
        return f"{schema}.{name}"
    if unique_id.startswith("exposure."):
        return unique_id.rsplit(".", 1)[-1]
    return unique_id
def load_dbt_lineage(
    manifest_path: Path,
    catalog_path: Path,
    contract_path: Path,
) -> LineageGraph:
    manifest = _load_json(manifest_path)
    catalog = _load_json(catalog_path)
    contract = _load_json(contract_path)
    names = _catalog_names(catalog)
    owners = contract["owners"]
    nodes: dict[str, dict[str, Any]] = {}
    edges: set[Edge] = set()

    for group in ("sources", "nodes", "exposures"):
        for unique_id, item in manifest.get(group, {}).items():
            if group == "nodes" and not unique_id.startswith("model."):
                continue
            nodes[unique_id] = {
                "unique_id": unique_id,
                "kind": _node_kind(unique_id),
                "dataset_name": _dataset_name(unique_id, names),
                "owner": owners.get(unique_id),
            }
            for parent in item.get("depends_on", {}).get("nodes", []):
                if parent.startswith(("source.", "model.")):
                    edges.add(Edge(parent, unique_id))

    field_edges = [FieldEdge(*edge) for edge in contract.get("field_edges", [])]
    return LineageGraph(nodes, edges, field_edges, manifest["metadata"]["generated_at"])
def descendants(graph: LineageGraph, start: str) -> list[str]:
    out: list[str] = []
    seen = {start}
    frontier = [start]
    while frontier:
        current = frontier.pop(0)
        children = sorted(e.downstream for e in graph.edges if e.upstream == current)
        for child in children:
            if child not in seen:
                seen.add(child)
                out.append(child)
                frontier.append(child)
    return out


def field_descendants(graph: LineageGraph, start: str, field: str) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    seen = {(start, field)}
    frontier = [(start, field)]
    while frontier:
        node, col = frontier.pop(0)
        for edge in graph.field_edges:
            if edge.upstream == node and edge.upstream_field == col:
                key = (edge.downstream, edge.downstream_field)
                if key not in seen:
                    seen.add(key)
                    result.append({
                        "dataset": edge.downstream,
                        "field": edge.downstream_field,
                        "transformation": edge.transformation,
                    })
                    frontier.append(key)
    return result


def metadata_age_hours(generated_at: str, now: datetime) -> float:
    generated = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return max(0.0, (now.astimezone(timezone.utc) - generated).total_seconds() / 3600.0)
def validate_graph(graph: LineageGraph, max_age_hours: float, now: datetime) -> dict[str, Any]:
    missing_owners = sorted(k for k, v in graph.nodes.items() if not v.get("owner"))
    incoming = {node: 0 for node in graph.nodes}
    outgoing = {node: 0 for node in graph.nodes}
    for edge in graph.edges:
        incoming[edge.downstream] = incoming.get(edge.downstream, 0) + 1
        outgoing[edge.upstream] = outgoing.get(edge.upstream, 0) + 1
    orphans = sorted(
        node for node, meta in graph.nodes.items()
        if meta["kind"] == "MODEL" and incoming.get(node, 0) == 0 and outgoing.get(node, 0) == 0
    )
    age = metadata_age_hours(graph.generated_at, now)
    return {
        "missing_owners": missing_owners,
        "orphan_models": orphans,
        "metadata_age_hours": round(age, 4),
        "metadata_stale": age > max_age_hours,
        "passed": not missing_owners and not orphans and age <= max_age_hours,
    }


def missing_edges(expected: Iterable[Edge], observed: Iterable[Edge]) -> list[dict[str, str]]:
    observed_set = set(observed)
    return [
        {"upstream": e.upstream, "downstream": e.downstream}
        for e in sorted(set(expected) - observed_set, key=lambda x: (x.upstream, x.downstream))
    ]


def change_impact_report(graph: LineageGraph, dataset: str, field: str, renamed_to: str) -> dict[str, Any]:
    field_impacts = field_descendants(graph, dataset, field)
    datasets = descendants(graph, dataset)
    return {
        "change_type": "RENAMED_FIELD",
        "source_dataset": dataset,
        "source_field": field,
        "renamed_to": renamed_to,
        "affected_fields": field_impacts,
        "affected_datasets": datasets,
        "approval": "BLOCK_UNTIL_CONTRACT_AND_CONSUMERS_UPDATED" if field_impacts else "REVIEW",
    }
def _dataset_ref(graph: LineageGraph, node: str, namespace: str, producer: str) -> dict[str, Any]:
    meta = graph.nodes[node]
    return {
        "namespace": namespace,
        "name": meta["dataset_name"],
        "facets": {
            "ownership": {
                "_producer": producer,
                "_schemaURL": "https://openlineage.io/spec/facets/1-0-0/OwnershipDatasetFacet.json",
                "owners": [{"name": meta["owner"], "type": "MAINTAINER"}],
            }
        },
    }


def _field_lineage_for_output(graph: LineageGraph, output_node: str, namespace: str) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for edge in graph.field_edges:
        if edge.downstream != output_node:
            continue
        entry = fields.setdefault(edge.downstream_field, {"inputs": []})
        transform_type = "DIRECT" if edge.transformation in {"IDENTITY", "CAST", "NORMALIZE"} else "INDIRECT"
        entry["inputs"].append({
            "namespace": namespace,
            "name": graph.nodes[edge.upstream]["dataset_name"],
            "type": "DATASET",
            "field": edge.upstream_field,
            "transformations": [{
                "type": transform_type,
                "subtype": edge.transformation,
                "masking": False,
            }],
        })
    return fields
def build_run_event(
    graph: LineageGraph,
    output_node: str,
    *,
    event_time: str,
    producer: str,
    job_namespace: str,
    dataset_namespace: str,
) -> dict[str, Any]:
    inputs = sorted(e.upstream for e in graph.edges if e.downstream == output_node)
    output = _dataset_ref(graph, output_node, dataset_namespace, producer)
    fields = _field_lineage_for_output(graph, output_node, dataset_namespace)
    lineage_facet = {
        "_producer": producer,
        "_schemaURL": "https://openlineage.io/spec/facets/1-0-0/LineageFacet.json#/$defs/LineageDatasetFacet",
        "inputs": [
            {"namespace": dataset_namespace, "name": graph.nodes[node]["dataset_name"], "type": "DATASET"}
            for node in inputs
        ],
        "fields": fields,
    }
    output["facets"]["lineage"] = lineage_facet
    run_id = str(uuid5(NAMESPACE_URL, f"{job_namespace}:{output_node}:{event_time}"))
    return {
        "eventTime": event_time,
        "eventType": "COMPLETE",
        "producer": producer,
        "schemaURL": "https://openlineage.io/spec/2-0-2/OpenLineage.json#/$defs/RunEvent",
        "run": {"runId": run_id},
        "job": {"namespace": job_namespace, "name": output_node, "facets": {}},
        "inputs": [_dataset_ref(graph, node, dataset_namespace, producer) for node in inputs],
        "outputs": [output],
    }
def attach_job_lineage(event: dict[str, Any], graph: LineageGraph, output_node: str, dataset_namespace: str, producer: str) -> dict[str, Any]:
    inputs = sorted(e.upstream for e in graph.edges if e.downstream == output_node)
    event["job"]["facets"]["lineage"] = {
        "_producer": producer,
        "_schemaURL": "https://openlineage.io/spec/facets/1-0-0/LineageFacet.json#/$defs/LineageJobFacet",
        "entries": [{
            "namespace": dataset_namespace,
            "name": graph.nodes[output_node]["dataset_name"],
            "type": "DATASET",
            "inputs": [
                {"namespace": dataset_namespace, "name": graph.nodes[node]["dataset_name"], "type": "DATASET"}
                for node in inputs
            ],
        }],
    }
    return event


def build_dataset_event(
    graph: LineageGraph,
    node: str,
    *,
    event_time: str,
    producer: str,
    dataset_namespace: str,
) -> dict[str, Any]:
    dataset = _dataset_ref(graph, node, dataset_namespace, producer)
    parents = sorted(e.upstream for e in graph.edges if e.downstream == node)
    dataset["facets"]["lineage"] = {
        "_producer": producer,
        "_schemaURL": "https://openlineage.io/spec/facets/1-0-0/LineageFacet.json#/$defs/LineageDatasetFacet",
        "inputs": [{"namespace": dataset_namespace, "name": graph.nodes[p]["dataset_name"], "type": "DATASET"} for p in parents],
        "fields": _field_lineage_for_output(graph, node, dataset_namespace),
    }
    return {
        "eventTime": event_time,
        "producer": producer,
        "schemaURL": "https://openlineage.io/spec/2-0-2/OpenLineage.json#/$defs/DatasetEvent",
        "dataset": dataset,
    }
