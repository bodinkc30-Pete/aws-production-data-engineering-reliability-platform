-- Preconditions: preflight queries in 03_validation_and_reconciliation.sql return zero blocking rows.
begin transaction;

create temp table canonical_stage distkey(customer_id) sortkey(customer_id, effective_at) as
select
    event_id,
    customer_id,
    effective_at,
    upper(operation) as operation,
    customer_segment,
    kyc_status,
    profile_status,
    is_synthetic,
    md5(
        customer_id || '|' || cast(effective_at as varchar) || '|' || upper(operation) || '|' ||
        coalesce(customer_segment, '<NULL>') || '|' || coalesce(kyc_status, '<NULL>') || '|' ||
        coalesce(profile_status, '<NULL>') || '|' || coalesce(cast(is_synthetic as varchar), '<NULL>')
    ) as payload_hash
from staging.customer_changes
qualify row_number() over(partition by event_id order by ingested_at desc) = 1
   and row_number() over(
       partition by customer_id, effective_at, upper(operation),
                    customer_segment, kyc_status, profile_status, is_synthetic
       order by ingested_at, event_id
   ) = 1;

merge into audit.customer_change_ledger as target
using canonical_stage as source
on target.event_id = source.event_id
when not matched then insert (
    event_id, customer_id, effective_at, operation,
    customer_segment, kyc_status, profile_status, is_synthetic, payload_hash
) values (
    source.event_id, source.customer_id, source.effective_at, source.operation,
    source.customer_segment, source.kyc_status, source.profile_status,
    source.is_synthetic, source.payload_hash
);

create temp table affected_customers distkey(customer_id) as
select distinct customer_id from canonical_stage;

delete from core.dim_customer_scd2
using affected_customers a
where core.dim_customer_scd2.customer_id = a.customer_id;

create temp table affected_events distkey(customer_id) sortkey(customer_id, effective_at) as
select
    e.event_id,
    e.customer_id,
    e.effective_at,
    e.operation,
    case when e.operation = 'DELETE' then prior.customer_segment else e.customer_segment end as customer_segment,
    case when e.operation = 'DELETE' then prior.kyc_status else e.kyc_status end as kyc_status,
    case when e.operation = 'DELETE' then prior.profile_status else e.profile_status end as profile_status,
    case when e.operation = 'DELETE' then prior.is_synthetic else e.is_synthetic end as is_synthetic
from audit.customer_change_ledger e
join affected_customers a on a.customer_id = e.customer_id
left join audit.customer_change_ledger prior
  on e.operation = 'DELETE'
 and prior.customer_id = e.customer_id
 and prior.operation = 'UPSERT'
 and prior.effective_at = (
     select max(p2.effective_at)
     from audit.customer_change_ledger p2
     where p2.customer_id = e.customer_id
       and p2.operation = 'UPSERT'
       and p2.effective_at < e.effective_at
 );

create temp table rebuilt_history distkey(customer_id) sortkey(customer_id, effective_from) as
select
    fnv_hash(event_id, fnv_hash(customer_id)) as customer_sk,
    customer_id,
    customer_segment,
    kyc_status,
    profile_status,
    is_synthetic,
    effective_at as effective_from,
    lead(effective_at) over(partition by customer_id order by effective_at, event_id) as effective_to,
    operation = 'DELETE' as is_deleted,
    event_id as source_event_id
from affected_events;

insert into core.dim_customer_scd2 (
    customer_sk, customer_id, customer_segment, kyc_status, profile_status,
    is_synthetic, effective_from, effective_to, is_current, is_deleted,
    source_event_id, row_hash
)
select
    customer_sk,
    customer_id,
    customer_segment,
    kyc_status,
    profile_status,
    is_synthetic,
    effective_from,
    effective_to,
    effective_to is null as is_current,
    is_deleted,
    source_event_id,
    md5(
        customer_id || '|' || coalesce(customer_segment, '<NULL>') || '|' ||
        coalesce(kyc_status, '<NULL>') || '|' || coalesce(profile_status, '<NULL>') || '|' ||
        coalesce(cast(is_synthetic as varchar), '<NULL>') || '|' || cast(is_deleted as varchar)
    ) as row_hash
from rebuilt_history;

merge into core.dim_customer_current_scd2 as target
using (
    select h.*
    from core.dim_customer_scd2 h
    join affected_customers a on a.customer_id = h.customer_id
    where h.is_current
) as source
on target.customer_id = source.customer_id
when matched then update set
    customer_sk = source.customer_sk,
    customer_segment = source.customer_segment,
    kyc_status = source.kyc_status,
    profile_status = source.profile_status,
    is_synthetic = source.is_synthetic,
    is_deleted = source.is_deleted,
    effective_from = source.effective_from,
    row_hash = source.row_hash
when not matched then insert (
    customer_id, customer_sk, customer_segment, kyc_status, profile_status,
    is_synthetic, is_deleted, effective_from, row_hash
) values (
    source.customer_id, source.customer_sk, source.customer_segment,
    source.kyc_status, source.profile_status, source.is_synthetic,
    source.is_deleted, source.effective_from, source.row_hash
);

end transaction;
