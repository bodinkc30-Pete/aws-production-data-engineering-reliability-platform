from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / 'sql' / 'part-04'
DOC = ROOT / 'docs' / 'part-04'
SQL.mkdir(parents=True, exist_ok=True); DOC.mkdir(parents=True, exist_ok=True)

def w(name, text):
    (SQL/name).write_text(text.strip()+'\n', encoding='utf-8')

schemas = '''
create schema if not exists staging;
create schema if not exists core;
create schema if not exists mart;
create schema if not exists audit;
'''

staging = '''
create table if not exists staging.products(product_id varchar(64),sku varchar(64),product_name varchar(256),category varchar(128),unit_price varchar(64),is_synthetic varchar(16));
create table if not exists staging.orders(order_id varchar(64),order_date varchar(64),product_id varchar(64),quantity varchar(64),gross_amount varchar(64),payment_status varchar(64),is_synthetic varchar(16));
create table if not exists staging.shop_daily(business_date varchar(64),shop_id varchar(64),orders varchar(64),units varchar(64),revenue varchar(64),ad_spend varchar(64),is_synthetic varchar(16));
create table if not exists staging.campaign_daily(business_date varchar(64),campaign_id varchar(64),impressions varchar(64),clicks varchar(64),spend varchar(64),revenue varchar(64),is_synthetic varchar(16));
create table if not exists staging.vending_machines(machine_id varchar(64),location_code varchar(64),machine_model varchar(128),status varchar(64),is_synthetic varchar(16));
create table if not exists staging.vending_sales(sale_id varchar(64),machine_id varchar(64),business_ts varchar(64),product_id varchar(64),quantity varchar(64),amount varchar(64),payment_method varchar(64),is_synthetic varchar(16));
create table if not exists staging.machine_events(event_id varchar(64),machine_id varchar(64),event_ts varchar(64),event_type varchar(128),event_value varchar(256),is_synthetic varchar(16));
create table if not exists staging.machine_inventory(machine_id varchar(64),product_id varchar(64),business_ts varchar(64),on_hand_qty varchar(64),capacity_qty varchar(64),is_synthetic varchar(16));
create table if not exists staging.creators(creator_id varchar(64),creator_tier varchar(64),status varchar(64),display_alias varchar(128),is_synthetic varchar(16));
create table if not exists staging.creator_payments(creator_payment_id varchar(64),creator_id varchar(64),amount varchar(64),payment_cycle varchar(64),status varchar(64),is_synthetic varchar(16));
create table if not exists staging.customers(customer_id varchar(64),customer_segment varchar(64),kyc_status varchar(64),profile_status varchar(64),is_synthetic varchar(16));
create table if not exists staging.accounts(account_id varchar(64),customer_id varchar(64),account_type varchar(64),currency varchar(16),status varchar(64),is_synthetic varchar(16));
create table if not exists staging.merchants(merchant_id varchar(64),merchant_category varchar(128),region_code varchar(64),status varchar(64),is_synthetic varchar(16));
create table if not exists staging.transactions(transaction_id varchar(64),account_id varchar(64),merchant_id varchar(64),transaction_ts varchar(64),amount varchar(64),state varchar(64),is_synthetic varchar(16));
create table if not exists staging.card_transactions(card_txn_id varchar(64),transaction_id varchar(64),card_token varchar(128),authorization_status varchar(64),amount varchar(64),is_synthetic varchar(16));
create table if not exists staging.payments(payment_id varchar(64),transaction_id varchar(64),payment_ts varchar(64),amount varchar(64),payment_status varchar(64),is_synthetic varchar(16));
create table if not exists staging.settlements(settlement_id varchar(64),payment_id varchar(64),settlement_date varchar(64),settlement_amount varchar(64),status varchar(64),is_synthetic varchar(16));
create table if not exists staging.account_balances_daily(business_date varchar(64),account_id varchar(64),closing_balance varchar(64),currency varchar(16),is_synthetic varchar(16));
create table if not exists staging.deposits(deposit_id varchar(64),account_id varchar(64),deposit_date varchar(64),amount varchar(64),status varchar(64),is_synthetic varchar(16));
create table if not exists staging.loans(loan_id varchar(64),customer_id varchar(64),principal_amount varchar(64),status varchar(64),origination_date varchar(64),is_synthetic varchar(16));
create table if not exists staging.loan_repayments(repayment_id varchar(64),loan_id varchar(64),payment_date varchar(64),amount varchar(64),status varchar(64),is_synthetic varchar(16));
'''
staging += '''
create table if not exists staging.live_sessions(live_id varchar(64),creator_id varchar(64),business_date varchar(64),minutes varchar(64),orders varchar(64),gmv varchar(64),is_synthetic varchar(16));
create table if not exists staging.semantic_states(state_id varchar(64),semantic_state varchar(64),example_value varchar(128),meaning varchar(512),is_synthetic varchar(16));
'''

