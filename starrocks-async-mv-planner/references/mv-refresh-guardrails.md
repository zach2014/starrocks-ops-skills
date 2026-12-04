# StarRocks Async Materialized View Refresh Guardrails

## Common Causes of Unexpected Full Refresh, Timeout, or Refresh Failure
1. **Partition Misalignment**: Base table partition column/granularity does not align cleanly with MV partition expression (for example, base table partitioned by `dt` with incompatible type/expression or unpartitioned base table).
2. **Non-Partition-Aligned Joins / Window / Volatile Functions**: Complex query patterns or volatile expressions (`rand()`, `uuid()`, `now()`) can limit incremental partition pruning, affect transparent query rewrite, or produce non-deterministic results.
3. **Unbounded Backfill Cascade & Timeouts**: When a base table is backfilled across many partitions while async refresh is auto-triggered without caps, refresh tasks can queue, time out, or consume excessive compute/memory.

## Key MV Properties (`ALTER MATERIALIZED VIEW`)
```sql
ALTER MATERIALIZED VIEW db.mv_name SET (
    'partition_refresh_number' = '1',
    'auto_refresh_partitions_limit' = '7',
    'excluded_trigger_tables' = 'db.dim_table'
);
```

- `partition_refresh_number`: Limits how many partitions a single refresh job processes at once.
- `auto_refresh_partitions_limit`: Limits how many most-recent partitions auto-refresh evaluates/refreshes (`-1` means all partitions).
- `excluded_trigger_tables`: Prevents updates on listed dimension/auxiliary tables from automatically triggering MV refreshes.
