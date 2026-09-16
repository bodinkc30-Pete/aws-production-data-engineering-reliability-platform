-- Part 27 Redshift materialized-view candidates.
-- Candidate A is deliberately simple to preserve incremental-refresh eligibility.
create materialized view if not exists mart.mv_financial_daily
backup no
auto refresh no
as
select
    date_key,
    count(*) as transaction_count,
    sum(amount) as transaction_amount,
    min(amount) as min_amount,
    max(amount) as max_amount
from core.fact_transaction
group by date_key;

-- Freshness is explicit. AUTO REFRESH can be enabled only after workload/cost review.
alter materialized view mart.mv_financial_daily auto refresh no;

-- Manual controlled refresh after publication/reconciliation succeeds.
refresh materialized view mart.mv_financial_daily;

-- A fresh MV can participate in automatic query rewrite.
-- Explicit MV reads must still be freshness-aware because stored contents may be stale.