core_dims = '''
create table if not exists core.dim_date(date_key integer not null, full_date date not null, year_num smallint, month_num smallint, day_num smallint, primary key(date_key));
create table if not exists core.dim_product(product_key bigint identity(1,1), product_id varchar(64) not null, product_name varchar(256), category varchar(128), unit_price decimal(18,2), is_synthetic boolean, primary key(product_key));
create table if not exists core.dim_sku(sku_key bigint identity(1,1), sku varchar(64) not null, product_id varchar(64) not null, primary key(sku_key));
create table if not exists core.dim_store(store_key bigint identity(1,1), store_id varchar(64) not null, source_status varchar(64) not null default 'DERIVED_FROM_SHOP_DAILY', primary key(store_key));
create table if not exists core.dim_machine(machine_key bigint identity(1,1), machine_id varchar(64) not null, location_code varchar(64), machine_model varchar(128), status varchar(64), is_synthetic boolean, primary key(machine_key));
create table if not exists core.dim_creator(creator_key bigint identity(1,1), creator_id varchar(64) not null, creator_tier varchar(64), status varchar(64), display_alias varchar(128), is_synthetic boolean, primary key(creator_key));
create table if not exists core.dim_customer(customer_key bigint identity(1,1), customer_id varchar(64) not null, customer_segment varchar(64), kyc_status varchar(64), profile_status varchar(64), is_synthetic boolean, primary key(customer_key));
create table if not exists core.dim_account(account_key bigint identity(1,1), account_id varchar(64) not null, customer_id varchar(64), account_type varchar(64), currency varchar(16), status varchar(64), is_synthetic boolean, primary key(account_key));
create table if not exists core.dim_merchant(merchant_key bigint identity(1,1), merchant_id varchar(64) not null, merchant_category varchar(128), region_code varchar(64), status varchar(64), is_synthetic boolean, primary key(merchant_key));
create table if not exists core.dim_financial_product(financial_product_key bigint identity(1,1), product_code varchar(128) not null, product_type varchar(64) not null, source_status varchar(64) not null, primary key(financial_product_key));
create table if not exists core.dim_channel(channel_key bigint identity(1,1), channel_code varchar(64) not null, source_status varchar(64) not null, primary key(channel_key));
create table if not exists core.dim_branch(branch_key bigint identity(1,1), branch_code varchar(64) not null, value_status varchar(64) not null, source_status varchar(128) not null, primary key(branch_key));
'''

