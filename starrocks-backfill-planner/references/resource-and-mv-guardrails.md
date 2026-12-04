# StarRocks Backfill Guardrails

## Resource Group Example
```sql
CREATE RESOURCE GROUP IF NOT EXISTS backfill_rg
TO (user = 'etl_backfill_user')
WITH (
    'cpu_core_limit' = '8',
    'mem_limit' = '20%',
    'concurrency_limit' = '3',
    'type' = 'normal'
);
```

## Compaction, Version & Cascade Guardrails
- Avoid high-concurrency micro-batch writes that create excessive rowsets/versions (`-235` / high compaction score).
- Monitor `SHOW BACKENDS;`, `SHOW FRONTENDS;`, and `SHOW PROC '/current_queries';` during pilot batches to catch CPU saturation, memory pressure, or compaction backlog early.

## Async Materialized View Controls to Inspect
- `SHOW MATERIALIZED VIEWS;` — list async MVs and refresh status.
- `partition_refresh_number` — caps partitions refreshed per single MV refresh task.
- `auto_refresh_partitions_limit` — bounds how many recent partitions auto-refresh tracks.
- `excluded_trigger_tables` — prevents dimension table updates from triggering broad historical MV rebuilds.
