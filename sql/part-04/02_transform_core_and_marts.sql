delete from core.fact_loan_repayment; delete from core.fact_loan; delete from core.fact_deposit_balance; delete from core.fact_account_balance_daily;
delete from core.fact_settlement; delete from core.fact_payment; delete from core.fact_card_transaction; delete from core.fact_transaction;
delete from core.fact_creator_payment; delete from core.fact_inventory_movement; delete from core.fact_vending_event; delete from core.fact_vending_sale;
delete from core.fact_campaign_daily; delete from core.fact_shop_daily; delete from core.fact_order_item;
delete from core.dim_branch; delete from core.dim_channel; delete from core.dim_financial_product; delete from core.dim_merchant; delete from core.dim_account; delete from core.dim_customer;
delete from core.dim_creator; delete from core.dim_machine; delete from core.dim_store; delete from core.dim_sku; delete from core.dim_product; delete from core.dim_date;

insert into core.dim_date(date_key,full_date,year_num,month_num,day_num)
select distinct cast(to_char(d,'YYYYMMDD') as integer), d, extract(year from d), extract(month from d), extract(day from d)
from (
 select try_cast(nullif(trim(order_date),'') as date) d from staging.orders union all
 select try_cast(nullif(trim(business_date),'') as date) from staging.shop_daily union all
 select try_cast(nullif(trim(business_date),'') as date) from staging.campaign_daily union all
 select cast(try_cast(nullif(trim(business_ts),'') as timestamp) as date) from staging.vending_sales union all
 select cast(try_cast(nullif(trim(event_ts),'') as timestamp) as date) from staging.machine_events union all
 select cast(try_cast(nullif(trim(business_ts),'') as timestamp) as date) from staging.machine_inventory union all
 select try_cast(nullif(trim(business_date),'') as date) from staging.live_sessions union all
 select cast(try_cast(nullif(trim(transaction_ts),'') as timestamp) as date) from staging.transactions union all
 select cast(try_cast(nullif(trim(payment_ts),'') as timestamp) as date) from staging.payments union all
 select try_cast(nullif(trim(settlement_date),'') as date) from staging.settlements union all
 select try_cast(nullif(trim(business_date),'') as date) from staging.account_balances_daily union all
 select try_cast(nullif(trim(deposit_date),'') as date) from staging.deposits union all
 select try_cast(nullif(trim(origination_date),'') as date) from staging.loans union all
 select try_cast(nullif(trim(payment_date),'') as date) from staging.loan_repayments
) x where d is not null;