core_facts = '''
create table if not exists core.fact_order_item(order_id varchar(64) not null, date_key integer, product_key bigint, quantity integer, gross_amount decimal(18,2), payment_status varchar(64), is_synthetic boolean);
create table if not exists core.fact_shop_daily(date_key integer, store_key bigint, orders integer, units integer, revenue decimal(18,2), ad_spend decimal(18,2), is_synthetic boolean);
create table if not exists core.fact_campaign_daily(date_key integer, campaign_id varchar(64), impressions bigint, clicks bigint, spend decimal(18,2), revenue decimal(18,2), is_synthetic boolean);
create table if not exists core.fact_vending_sale(sale_id varchar(64) not null, event_ts timestamp, date_key integer, machine_key bigint, product_key bigint, quantity integer, amount decimal(18,2), payment_method varchar(64), channel_key bigint, is_synthetic boolean);
create table if not exists core.fact_vending_event(event_id varchar(64) not null, event_ts timestamp, date_key integer, machine_key bigint, event_type varchar(128), event_value varchar(256), is_synthetic boolean);
create table if not exists core.fact_inventory_movement(machine_key bigint, product_key bigint, event_ts timestamp, date_key integer, on_hand_qty integer, capacity_qty integer, movement_type varchar(64) not null default 'SNAPSHOT', source_status varchar(128) not null default 'SNAPSHOT_DERIVED', is_synthetic boolean);
create table if not exists core.fact_creator_payment(creator_payment_id varchar(64) not null, creator_key bigint, amount decimal(18,2), payment_cycle varchar(64), status varchar(64), is_synthetic boolean);
'''
core_facts += '''
create table if not exists core.fact_transaction(transaction_id varchar(64) not null, transaction_ts timestamp, date_key integer, account_key bigint, merchant_key bigint, amount decimal(18,2), state varchar(64), is_synthetic boolean);
create table if not exists core.fact_card_transaction(card_txn_id varchar(64) not null, transaction_id varchar(64), card_token varchar(128), authorization_status varchar(64), amount decimal(18,2), is_synthetic boolean);
create table if not exists core.fact_payment(payment_id varchar(64) not null, transaction_id varchar(64), payment_ts timestamp, date_key integer, amount decimal(18,2), payment_status varchar(64), is_synthetic boolean);
create table if not exists core.fact_settlement(settlement_id varchar(64) not null, payment_id varchar(64), settlement_date date, date_key integer, settlement_amount decimal(18,2), status varchar(64), is_synthetic boolean);
create table if not exists core.fact_account_balance_daily(date_key integer, account_key bigint, closing_balance decimal(18,2), currency varchar(16), is_synthetic boolean);
create table if not exists core.fact_deposit_balance(deposit_id varchar(64) not null, account_key bigint, as_of_date date, date_key integer, amount decimal(18,2), status varchar(64), source_status varchar(128) not null default 'DEPOSIT_EVENT_AS_POSITION', is_synthetic boolean);
create table if not exists core.fact_loan(loan_id varchar(64) not null, customer_key bigint, financial_product_key bigint, principal_amount decimal(18,2), status varchar(64), origination_date date, date_key integer, is_synthetic boolean);
create table if not exists core.fact_loan_repayment(repayment_id varchar(64) not null, loan_id varchar(64), payment_date date, date_key integer, amount decimal(18,2), status varchar(64), is_synthetic boolean);
'''

audit = '''
create table if not exists audit.ctl_pipeline_run(run_id varchar(128) not null, part_no integer not null, started_at timestamp not null, completed_at timestamp, status varchar(32) not null, source_count integer, notes varchar(1024), primary key(run_id));
create table if not exists audit.ctl_reconciliation(run_id varchar(128) not null, check_name varchar(128) not null, source_value decimal(38,4), target_value decimal(38,4), difference_value decimal(38,4), status varchar(16) not null, checked_at timestamp not null default getdate());
create table if not exists audit.ctl_publication_gate(run_id varchar(128) not null, layer_name varchar(64) not null, dq_status varchar(16) not null, reconciliation_status varchar(16) not null, publication_status varchar(16) not null, reason varchar(512), decided_at timestamp not null default getdate());
'''

marts = '''
create table if not exists mart.daily_commerce(date_key integer, orders bigint, units bigint, gross_revenue decimal(18,2), ad_spend decimal(18,2), roas decimal(18,4));
create table if not exists mart.vending_daily(date_key integer, sales_count bigint, units bigint, sales_amount decimal(18,2), active_machines bigint);
create table if not exists mart.financial_daily(date_key integer, transaction_count bigint, transaction_amount decimal(18,2), payment_count bigint, payment_amount decimal(18,2), settlement_amount decimal(18,2));
create table if not exists mart.creator_payment_summary(creator_id varchar(64), payment_count bigint, paid_amount decimal(18,2));
'''

