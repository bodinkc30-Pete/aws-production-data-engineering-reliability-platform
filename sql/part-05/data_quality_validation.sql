-- Part 5 SQL validation examples for Redshift warehouse QA.
-- These are evidence-backed checks; Part 4 runtime results are stored under evidence/part-04.

-- Required-key completeness
select count(*) as missing_transaction_id from core.fact_transaction where transaction_id is null or trim(transaction_id)='';
select count(*) as missing_payment_id from core.fact_payment where payment_id is null or trim(payment_id)='';

-- Referential integrity / modeled-key resolution
select count(*) as unresolved_account_key from core.fact_transaction where account_key is null;
select count(*) as unresolved_merchant_key from core.fact_transaction where merchant_key is null;

-- Truth preservation: zero is a legitimate numeric value, not missing
select count(*) as zero_amount_rows from core.fact_payment where amount=0;
select count(*) as null_amount_rows from core.fact_payment where amount is null;

-- Source-to-target reconciliation
select (select count(*) from staging.orders) source_rows, (select count(*) from core.fact_order_item) target_rows;
select (select sum(try_cast(nullif(trim(amount),'') as decimal(18,2))) from staging.payments) source_amount,
       (select sum(amount) from core.fact_payment) target_amount;

-- Publication gate
select run_id,dq_status,reconciliation_status,publication_status,reason from audit.ctl_publication_gate order by decided_at desc limit 10;
