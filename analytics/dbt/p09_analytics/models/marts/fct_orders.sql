select
  order_id,
  customer_id,
  customer_name,
  region,
  order_date,
  amount,
  status,
  paid_amount
from {{ ref('int_order_enriched') }}