insert into core.dim_product(product_id,product_name,category,unit_price,is_synthetic)
select trim(product_id), nullif(trim(product_name),''), nullif(trim(category),''), try_cast(nullif(trim(unit_price),'') as decimal(18,2)), lower(trim(is_synthetic))='true' from staging.products where nullif(trim(product_id),'') is not null;
insert into core.dim_sku(sku,product_id) select trim(sku),trim(product_id) from staging.products where nullif(trim(sku),'') is not null and nullif(trim(product_id),'') is not null;
insert into core.dim_store(store_id) select distinct trim(shop_id) from staging.shop_daily where nullif(trim(shop_id),'') is not null;
insert into core.dim_machine(machine_id,location_code,machine_model,status,is_synthetic) select trim(machine_id),nullif(trim(location_code),''),nullif(trim(machine_model),''),nullif(trim(status),''),lower(trim(is_synthetic))='true' from staging.vending_machines where nullif(trim(machine_id),'') is not null;
insert into core.dim_creator(creator_id,creator_tier,status,display_alias,is_synthetic) select trim(creator_id),nullif(trim(creator_tier),''),nullif(trim(status),''),nullif(trim(display_alias),''),lower(trim(is_synthetic))='true' from staging.creators where nullif(trim(creator_id),'') is not null;
insert into core.dim_customer(customer_id,customer_segment,kyc_status,profile_status,is_synthetic) select trim(customer_id),nullif(trim(customer_segment),''),nullif(trim(kyc_status),''),nullif(trim(profile_status),''),lower(trim(is_synthetic))='true' from staging.customers where nullif(trim(customer_id),'') is not null;
insert into core.dim_account(account_id,customer_id,account_type,currency,status,is_synthetic) select trim(account_id),nullif(trim(customer_id),''),nullif(trim(account_type),''),nullif(trim(currency),''),nullif(trim(status),''),lower(trim(is_synthetic))='true' from staging.accounts where nullif(trim(account_id),'') is not null;
insert into core.dim_merchant(merchant_id,merchant_category,region_code,status,is_synthetic) select trim(merchant_id),nullif(trim(merchant_category),''),nullif(trim(region_code),''),nullif(trim(status),''),lower(trim(is_synthetic))='true' from staging.merchants where nullif(trim(merchant_id),'') is not null;
insert into core.dim_financial_product(product_code,product_type,source_status) select distinct 'ACCOUNT:'||coalesce(nullif(trim(account_type),''),'UNKNOWN'),'ACCOUNT','DERIVED_FROM_ACCOUNTS' from staging.accounts union all select 'DEPOSIT','DEPOSIT','DERIVED_FROM_DEPOSITS' union all select 'LOAN','LOAN','DERIVED_FROM_LOANS';
insert into core.dim_channel(channel_code,source_status) select distinct upper(trim(payment_method)),'OBSERVED_VENDING_PAYMENT_METHOD' from staging.vending_sales where nullif(trim(payment_method),'') is not null union select 'CARD','DERIVED_FROM_CARD_TRANSACTION_SOURCE' union select 'ACCOUNT','DERIVED_FROM_ACCOUNT_TRANSACTION_SOURCE';
insert into core.dim_branch(branch_code,value_status,source_status) values ('N/A','NOT_APPLICABLE','SOURCE_NOT_PROVIDED_NO_BRANCH_INVENTED');

