# Part 32 — OpenLineage / Metadata Impact Analysis

## Goal
Make upstream/downstream change impact visible across real Project 09 dbt pipelines and models.

## Runtime basis
- OpenLineage specification/client: 1.53.0.
- Input metadata: tracked dbt `manifest.json` and `catalog.json` from Part 25.
- Actual local runtime serializes OpenLineage RunEvents and DatasetEvents; no remote lineage service is required.
- Dataset relationships use explicit Lineage facets rather than inferred Cartesian input/output edges.

## Graph contract
The current graph is `raw_orders/raw_customers -> stg_* -> int_order_enriched -> fct_orders -> retail_order_reporting`.
Ownership is mandatory for every represented source, model and exposure.
Missing edges, orphan models and stale metadata block impact approval.

## Field-level impact
Field lineage is emitted only where the repository SQL provides evidence. For example, `raw_orders.amount` flows through `stg_orders.amount`, then to both `int_order_enriched.amount` and conditional `paid_amount`, and finally to the mart.
No field dependency is invented when the mapping cannot be proven.

## Change-impact walkthrough
A proposed rename `raw_orders.amount -> order_amount` is evaluated against the actual graph.
The report identifies affected staging/intermediate/mart fields plus the reporting exposure and returns `BLOCK_UNTIL_CONTRACT_AND_CONSUMERS_UPDATED`.

## Failure behavior
- Missing lineage edge: detected by expected-vs-observed graph validation.
- Renamed field: downstream field and dataset impact is enumerated.
- Orphan model: non-source model with no edges is blocked.
- Stale metadata: impact approval is blocked when metadata age exceeds 24 hours.

## Truth boundary
This Part proves actual local metadata/runtime behavior with OpenLineage Python 1.53.0 over real dbt artifacts. It does not claim an authenticated AWS lineage service or a deployed lineage backend.

## Reproducible artifact build
`target/` is intentionally git-ignored. Part 32 therefore rebuilds dbt artifacts from tracked seeds, models, tests and profiles before both the lineage policy job and the global regression job.
The preparation sequence is `dbt seed -> dbt run -> dbt test -> dbt docs generate` using `dbt-duckdb==1.11.0`; lineage validation never depends on a developer workstation's stale `target/` directory.
