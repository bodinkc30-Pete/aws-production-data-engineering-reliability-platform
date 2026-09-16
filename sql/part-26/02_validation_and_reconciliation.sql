-- Blocking preflight: duplicate event_id with different payload must return zero rows.
select event_id
from staging.customer_changes
group by event_id
having count(distinct md5(
    customer_id || '|' || cast(effective_at as varchar) || '|' || upper(operation) || '|' ||
    coalesce(customer_segment, '<NULL>') || '|' || coalesce(kyc_status, '<NULL>') || '|' ||
    coalesce(profile_status, '<NULL>') || '|' || coalesce(cast(is_synthetic as varchar), '<NULL>')
)) > 1;

-- Blocking preflight: same key/effective time with competing states must return zero rows.
select customer_id, effective_at
from staging.customer_changes
group by customer_id, effective_at
having count(distinct md5(
    upper(operation) || '|' || coalesce(customer_segment, '<NULL>') || '|' ||
    coalesce(kyc_status, '<NULL>') || '|' || coalesce(profile_status, '<NULL>') || '|' ||
    coalesce(cast(is_synthetic as varchar), '<NULL>')
)) > 1;

-- SCD2 overlap check: must return zero rows.
with ordered as (
    select customer_sk, customer_id, effective_from, effective_to,
           lead(effective_from) over(partition by customer_id order by effective_from, source_event_id) as next_from
    from core.dim_customer_scd2
)
select * from ordered
where next_from is not null and (effective_to is null or effective_to > next_from);

-- Exactly one current version per business key represented in history.
select customer_id, count(*) as current_count
from core.dim_customer_scd2
where is_current
group by customer_id
having count(*) <> 1;

-- Current projection must equal the current history row byte-for-byte on modeled columns.
select
    h.customer_id,
    h.customer_sk as history_sk,
    c.customer_sk as current_sk
from core.dim_customer_scd2 h
full outer join core.dim_customer_current_scd2 c
  on c.customer_id = h.customer_id
where h.is_current
  and (
      c.customer_id is null
      or c.customer_sk <> h.customer_sk
      or c.is_deleted <> h.is_deleted
      or c.effective_from <> h.effective_from
      or c.row_hash <> h.row_hash
  );

-- Reconciliation summary: missing values remain NULL; they are never converted to zero.
select
    (select count(*) from audit.customer_change_ledger) as canonical_source_events,
    (select count(*) from core.dim_customer_scd2) as target_history_rows,
    (select count(*) from core.dim_customer_scd2 where is_current) as current_rows,
    (select count(*) from core.dim_customer_scd2 where is_current and not is_deleted) as active_current_rows,
    (select count(*) from core.dim_customer_scd2 where is_current and is_deleted) as deleted_current_rows;