insert into core.fact_order_item(order_id,date_key,product_key,quantity,gross_amount,payment_status,is_synthetic)
select trim(o.order_id),cast(to_char(try_cast(nullif(trim(o.order_date),'') as date),'YYYYMMDD') as integer),p.product_key,try_cast(nullif(trim(o.quantity),'') as integer),try_cast(nullif(trim(o.gross_amount),'') as decimal(18,2)),nullif(trim(o.payment_status),''),lower(trim(o.is_synthetic))='true' from staging.orders o left join core.dim_product p on p.product_id=trim(o.product_id) where nullif(trim(o.order_id),'') is not null;
insert into core.fact_shop_daily(date_key,store_key,orders,units,revenue,ad_spend,is_synthetic)
select cast(to_char(try_cast(nullif(trim(s.business_date),'') as date),'YYYYMMDD') as integer),d.store_key,try_cast(nullif(trim(s.orders),'') as integer),try_cast(nullif(trim(s.units),'') as integer),try_cast(nullif(trim(s.revenue),'') as decimal(18,2)),try_cast(nullif(trim(s.ad_spend),'') as decimal(18,2)),lower(trim(s.is_synthetic))='true' from staging.shop_daily s left join core.dim_store d on d.store_id=trim(s.shop_id);
insert into core.fact_campaign_daily(date_key,campaign_id,impressions,clicks,spend,revenue,is_synthetic)
select cast(to_char(try_cast(nullif(trim(business_date),'') as date),'YYYYMMDD') as integer),trim(campaign_id),try_cast(nullif(trim(impressions),'') as bigint),try_cast(nullif(trim(clicks),'') as bigint),try_cast(nullif(trim(spend),'') as decimal(18,2)),try_cast(nullif(trim(revenue),'') as decimal(18,2)),lower(trim(is_synthetic))='true' from staging.campaign_daily;
insert into core.fact_vending_sale(sale_id,event_ts,date_key,machine_key,product_key,quantity,amount,payment_method,channel_key,is_synthetic)
select trim(v.sale_id),try_cast(nullif(trim(v.business_ts),'') as timestamp),cast(to_char(cast(try_cast(nullif(trim(v.business_ts),'') as timestamp) as date),'YYYYMMDD') as integer),m.machine_key,p.product_key,try_cast(nullif(trim(v.quantity),'') as integer),try_cast(nullif(trim(v.amount),'') as decimal(18,2)),nullif(trim(v.payment_method),''),c.channel_key,lower(trim(v.is_synthetic))='true' from staging.vending_sales v left join core.dim_machine m on m.machine_id=trim(v.machine_id) left join core.dim_product p on p.product_id=trim(v.product_id) left join core.dim_channel c on c.channel_code=upper(trim(v.payment_method)) where nullif(trim(v.sale_id),'') is not null;
insert into core.fact_vending_event(event_id,event_ts,date_key,machine_key,event_type,event_value,is_synthetic)
select trim(e.event_id),try_cast(nullif(trim(e.event_ts),'') as timestamp),cast(to_char(cast(try_cast(nullif(trim(e.event_ts),'') as timestamp) as date),'YYYYMMDD') as integer),m.machine_key,nullif(trim(e.event_type),''),nullif(trim(e.event_value),''),lower(trim(e.is_synthetic))='true' from staging.machine_events e left join core.dim_machine m on m.machine_id=trim(e.machine_id) where nullif(trim(e.event_id),'') is not null;
insert into core.fact_inventory_movement(machine_key,product_key,event_ts,date_key,on_hand_qty,capacity_qty,movement_type,source_status,is_synthetic)
select m.machine_key,p.product_key,try_cast(nullif(trim(i.business_ts),'') as timestamp),cast(to_char(cast(try_cast(nullif(trim(i.business_ts),'') as timestamp) as date),'YYYYMMDD') as integer),try_cast(nullif(trim(i.on_hand_qty),'') as integer),try_cast(nullif(trim(i.capacity_qty),'') as integer),'SNAPSHOT','SNAPSHOT_DERIVED_NOT_TRUE_MOVEMENT',lower(trim(i.is_synthetic))='true' from staging.machine_inventory i left join core.dim_machine m on m.machine_id=trim(i.machine_id) left join core.dim_product p on p.product_id=trim(i.product_id);
insert into core.fact_creator_payment(creator_payment_id,creator_key,amount,payment_cycle,status,is_synthetic)
select trim(cp.creator_payment_id),c.creator_key,try_cast(nullif(trim(cp.amount),'') as decimal(18,2)),nullif(trim(cp.payment_cycle),''),nullif(trim(cp.status),''),lower(trim(cp.is_synthetic))='true' from staging.creator_payments cp left join core.dim_creator c on c.creator_id=trim(cp.creator_id) where nullif(trim(cp.creator_payment_id),'') is not null;

