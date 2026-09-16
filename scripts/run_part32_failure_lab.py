from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.metadata.lineage import Edge, change_impact_report, load_dbt_lineage, missing_edges, validate_graph

EVIDENCE = ROOT / "evidence" / "part-32"
EVIDENCE.mkdir(parents=True, exist_ok=True)
graph = load_dbt_lineage(
    ROOT / "analytics/dbt/p09_analytics/target/manifest.json",
    ROOT / "analytics/dbt/p09_analytics/target/catalog.json",
    ROOT / "config/lineage_contract.json",
)
removed = Edge("model.p09_analytics.int_order_enriched", "model.p09_analytics.fct_orders")
missing_edge_result = missing_edges(graph.edges, set(graph.edges) - {removed})

rename_report = change_impact_report(
    graph,
    "source.p09_analytics.raw.raw_orders",
    "amount",
    "order_amount",
)
orphan_graph = deepcopy(graph)
orphan_graph.nodes["model.p09_analytics.unlinked_model"] = {
    "unique_id": "model.p09_analytics.unlinked_model",
    "kind": "MODEL",
    "dataset_name": "marts.unlinked_model",
    "owner": "analytics-engineering",
}
orphan_result = validate_graph(
    orphan_graph, 24, datetime(2026, 9, 15, 17, 50, tzinfo=timezone.utc)
)
stale_graph = deepcopy(graph)
stale_graph.generated_at = "2026-09-10T00:00:00Z"
stale_result = validate_graph(
    stale_graph, 24, datetime(2026, 9, 15, 17, 50, tzinfo=timezone.utc)
)

result = {
    "part": 32,
    "missing_lineage_edge": {
        "detected": missing_edge_result == [{"upstream": removed.upstream, "downstream": removed.downstream}],
        "details": missing_edge_result,
    },
    "renamed_field": {
        "detected": rename_report["approval"] == "BLOCK_UNTIL_CONTRACT_AND_CONSUMERS_UPDATED",
        "affected_datasets": rename_report["affected_datasets"],
        "affected_fields": rename_report["affected_fields"],
    },
    "orphan_model": {
        "detected": "model.p09_analytics.unlinked_model" in orphan_result["orphan_models"],
        "orphan_models": orphan_result["orphan_models"],
    },
    "stale_lineage_metadata": {
        "detected": stale_result["metadata_stale"] is True,
        "metadata_age_hours": stale_result["metadata_age_hours"],
    },
}
result["passed"] = all(section["detected"] for key, section in result.items() if key not in {"part", "passed"})
(EVIDENCE / "failure_lab.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
(EVIDENCE / "change_impact_walkthrough.json").write_text(json.dumps(rename_report, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["passed"] else 1)
