select
  o.order_id,
  o.customer_id,
  c.customer_name,
  c.region,
  o.order_ts,
  cast(o.order_ts as date) as order_date,
  o.amount,
  o.status,
  case when o.status = 'PAID' then o.amount else cast(0 as decimal(18,2)) end as paid_amount
from {{ ref('stg_orders') }} o
left join {{ ref('stg_customers') }} c
  on o.customer_id = c.customer_id