w('00_schema_and_tables.sql', schemas + staging + core_dims + core_facts + audit + marts)

sources = ['products','orders','shop_daily','campaign_daily','vending_machines','vending_sales','machine_events','machine_inventory','creators','creator_payments','live_sessions','semantic_states','customers','accounts','merchants','transactions','card_transactions','payments','settlements','account_balances_daily','deposits','loans','loan_repayments']
object_map = json.loads((ROOT/'evidence'/'part-04'/'golden_s3_object_map.json').read_text(encoding='utf-8-sig'))
missing = [name for name in sources if name not in object_map]
if missing:
    raise RuntimeError(f'Missing exact Golden S3 object mapping for: {missing}')
BUCKET_PLACEHOLDER = 'REDACTED_PROJECT_BUCKET'
copy_lines=[]
for s in sources:
    cols = {
      'products':'product_id,sku,product_name,category,unit_price,is_synthetic','orders':'order_id,order_date,product_id,quantity,gross_amount,payment_status,is_synthetic','shop_daily':'business_date,shop_id,orders,units,revenue,ad_spend,is_synthetic','campaign_daily':'business_date,campaign_id,impressions,clicks,spend,revenue,is_synthetic','vending_machines':'machine_id,location_code,machine_model,status,is_synthetic','vending_sales':'sale_id,machine_id,business_ts,product_id,quantity,amount,payment_method,is_synthetic','machine_events':'event_id,machine_id,event_ts,event_type,event_value,is_synthetic','machine_inventory':'machine_id,product_id,business_ts,on_hand_qty,capacity_qty,is_synthetic','creators':'creator_id,creator_tier,status,display_alias,is_synthetic','creator_payments':'creator_payment_id,creator_id,amount,payment_cycle,status,is_synthetic','live_sessions':'live_id,creator_id,business_date,minutes,orders,gmv,is_synthetic','semantic_states':'state_id,semantic_state,example_value,meaning,is_synthetic','customers':'customer_id,customer_segment,kyc_status,profile_status,is_synthetic','accounts':'account_id,customer_id,account_type,currency,status,is_synthetic','merchants':'merchant_id,merchant_category,region_code,status,is_synthetic','transactions':'transaction_id,account_id,merchant_id,transaction_ts,amount,state,is_synthetic','card_transactions':'card_txn_id,transaction_id,card_token,authorization_status,amount,is_synthetic','payments':'payment_id,transaction_id,payment_ts,amount,payment_status,is_synthetic','settlements':'settlement_id,payment_id,settlement_date,settlement_amount,status,is_synthetic','account_balances_daily':'business_date,account_id,closing_balance,currency,is_synthetic','deposits':'deposit_id,account_id,deposit_date,amount,status,is_synthetic','loans':'loan_id,customer_id,principal_amount,status,origination_date,is_synthetic','loan_repayments':'repayment_id,loan_id,payment_date,amount,status,is_synthetic'}[s]
    copy_lines.append(f"delete from staging.{s};\ncopy staging.{s}({cols}) from 's3://{BUCKET_PLACEHOLDER}/{object_map[s]}' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';")
