delete from staging.products;
copy staging.products(product_id,sku,product_name,category,unit_price,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/products/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/products.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.orders;
copy staging.orders(order_id,order_date,product_id,quantity,gross_amount,payment_status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/orders/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/orders.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.shop_daily;
copy staging.shop_daily(business_date,shop_id,orders,units,revenue,ad_spend,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/shop_daily/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/shop_daily.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.campaign_daily;
copy staging.campaign_daily(business_date,campaign_id,impressions,clicks,spend,revenue,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/campaign_daily/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/campaign_daily.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.vending_machines;
copy staging.vending_machines(machine_id,location_code,machine_model,status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/vending_machines/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/vending_machines.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.vending_sales;
copy staging.vending_sales(sale_id,machine_id,business_ts,product_id,quantity,amount,payment_method,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/vending_sales/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/vending_sales.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.machine_events;
copy staging.machine_events(event_id,machine_id,event_ts,event_type,event_value,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/machine_events/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/machine_events.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.machine_inventory;
copy staging.machine_inventory(machine_id,product_id,business_ts,on_hand_qty,capacity_qty,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/machine_inventory/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/machine_inventory.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.creators;
copy staging.creators(creator_id,creator_tier,status,display_alias,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/creators/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/creators.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.creator_payments;
copy staging.creator_payments(creator_payment_id,creator_id,amount,payment_cycle,status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/creator_payments/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/creator_payments.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.live_sessions;
copy staging.live_sessions(live_id,creator_id,business_date,minutes,orders,gmv,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/live_sessions/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/live_sessions.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.semantic_states;
copy staging.semantic_states(state_id,semantic_state,example_value,meaning,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/semantic_states/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/semantic_states.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.customers;
copy staging.customers(customer_id,customer_segment,kyc_status,profile_status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/customers/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/customers.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.accounts;
copy staging.accounts(account_id,customer_id,account_type,currency,status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/accounts/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/accounts.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.merchants;
copy staging.merchants(merchant_id,merchant_category,region_code,status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/merchants/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/merchants.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.transactions;
copy staging.transactions(transaction_id,account_id,merchant_id,transaction_ts,amount,state,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/transactions/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/transactions.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.card_transactions;
copy staging.card_transactions(card_txn_id,transaction_id,card_token,authorization_status,amount,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/card_transactions/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/card_transactions.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.payments;
copy staging.payments(payment_id,transaction_id,payment_ts,amount,payment_status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/payments/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/payments.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.settlements;
copy staging.settlements(settlement_id,payment_id,settlement_date,settlement_amount,status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/settlements/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/settlements.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.account_balances_daily;
copy staging.account_balances_daily(business_date,account_id,closing_balance,currency,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/account_balances_daily/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/account_balances_daily.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.deposits;
copy staging.deposits(deposit_id,account_id,deposit_date,amount,status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/deposits/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/deposits.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.loans;
copy staging.loans(loan_id,customer_id,principal_amount,status,origination_date,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/loans/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/loans.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';

delete from staging.loan_repayments;
copy staging.loan_repayments(repayment_id,loan_id,payment_date,amount,status,is_synthetic) from 's3://REDACTED_PROJECT_BUCKET/raw/loan_repayments/ingest_date=2026-09-11/run_id=20260911T005822Z-d58b0cc2/loan_repayments.csv' iam_role default csv ignoreheader 1 blanksasnull emptyasnull trimblanks timeformat 'auto' dateformat 'auto';
