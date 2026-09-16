-- Part 28 Redshift-side reconciliation contract (design; not executed in AWS this session).
-- Canonical field order must remain identical to the cross-engine Python contract.
with normalized as (
  select
    cast(transaction_id as varchar(128)) as transaction_id,
    cast(business_date as varchar(32)) as business_date,
    cast(round(amount, 2) as decimal(18,2)) as amount,
    cast(semantic_state as varchar(64)) as semantic_state,
    cast(status as varchar(64)) as status,
    cast(is_synthetic as varchar(8)) as is_synthetic
  from core.fact_transaction_recon
), row_evidence as (
  select *,
    sha2(
      transaction_id || '|' || business_date || '|' ||
      case when amount is null then '<NULL>' else cast(amount as varchar(64)) end || '|' ||
      semantic_state || '|' || status || '|' || is_synthetic,
      256
    ) as row_sha256
  from normalized
)
select
  count(*) as row_count,
  count(distinct transaction_id) as distinct_key_count,
  sum(amount) as amount_sum,
  sum(case when amount is null then 1 else 0 end) as null_amount_count,
  sum(case when amount = 0 then 1 else 0 end) as zero_amount_count
from row_evidence;
