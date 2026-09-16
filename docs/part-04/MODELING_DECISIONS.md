# Part 4 — Redshift Warehouse & Data Modeling Decisions

## Grain and model strategy

The warehouse uses explicit dimensional grains rather than treating every source row as the same business event. Retail/vending and financial-extension models share `dim_date` but otherwise keep domain-specific facts clear.

`fact_order_item` is one source order row. `fact_shop_daily` and `fact_campaign_daily` are daily aggregates. `fact_vending_sale` is one vending sale. `fact_vending_event` is one machine event. `fact_transaction`, `fact_payment`, and `fact_settlement` preserve the financial lifecycle as separate facts rather than merging states into one row.

## Truth-preserving choices

`dim_store` is derived only from observed `shop_id` values because there is no separate store master source. No store name, address, or geography is invented.

`dim_branch` contains an explicit `N/A` member with `SOURCE_NOT_PROVIDED_NO_BRANCH_INVENTED`. The project does not infer or fabricate bank branches.

`fact_inventory_movement` is required by the target model, but the available source is an inventory snapshot. Records therefore carry `movement_type=SNAPSHOT` and `source_status=SNAPSHOT_DERIVED_NOT_TRUE_MOVEMENT` so a snapshot is not misrepresented as an actual movement event.

`fact_deposit_balance` is sourced from deposit events, not a full deposit ledger. It carries `DEPOSIT_EVENT_AS_POSITION_NOT_LEDGER_BALANCE` to preserve that limitation.

## Keys and constraints

Surrogate identity keys are used for reusable dimensions. Source business identifiers remain in each dimension/fact for reconciliation and traceability. Redshift informational PK declarations are design metadata; correctness is enforced by explicit SQL validation, reconciliation, and later Data QA rather than assuming the warehouse engine enforces relational integrity.

## Staging and conversion

All 23 source CSVs first land in `staging` as strings. Numeric/date/timestamp conversion occurs with `TRY_CAST` during core transforms so a malformed value can become detectable NULL rather than aborting COPY or being silently coerced to zero.

COPY uses `BLANKSASNULL`, `EMPTYASNULL`, and `TRIMBLANKS`. Missing values remain missing. Legitimate zero values remain numeric zero after `TRY_CAST`.

## Marts

`mart.daily_commerce` supports orders/revenue/ad-spend/ROAS. `mart.vending_daily` supports machine sales and active-machine summaries. `mart.financial_daily` separates transaction, payment, and settlement measures. `mart.creator_payment_summary` supports creator compensation analysis.

## Audit and publication gate

`audit.ctl_pipeline_run` records warehouse builds. `audit.ctl_reconciliation` stores source-vs-target checks. `audit.ctl_publication_gate` marks the warehouse `BLOCKED` when required reconciliation fails and `PUBLISHED` only when the gate passes.

## Cost and runtime boundary

Part 4 uses Redshift Serverless only after local SQL/tests pass. Runtime is bounded to 4 RPU base/max capacity with a daily usage limit and no public endpoint. The Serverless workgroup/namespace are intended to be deleted after evidence capture unless a later Part explicitly requires them.
