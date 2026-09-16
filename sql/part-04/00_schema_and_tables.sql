create schema if not exists staging;
create schema if not exists core;
create schema if not exists mart;
create schema if not exists audit;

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

create table if not exists staging.live_sessions(live_id varchar(64),creator_id varchar(64),business_date varchar(64),minutes varchar(64),orders varchar(64),gmv varchar(64),is_synthetic varchar(16));
create table if not exists staging.semantic_states(state_id varchar(64),semantic_state varchar(64),example_value varchar(128),meaning varchar(512),is_synthetic varchar(16));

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

create table if not exists core.fact_order_item(order_id varchar(64) not null, date_key integer, product_key bigint, quantity integer, gross_amount decimal(18,2), payment_status varchar(64), is_synthetic boolean);
create table if not exists core.fact_shop_daily(date_key integer, store_key bigint, orders integer, units integer, revenue decimal(18,2), ad_spend decimal(18,2), is_synthetic boolean);
create table if not exists core.fact_campaign_daily(date_key integer, campaign_id varchar(64), impressions bigint, clicks bigint, spend decimal(18,2), revenue decimal(18,2), is_synthetic boolean);
create table if not exists core.fact_vending_sale(sale_id varchar(64) not null, event_ts timestamp, date_key integer, machine_key bigint, product_key bigint, quantity integer, amount decimal(18,2), payment_method varchar(64), channel_key bigint, is_synthetic boolean);
create table if not exists core.fact_vending_event(event_id varchar(64) not null, event_ts timestamp, date_key integer, machine_key bigint, event_type varchar(128), event_value varchar(256), is_synthetic boolean);
create table if not exists core.fact_inventory_movement(machine_key bigint, product_key bigint, event_ts timestamp, date_key integer, on_hand_qty integer, capacity_qty integer, movement_type varchar(64) not null default 'SNAPSHOT', source_status varchar(128) not null default 'SNAPSHOT_DERIVED', is_synthetic boolean);
create table if not exists core.fact_creator_payment(creator_payment_id varchar(64) not null, creator_key bigint, amount decimal(18,2), payment_cycle varchar(64), status varchar(64), is_synthetic boolean);

create table if not exists core.fact_transaction(transaction_id varchar(64) not null, transaction_ts timestamp, date_key integer, account_key bigint, merchant_key bigint, amount decimal(18,2), state varchar(64), is_synthetic boolean);
create table if not exists core.fact_card_transaction(card_txn_id varchar(64) not null, transaction_id varchar(64), card_token varchar(128), authorization_status varchar(64), amount decimal(18,2), is_synthetic boolean);
create table if not exists core.fact_payment(payment_id varchar(64) not null, transaction_id varchar(64), payment_ts timestamp, date_key integer, amount decimal(18,2), payment_status varchar(64), is_synthetic boolean);
create table if not exists core.fact_settlement(settlement_id varchar(64) not null, payment_id varchar(64), settlement_date date, date_key integer, settlement_amount decimal(18,2), status varchar(64), is_synthetic boolean);
create table if not exists core.fact_account_balance_daily(date_key integer, account_key bigint, closing_balance decimal(18,2), currency varchar(16), is_synthetic boolean);
create table if not exists core.fact_deposit_balance(deposit_id varchar(64) not null, account_key bigint, as_of_date date, date_key integer, amount decimal(18,2), status varchar(64), source_status varchar(128) not null default 'DEPOSIT_EVENT_AS_POSITION', is_synthetic boolean);
create table if not exists core.fact_loan(loan_id varchar(64) not null, customer_key bigint, financial_product_key bigint, principal_amount decimal(18,2), status varchar(64), origination_date date, date_key integer, is_synthetic boolean);
create table if not exists core.fact_loan_repayment(repayment_id varchar(64) not null, loan_id varchar(64), payment_date date, date_key integer, amount decimal(18,2), status varchar(64), is_synthetic boolean);

create table if not exists audit.ctl_pipeline_run(run_id varchar(128) not null, part_no integer not null, started_at timestamp not null, completed_at timestamp, status varchar(32) not null, source_count integer, notes varchar(1024), primary key(run_id));
create table if not exists audit.ctl_reconciliation(run_id varchar(128) not null, check_name varchar(128) not null, source_value decimal(38,4), target_value decimal(38,4), difference_value decimal(38,4), status varchar(16) not null, checked_at timestamp not null default getdate());
create table if not exists audit.ctl_publication_gate(run_id varchar(128) not null, layer_name varchar(64) not null, dq_status varchar(16) not null, reconciliation_status varchar(16) not null, publication_status varchar(16) not null, reason varchar(512), decided_at timestamp not null default getdate());

create table if not exists mart.daily_commerce(date_key integer, orders bigint, units bigint, gross_revenue decimal(18,2), ad_spend decimal(18,2), roas decimal(18,4));
create table if not exists mart.vending_daily(date_key integer, sales_count bigint, units bigint, sales_amount decimal(18,2), active_machines bigint);
create table if not exists mart.financial_daily(date_key integer, transaction_count bigint, transaction_amount decimal(18,2), payment_count bigint, payment_amount decimal(18,2), settlement_amount decimal(18,2));
create table if not exists mart.creator_payment_summary(creator_id varchar(64), payment_count bigint, paid_amount decimal(18,2));
