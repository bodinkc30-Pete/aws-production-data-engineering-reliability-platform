from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import re

from src.metadata.lineage import (
    Edge,
    LineageGraph,
    attach_job_lineage,
    build_dataset_event,
    build_run_event,
    change_impact_report,
    descendants,
    field_descendants,
    load_dbt_lineage,
    metadata_age_hours,
    missing_edges,
    validate_graph,
)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "analytics/dbt/p09_analytics/target/manifest.json"
CATALOG = ROOT / "analytics/dbt/p09_analytics/target/catalog.json"
CONTRACT = ROOT / "config/lineage_contract.json"


def graph() -> LineageGraph:
    return load_dbt_lineage(MANIFEST, CATALOG, CONTRACT)

def test_phase2_marks_part32():
    text = (ROOT / "config/phase2.yaml").read_text(encoding="utf-8-sig")
    match = re.search(r"current_extended_part:\s*(\d+)", text)
    assert match and int(match.group(1)) >= 32


def test_real_manifest_has_expected_dataset_edges():
    g = graph()
    assert Edge("source.p09_analytics.raw.raw_orders", "model.p09_analytics.stg_orders") in g.edges
    assert Edge("model.p09_analytics.stg_orders", "model.p09_analytics.int_order_enriched") in g.edges
    assert Edge("model.p09_analytics.int_order_enriched", "model.p09_analytics.fct_orders") in g.edges
    assert Edge("model.p09_analytics.fct_orders", "exposure.p09_analytics.retail_order_reporting") in g.edges


def test_all_lineage_nodes_have_owners():
    result = validate_graph(graph(), 24, datetime(2026, 9, 15, 17, 50, tzinfo=timezone.utc))
    assert result["missing_owners"] == []


def test_real_graph_has_no_orphan_models():
    result = validate_graph(graph(), 24, datetime(2026, 9, 15, 17, 50, tzinfo=timezone.utc))
    assert result["orphan_models"] == []


def test_manifest_metadata_is_fresh_after_regeneration():
    g = graph()
    generated = datetime.fromisoformat(g.generated_at.replace("Z", "+00:00"))
    result = validate_graph(g, 24, generated + timedelta(hours=1))
    assert result["metadata_stale"] is False

def test_amount_field_impact_reaches_paid_amount_and_mart():
    impacts = field_descendants(graph(), "source.p09_analytics.raw.raw_orders", "amount")
    pairs = {(x["dataset"], x["field"]) for x in impacts}
    assert ("model.p09_analytics.stg_orders", "amount") in pairs
    assert ("model.p09_analytics.int_order_enriched", "paid_amount") in pairs
    assert ("model.p09_analytics.fct_orders", "paid_amount") in pairs


def test_status_field_impacts_conditional_paid_amount():
    impacts = field_descendants(graph(), "source.p09_analytics.raw.raw_orders", "status")
    pairs = {(x["dataset"], x["field"]) for x in impacts}
    assert ("model.p09_analytics.int_order_enriched", "paid_amount") in pairs


def test_dataset_descendants_reach_reporting_exposure():
    impacted = descendants(graph(), "source.p09_analytics.raw.raw_orders")
    assert "exposure.p09_analytics.retail_order_reporting" in impacted


def test_change_impact_report_blocks_rename_until_consumers_updated():
    report = change_impact_report(
        graph(), "source.p09_analytics.raw.raw_orders", "amount", "order_amount"
    )
    assert report["approval"] == "BLOCK_UNTIL_CONTRACT_AND_CONSUMERS_UPDATED"
    assert "model.p09_analytics.fct_orders" in report["affected_datasets"]
    assert "exposure.p09_analytics.retail_order_reporting" in report["affected_datasets"]


def test_missing_lineage_edge_is_detected():
    g = graph()
    removed = Edge("model.p09_analytics.int_order_enriched", "model.p09_analytics.fct_orders")
    observed = set(g.edges) - {removed}
    assert missing_edges(g.edges, observed) == [{"upstream": removed.upstream, "downstream": removed.downstream}]

def test_stale_lineage_metadata_is_detected():
    g = graph()
    generated = datetime.fromisoformat(g.generated_at.replace("Z", "+00:00"))
    result = validate_graph(g, 1, generated + timedelta(hours=2))
    assert result["metadata_stale"] is True
    assert result["passed"] is False


def test_orphan_model_is_detected():
    g = graph()
    g.nodes["model.p09_analytics.orphan"] = {
        "unique_id": "model.p09_analytics.orphan",
        "kind": "MODEL",
        "dataset_name": "marts.orphan",
        "owner": "analytics-engineering",
    }
    result = validate_graph(g, 24, datetime(2026, 9, 15, 17, 50, tzinfo=timezone.utc))
    assert "model.p09_analytics.orphan" in result["orphan_models"]


def test_missing_owner_is_detected():
    g = graph()
    g.nodes["model.p09_analytics.fct_orders"]["owner"] = None
    result = validate_graph(g, 24, datetime(2026, 9, 15, 17, 50, tzinfo=timezone.utc))
    assert "model.p09_analytics.fct_orders" in result["missing_owners"]


def test_metadata_age_hours_is_non_negative():
    g = graph()
    generated = datetime.fromisoformat(g.generated_at.replace("Z", "+00:00"))
    age = metadata_age_hours(g.generated_at, generated + timedelta(hours=15))
    assert age == 15.0


def test_run_event_has_explicit_inputs_output_and_ownership():
    g = graph()
    event = build_run_event(
        g, "model.p09_analytics.fct_orders",
        event_time="2026-09-15T17:50:00Z", producer="https://example.com/p09",
        job_namespace="p09://dbt/jobs", dataset_namespace="p09://analytics",
    )
    assert event["eventType"] == "COMPLETE"
    assert event["inputs"][0]["facets"]["ownership"]["owners"]
    assert event["outputs"][0]["name"] == "marts.fct_orders"

def test_job_lineage_facet_uses_explicit_target_entry():
    g = graph()
    event = build_run_event(
        g, "model.p09_analytics.int_order_enriched",
        event_time="2026-09-15T17:50:00Z", producer="https://example.com/p09",
        job_namespace="p09://dbt/jobs", dataset_namespace="p09://analytics",
    )
    attach_job_lineage(event, g, "model.p09_analytics.int_order_enriched", "p09://analytics", "https://example.com/p09")
    entries = event["job"]["facets"]["lineage"]["entries"]
    assert len(entries) == 1
    assert len(entries[0]["inputs"]) == 2


def test_dataset_event_contains_field_lineage():
    event = build_dataset_event(
        graph(), "model.p09_analytics.fct_orders",
        event_time="2026-09-15T17:50:00Z", producer="https://example.com/p09",
        dataset_namespace="p09://analytics",
    )
    fields = event["dataset"]["facets"]["lineage"]["fields"]
    assert "amount" in fields
    assert "paid_amount" in fields


def test_field_lineage_does_not_invent_unmapped_field():
    event = build_dataset_event(
        graph(), "model.p09_analytics.fct_orders",
        event_time="2026-09-15T17:50:00Z", producer="https://example.com/p09",
        dataset_namespace="p09://analytics",
    )
    assert "order_ts" not in event["dataset"]["facets"]["lineage"]["fields"]


def test_config_pins_openlineage_153():
    import json
    cfg = json.loads((ROOT / "config/lineage_metadata.json").read_text(encoding="utf-8-sig"))
    assert cfg["openlineage_spec_version"] == "1.53.0"
    assert cfg["persistent_resources_created"] is False
