-- Part 26: Redshift SCD2 structures. Design-only unless authenticated runtime is explicitly approved.
create table if not exists staging.customer_changes (
    event_id varchar(128) not null,
    customer_id varchar(64) not null,
    effective_at timestamp not null,
    operation varchar(16) not null,
    customer_segment varchar(64),
    kyc_status varchar(64),
    profile_status varchar(64),
    is_synthetic boolean,
    ingested_at timestamp not null default getdate()
)
distkey(customer_id)
sortkey(customer_id, effective_at, event_id);

create table if not exists audit.customer_change_ledger (
    event_id varchar(128) not null,
    customer_id varchar(64) not null,
    effective_at timestamp not null,
    operation varchar(16) not null,
    customer_segment varchar(64),
    kyc_status varchar(64),
    profile_status varchar(64),
    is_synthetic boolean,
    payload_hash varchar(64) not null,
    accepted_at timestamp not null default getdate()
)
distkey(customer_id)
sortkey(customer_id, effective_at, event_id);

create table if not exists core.dim_customer_scd2 (
    customer_sk bigint not null,
    customer_id varchar(64) not null,
    customer_segment varchar(64),
    kyc_status varchar(64),
    profile_status varchar(64),
    is_synthetic boolean,
    effective_from timestamp not null,
    effective_to timestamp,
    is_current boolean not null,
    is_deleted boolean not null,
    source_event_id varchar(128) not null,
    row_hash varchar(64) not null,
    primary key(customer_sk)
)
distkey(customer_id)
sortkey(customer_id, effective_from);

create table if not exists core.dim_customer_current_scd2 (
    customer_id varchar(64) not null,
    customer_sk bigint not null,
    customer_segment varchar(64),
    kyc_status varchar(64),
    profile_status varchar(64),
    is_synthetic boolean,
    is_deleted boolean not null,
    effective_from timestamp not null,
    row_hash varchar(64) not null
)
distkey(customer_id)
sortkey(customer_id);
