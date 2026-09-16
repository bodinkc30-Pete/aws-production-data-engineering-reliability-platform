-- Compare base-table aggregation and MV access. EXPLAIN cost is relative, not wall-clock time.
explain
select date_key, count(*) as transaction_count, sum(amount) as transaction_amount
from core.fact_transaction
group by date_key;

explain
select date_key, transaction_count, transaction_amount
from mart.mv_financial_daily;

-- Check MV metadata/refresh type and state before treating the MV as fresh.
select * from stv_mv_info where name = 'mv_financial_daily';

-- Keep measured elapsed/queue/execution evidence from SYS_QUERY_HISTORY separately from EXPLAIN.
