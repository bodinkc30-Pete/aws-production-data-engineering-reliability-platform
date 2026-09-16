-- Part 27 workload monitoring for both provisioned and Serverless evidence.
select
    query_id,
    status,
    query_type,
    elapsed_time,
    queue_time,
    execution_time,
    planning_time,
    returned_rows,
    returned_bytes,
    query_priority,
    compute_type,
    trim(query_text) as query_text
from sys_query_history
where start_time >= dateadd(hour, -1, current_timestamp)
order by start_time desc;

-- Queue time and execution time are deliberately reported separately.
-- For Redshift Serverless service_class_id is -1, so do not invent WLM queue labels.

-- Query-monitoring policy target:
-- max_query_execution_time = 60 seconds
-- max_scan_row_count = 5000000
-- action = ABORT
