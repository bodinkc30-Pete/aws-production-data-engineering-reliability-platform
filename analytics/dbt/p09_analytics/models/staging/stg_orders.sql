select
  cast(order_id as varchar) as order_id,
  cast(customer_id as varchar) as customer_id,
  cast(order_ts as timestamp) as order_ts,
  cast(amount as decimal(18,2)) as amount,
  upper(trim(status)) as status
from {{ source('raw', 'raw_orders') }}
