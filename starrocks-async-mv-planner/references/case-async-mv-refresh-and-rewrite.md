# Case Studies: StarRocks Async MV Refresh Fallback, Timeouts & Cascade

## Case 1: Async MV Falling Back to Full Refresh After Partition Expression / Alignment Mismatch
- **Symptom**: A daily-partitioned asynchronous materialized view that previously refreshed only recent partitions began refreshing a broad range or full set of partitions, taking much longer than expected.
- **Root Cause**: The MV partition expression or base table partition alignment/granularity changed or was not aligned with the partition column in a way that allowed incremental partition pruning.
- **Investigation Steps**:
  1. Run `SHOW CREATE MATERIALIZED VIEW dw.mv_order_daily;` and `SHOW PARTITIONS FROM dw.mv_order_daily;` alongside base table partitions.
  2. Inspect recent task runs in `information_schema.task_runs` and check `fe.log` for refresh planning details.
- **Resolution & Prevention**:
  - Align the MV partition definition (`PARTITION BY date_trunc('day', order_dt)` or matching partition column/type) with the base table and verify incremental partition behavior on a small partition range first.

## Case 2: Dimension Table Update Triggering Broad MV Refresh and Task Timeout
- **Symptom**: A small update or dimension table sync caused a large fact-joined async MV to trigger a heavy refresh that queued or timed out.
- **Root Cause**: All referenced tables acted as refresh triggers without `excluded_trigger_tables` configured, and `partition_refresh_number` was too high for the available compute budget.
- **Investigation Steps**:
  1. Check `information_schema.task_runs` and `SHOW PROC '/current_queries';` for long-running or timed-out MV refresh tasks.
  2. Inspect MV properties with `SHOW CREATE MATERIALIZED VIEW` and check `fe.log` / `be.INFO` for timeout or memory errors.
- **Resolution & Prevention**:
  - Set `excluded_trigger_tables` for slowly changing or small dimension tables when appropriate, cap `partition_refresh_number` and `auto_refresh_partitions_limit`, and run bounded partition refreshes in batches.

## Case 3: Volatile Function (`now()` / `rand()`) Affecting Refresh Determinism or Query Rewrite
- **Symptom**: An async MV either failed incremental assumptions or was not selected for transparent query rewrite (`EXPLAIN`) on analytical queries.
- **Root Cause**: The MV definition included volatile/non-deterministic expressions (such as `now()` or `rand()`) or unsupported constructs for rewrite/incremental refresh.
- **Investigation Steps**:
  1. Inspect the MV query definition and run `EXPLAIN` on representative BI queries to see whether the MV is rewritten or pruned.
  2. Review MV refresh logs and task status for errors or unexpected full rebuilds.
- **Resolution & Prevention**:
  - Replace volatile expressions with deterministic date/column predicates and parameterize relative time filters at query time rather than baking `now()` into the MV definition.