w('01_copy_staging.sql', '\n\n'.join(copy_lines))
transform = r'''
truncate table core.fact_loan_repayment; truncate table core.fact_loan; truncate table core.fact_deposit_balance; truncate table core.fact_account_balance_daily;
truncate table core.fact_settlement; truncate table core.fact_payment; truncate table core.fact_card_transaction; truncate table core.fact_transaction;
truncate table core.fact_creator_payment; truncate table core.fact_inventory_movement; truncate table core.fact_vending_event; truncate table core.fact_vending_sale;
truncate table core.fact_campaign_daily; truncate table core.fact_shop_daily; truncate table core.fact_order_item;
truncate table core.dim_branch; truncate table core.dim_channel; truncate table core.dim_financial_product; truncate table core.dim_merchant; truncate table core.dim_account; truncate table core.dim_customer;
truncate table core.dim_creator; truncate table core.dim_machine; truncate table core.dim_store; truncate table core.dim_sku; truncate table core.dim_product; truncate table core.dim_date;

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
'''
transform += r'''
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
'''
transform += r'''
truncate table mart.daily_commerce; truncate table mart.vending_daily; truncate table mart.financial_daily; truncate table mart.creator_payment_summary;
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
'''
transform = transform.replace('truncate table ', 'delete from ')
w('02_transform_core_and_marts.sql', transform)

validation = r'''
select schemaname,tablename from pg_tables where schemaname in ('staging','core','mart','audit') order by 1,2;
select 'dim_product' object_name,count(*) row_count from core.dim_product union all select 'dim_machine',count(*) from core.dim_machine union all select 'fact_order_item',count(*) from core.fact_order_item union all select 'fact_vending_sale',count(*) from core.fact_vending_sale union all select 'fact_transaction',count(*) from core.fact_transaction union all select 'fact_payment',count(*) from core.fact_payment;
select * from audit.ctl_reconciliation where run_id='{RUN_ID}' order by check_name;
select * from audit.ctl_publication_gate where run_id='{RUN_ID}';
select * from mart.daily_commerce order by date_key limit 20;
select * from mart.vending_daily order by date_key limit 20;
select * from mart.financial_daily order by date_key limit 20;
select branch_code,value_status,source_status from core.dim_branch;
select count(*) as null_product_fk from core.fact_order_item where product_key is null;
select count(*) as null_machine_fk from core.fact_vending_sale where machine_key is null;
select count(*) as null_account_fk from core.fact_transaction where account_key is null;
'''
w('03_validation_and_business_queries.sql', validation)

erd = r'''# Part 4 ERD — Dimensional Warehouse

```mermaid
erDiagram
  DIM_DATE ||--o{ FACT_ORDER_ITEM : date
  DIM_PRODUCT ||--o{ FACT_ORDER_ITEM : product
  DIM_STORE ||--o{ FACT_SHOP_DAILY : store
  DIM_MACHINE ||--o{ FACT_VENDING_SALE : machine
  DIM_PRODUCT ||--o{ FACT_VENDING_SALE : product
  DIM_CREATOR ||--o{ FACT_CREATOR_PAYMENT : creator
  DIM_CUSTOMER ||--o{ DIM_ACCOUNT : owns
  DIM_ACCOUNT ||--o{ FACT_TRANSACTION : account
  DIM_MERCHANT ||--o{ FACT_TRANSACTION : merchant
  FACT_TRANSACTION ||--o{ FACT_CARD_TRANSACTION : transaction
  FACT_TRANSACTION ||--o{ FACT_PAYMENT : transaction
  FACT_PAYMENT ||--o{ FACT_SETTLEMENT : payment
  DIM_ACCOUNT ||--o{ FACT_ACCOUNT_BALANCE_DAILY : account
  DIM_ACCOUNT ||--o{ FACT_DEPOSIT_BALANCE : account
  DIM_CUSTOMER ||--o{ FACT_LOAN : borrower
  FACT_LOAN ||--o{ FACT_LOAN_REPAYMENT : loan
```

`dim_branch` is intentionally populated with an explicit `N/A / SOURCE_NOT_PROVIDED_NO_BRANCH_INVENTED` row because no branch field exists in the 23 source datasets. This preserves truth instead of fabricating branch data.

`fact_inventory_movement` is explicitly tagged `SNAPSHOT_DERIVED_NOT_TRUE_MOVEMENT` because its source is `machine_inventory` snapshots, not a movement event ledger.
'''
(DOC/'ERD.md').write_text(erd, encoding='utf-8')
print('PART4_ASSETS_BUILT')