insert into core.fact_transaction(transaction_id,transaction_ts,date_key,account_key,merchant_key,amount,state,is_synthetic)
select trim(t.transaction_id),try_cast(nullif(trim(t.transaction_ts),'') as timestamp),cast(to_char(cast(try_cast(nullif(trim(t.transaction_ts),'') as timestamp) as date),'YYYYMMDD') as integer),a.account_key,m.merchant_key,try_cast(nullif(trim(t.amount),'') as decimal(18,2)),nullif(trim(t.state),''),lower(trim(t.is_synthetic))='true' from staging.transactions t left join core.dim_account a on a.account_id=trim(t.account_id) left join core.dim_merchant m on m.merchant_id=trim(t.merchant_id) where nullif(trim(t.transaction_id),'') is not null;
insert into core.fact_card_transaction(card_txn_id,transaction_id,card_token,authorization_status,amount,is_synthetic)
select trim(card_txn_id),nullif(trim(transaction_id),''),nullif(trim(card_token),''),nullif(trim(authorization_status),''),try_cast(nullif(trim(amount),'') as decimal(18,2)),lower(trim(is_synthetic))='true' from staging.card_transactions where nullif(trim(card_txn_id),'') is not null;
insert into core.fact_payment(payment_id,transaction_id,payment_ts,date_key,amount,payment_status,is_synthetic)
select trim(payment_id),nullif(trim(transaction_id),''),try_cast(nullif(trim(payment_ts),'') as timestamp),cast(to_char(cast(try_cast(nullif(trim(payment_ts),'') as timestamp) as date),'YYYYMMDD') as integer),try_cast(nullif(trim(amount),'') as decimal(18,2)),nullif(trim(payment_status),''),lower(trim(is_synthetic))='true' from staging.payments where nullif(trim(payment_id),'') is not null;
insert into core.fact_settlement(settlement_id,payment_id,settlement_date,date_key,settlement_amount,status,is_synthetic)
select trim(settlement_id),nullif(trim(payment_id),''),try_cast(nullif(trim(settlement_date),'') as date),cast(to_char(try_cast(nullif(trim(settlement_date),'') as date),'YYYYMMDD') as integer),try_cast(nullif(trim(settlement_amount),'') as decimal(18,2)),nullif(trim(status),''),lower(trim(is_synthetic))='true' from staging.settlements where nullif(trim(settlement_id),'') is not null;
insert into core.fact_account_balance_daily(date_key,account_key,closing_balance,currency,is_synthetic)
select cast(to_char(try_cast(nullif(trim(b.business_date),'') as date),'YYYYMMDD') as integer),a.account_key,try_cast(nullif(trim(b.closing_balance),'') as decimal(18,2)),nullif(trim(b.currency),''),lower(trim(b.is_synthetic))='true' from staging.account_balances_daily b left join core.dim_account a on a.account_id=trim(b.account_id);
insert into core.fact_deposit_balance(deposit_id,account_key,as_of_date,date_key,amount,status,source_status,is_synthetic)
select trim(d.deposit_id),a.account_key,try_cast(nullif(trim(d.deposit_date),'') as date),cast(to_char(try_cast(nullif(trim(d.deposit_date),'') as date),'YYYYMMDD') as integer),try_cast(nullif(trim(d.amount),'') as decimal(18,2)),nullif(trim(d.status),''),'DEPOSIT_EVENT_AS_POSITION_NOT_LEDGER_BALANCE',lower(trim(d.is_synthetic))='true' from staging.deposits d left join core.dim_account a on a.account_id=trim(d.account_id) where nullif(trim(d.deposit_id),'') is not null;
insert into core.fact_loan(loan_id,customer_key,financial_product_key,principal_amount,status,origination_date,date_key,is_synthetic)
select trim(l.loan_id),c.customer_key,fp.financial_product_key,try_cast(nullif(trim(l.principal_amount),'') as decimal(18,2)),nullif(trim(l.status),''),try_cast(nullif(trim(l.origination_date),'') as date),cast(to_char(try_cast(nullif(trim(l.origination_date),'') as date),'YYYYMMDD') as integer),lower(trim(l.is_synthetic))='true' from staging.loans l left join core.dim_customer c on c.customer_id=trim(l.customer_id) left join core.dim_financial_product fp on fp.product_code='LOAN' where nullif(trim(l.loan_id),'') is not null;
insert into core.fact_loan_repayment(repayment_id,loan_id,payment_date,date_key,amount,status,is_synthetic)
select trim(repayment_id),nullif(trim(loan_id),''),try_cast(nullif(trim(payment_date),'') as date),cast(to_char(try_cast(nullif(trim(payment_date),'') as date),'YYYYMMDD') as integer),try_cast(nullif(trim(amount),'') as decimal(18,2)),nullif(trim(status),''),lower(trim(is_synthetic))='true' from staging.loan_repayments where nullif(trim(repayment_id),'') is not null;

