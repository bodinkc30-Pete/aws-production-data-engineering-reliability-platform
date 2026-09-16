-- Part 28 Athena-side reconciliation contract (design; not executed in AWS this session).
-- Replace analytics.fact_transaction with the catalog table under test.
with normalized as (
  select
    cast(transaction_id as varchar) as transaction_id,
    cast(business_date as varchar) as business_date,
    cast(round(amount, 2) as decimal(18,2)) as amount,
    cast(semantic_state as varchar) as semantic_state,
    cast(status as varchar) as status,
    cast(is_synthetic as varchar) as is_synthetic
  from analytics.fact_transaction
), row_evidence as (
  select *,
    to_hex(sha256(to_utf8(concat(
      transaction_id, '|', business_date, '|',
      case when amount is null then '<NULL>' else cast(amount as varchar) end, '|',
      semantic_state, '|', status, '|', is_synthetic
    )))) as row_sha256
  from normalized
)
select
  count(*) as row_count,
  count(distinct transaction_id) as distinct_key_count,
  sum(amount) as amount_sum,
  sum(case when amount is null then 1 else 0 end) as null_amount_count,
  sum(case when amount = decimal '0.00' then 1 else 0 end) as zero_amount_count
from row_evidence;
