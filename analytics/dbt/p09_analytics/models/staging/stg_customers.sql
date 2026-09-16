select
  cast(customer_id as varchar) as customer_id,
  trim(customer_name) as customer_name,
  upper(trim(region)) as region
from {{ source('raw', 'raw_customers') }}