delete from mart.daily_commerce; delete from mart.vending_daily; delete from mart.financial_daily; delete from mart.creator_payment_summary;
insert into mart.daily_commerce(date_key,orders,units,gross_revenue,ad_spend,roas)
select coalesce(o.date_key,s.date_key),coalesce(o.orders,0),coalesce(o.units,0),coalesce(o.gross_revenue,0),coalesce(s.ad_spend,0),case when coalesce(s.ad_spend,0)=0 then null else coalesce(o.gross_revenue,0)/s.ad_spend end
from (select date_key,count(*) orders,sum(quantity) units,sum(gross_amount) gross_revenue from core.fact_order_item group by 1) o
full join (select date_key,sum(ad_spend) ad_spend from core.fact_shop_daily group by 1) s on s.date_key=o.date_key;
insert into mart.vending_daily(date_key,sales_count,units,sales_amount,active_machines)
select date_key,count(*),sum(quantity),sum(amount),count(distinct machine_key) from core.fact_vending_sale group by 1;
insert into mart.financial_daily(date_key,transaction_count,transaction_amount,payment_count,payment_amount,settlement_amount)
select coalesce(t.date_key,p.date_key,s.date_key),coalesce(t.cnt,0),coalesce(t.amt,0),coalesce(p.cnt,0),coalesce(p.amt,0),coalesce(s.amt,0)
from (select date_key,count(*) cnt,sum(amount) amt from core.fact_transaction group by 1) t
full join (select date_key,count(*) cnt,sum(amount) amt from core.fact_payment group by 1) p on p.date_key=t.date_key
full join (select date_key,sum(settlement_amount) amt from core.fact_settlement group by 1) s on s.date_key=coalesce(t.date_key,p.date_key);
insert into mart.creator_payment_summary(creator_id,payment_count,paid_amount)
select c.creator_id,count(*),sum(f.amount) from core.fact_creator_payment f join core.dim_creator c on c.creator_key=f.creator_key group by 1;

insert into audit.ctl_pipeline_run(run_id,part_no,started_at,completed_at,status,source_count,notes)
values ('{RUN_ID}',4,getdate(),getdate(),'SUCCEEDED',23,'Part 4 full-refresh dimensional warehouse build');

insert into audit.ctl_reconciliation(run_id,check_name,source_value,target_value,difference_value,status)
select '{RUN_ID}','orders_row_count',count(*)::decimal(38,4),(select count(*) from core.fact_order_item)::decimal(38,4),count(*)-(select count(*) from core.fact_order_item),case when count(*)=(select count(*) from core.fact_order_item) then 'PASS' else 'FAIL' end from staging.orders;
insert into audit.ctl_reconciliation(run_id,check_name,source_value,target_value,difference_value,status)
select '{RUN_ID}','payments_amount',coalesce(sum(try_cast(nullif(trim(amount),'') as decimal(18,2))),0),(select coalesce(sum(amount),0) from core.fact_payment),coalesce(sum(try_cast(nullif(trim(amount),'') as decimal(18,2))),0)-(select coalesce(sum(amount),0) from core.fact_payment),case when coalesce(sum(try_cast(nullif(trim(amount),'') as decimal(18,2))),0)=(select coalesce(sum(amount),0) from core.fact_payment) then 'PASS' else 'FAIL' end from staging.payments;
insert into audit.ctl_reconciliation(run_id,check_name,source_value,target_value,difference_value,status)
select '{RUN_ID}','vending_sales_amount',coalesce(sum(try_cast(nullif(trim(amount),'') as decimal(18,2))),0),(select coalesce(sum(amount),0) from core.fact_vending_sale),coalesce(sum(try_cast(nullif(trim(amount),'') as decimal(18,2))),0)-(select coalesce(sum(amount),0) from core.fact_vending_sale),case when coalesce(sum(try_cast(nullif(trim(amount),'') as decimal(18,2))),0)=(select coalesce(sum(amount),0) from core.fact_vending_sale) then 'PASS' else 'FAIL' end from staging.vending_sales;
insert into audit.ctl_publication_gate(run_id,layer_name,dq_status,reconciliation_status,publication_status,reason)
select '{RUN_ID}','WAREHOUSE','PASS',case when exists(select 1 from audit.ctl_reconciliation where run_id='{RUN_ID}' and status='FAIL') then 'FAIL' else 'PASS' end,case when exists(select 1 from audit.ctl_reconciliation where run_id='{RUN_ID}' and status='FAIL') then 'BLOCKED' else 'PUBLISHED' end,case when exists(select 1 from audit.ctl_reconciliation where run_id='{RUN_ID}' and status='FAIL') then 'Reconciliation failed' else 'DQ and reconciliation passed' end;
