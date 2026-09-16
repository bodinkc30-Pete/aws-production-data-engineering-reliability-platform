select *
from {{ ref('fct_orders') }}
where status not in ('PAID','CANCELLED')
