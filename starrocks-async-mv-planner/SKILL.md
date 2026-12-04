---
name: starrocks-async-mv-planner
description: Diagnose, plan, and guard incremental vs. full refreshes of StarRocks Asynchronous Materialized Views (Async MVs). Covers partition alignment, refresh triggers and properties (partition_refresh_number, auto_refresh_partitions_limit, excluded_trigger_tables), query rewrite/timeout/failure root causes, non-incremental SQL operators/joins/aggregations, and backfill cascade prevention. Use when debugging why a StarRocks async MV fell back to full refresh, failed or timed out during refresh, or needs safe refresh planning during backfills.
---

# StarRocks Async Materialized View Refresh Planner & Troubleshooter

Plan and troubleshoot **StarRocks Asynchronous Materialized Views (Async MVs)** so incremental partition refreshes stay fast, predictable, and safe during backfills, query rewrites, and schema/data changes.

## Diagnostic & Planning Workflow

1. **Inspect MV Definition, Status, Rewrite & Task History**:
   - Inspect MV DDL (`SHOW CREATE MATERIALIZED VIEW <mv_name>`) and runtime state (`SHOW MATERIALIZED VIEWS`).
   - Check refresh task execution history, timeouts, and failure reasons in `information_schema.task_runs` / `information_schema.tasks` (when available in your StarRocks version), plus `fe.log` / `be.INFO` and `SHOW PROC '/current_queries'`.
2. **Determine Incremental vs. Full Refresh Eligibility**:
   - Check whether the MV is **partition-aligned** with base table partition columns/expressions (e.g., `date_trunc('day', dt)` or direct date/range/list partition alignment).
   - Identify SQL constructs that force full refresh, block query rewrite, or prevent partition-level incremental refresh (such as unaligned partition expressions, certain non-partition-key joins/aggregations, window functions, or volatile/non-deterministic expressions depending on StarRocks version).
3. **Audit Refresh Properties, Timeouts & Backfill Cascade Risk**:
   - Check `partition_refresh_number` (caps partitions refreshed per single refresh task).
   - Check `auto_refresh_partitions_limit` (bounds how many recent partitions auto-refresh tracks).
   - Check `excluded_trigger_tables` (prevents dimension table changes from triggering broad historical MV rebuilds).
   - When a base table is backfilling, verify whether auto-refresh will trigger immediately on every slice or whether manual/bounded `REFRESH MATERIALIZED VIEW ... PARTITION (...)` should be used to avoid refresh timeouts or resource contention.
4. **Plan & Verify Execution**:
   - Choose explicit bounded partition refresh (`REFRESH MATERIALIZED VIEW <mv> PARTITION (...) WITH SYNC MODE` or async task monitoring) over unthrottled full refresh when targeting specific ranges.
   - Verify post-refresh state via `SHOW MATERIALIZED VIEWS` (`last_refresh_state`, partition refresh status), query rewrite behavior, and row-count/metric reconciliation against base tables.

## Output Structure

When diagnosing or planning an Async MV refresh, organize the response into:
- **Root Cause / Eligibility Assessment** (incremental vs. full refresh cause, partition alignment, rewrite/timeout/failure reason)
- **Refresh Properties & Guardrail Adjustments** (`partition_refresh_number`, `auto_refresh_partitions_limit`, `excluded_trigger_tables`, `ALTER MATERIALIZED VIEW` settings)
- **Execution & Verification Steps** (bounded refresh SQL, monitoring queries, success checks)
