# Part 25 — dbt Core Transformation, Tests & Documentation

## Runtime boundary
This Part executes dbt Core against DuckDB locally. It is an actual dbt runtime proof, not a deterministic simulation. It does not claim AWS-hosted dbt execution or create persistent AWS resources.

## Model architecture
The project uses four dependency-linked models across three analytics-engineering layers:
- `staging.stg_customers` and `staging.stg_orders` read declared raw sources.
- `intermediate.int_order_enriched` joins staging models and derives paid amount.
- `marts.fct_orders` exposes the analytics-ready fact model.

`source()` and `ref()` calls are retained in `manifest.json`, and the downstream exposure `retail_order_reporting` documents the consumer side of lineage.

## Tests
Generic tests cover `unique`, `not_null`, and `relationships`. Singular SQL tests enforce non-negative order amount and the accepted order-status domain.

## Failure behavior
The failure lab clones the good DuckDB database so defects are isolated:
- duplicate `order_id` must fail the uniqueness test;
- NULL `order_id` must fail the not-null test;
- orphan `customer_id` must fail the relationship test;
- removing `customer_id` from the raw source must make `dbt run --select stg_orders` fail.

After all four injected failures, the untouched good-path database must still pass `dbt test`.

## Runtime evidence
The local proof runs `dbt debug`, `dbt seed`, `dbt run`, `dbt test`, `dbt docs generate`, and `dbt build`. Generated target/log/database artifacts are ignored; selected manifest, catalog, command output, lineage summary, and failure evidence are retained under `evidence/part-25/`.

## CI
GitHub Actions job `dbt-analytics-policy` installs `dbt-duckdb==1.11.0`, executes seed/run/test/docs on Python 3.12, runs Part 25 structural tests and the injected-failure lab, then validates policy evidence.

## Claim boundary
Safe claim: actual local dbt Core + DuckDB execution with documented models, tests, docs, lineage and remote CI proof. No authenticated AWS dbt runtime is claimed.

## Seed/build ordering note
Because the portfolio raw sources are represented by local dbt seed fixtures, a completely empty DuckDB must run dbt seed before source-backed models. Final proof therefore uses seed -> run -> test -> docs, and the optional aggregate build proof runs after seed with the seed resource excluded to avoid a source/seed startup race.
