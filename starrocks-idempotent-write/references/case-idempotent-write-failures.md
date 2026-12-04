# Case Studies: StarRocks Idempotent Write & Replay Failures

## Case 1: Aggregate Key Table Double-Counting on Task Retry
- **Symptom**: An hourly/daily ETL job writing into an `AGGREGATE KEY` table with `SUM(gmv)` and `SUM(order_cnt)` was retried after a transient scheduler timeout, causing reported GMV and order counts for the target day to jump roughly 2x.
- **Root Cause**: The job used `INSERT INTO` into an `AGGREGATE KEY` table where additive metrics (`SUM`) accumulate across every imported batch. Retrying the same slice appended duplicate rows rather than replacing the slice.
- **Investigation Steps**:
  1. Inspect table DDL with `SHOW CREATE TABLE dw.dws_sales_agg;` to verify the key model and metric aggregation functions (`SUM`).
  2. Check recent load history with `SHOW LOAD FROM dw;` and task retry logs in `fe.log` to confirm the same date slice was written twice.
- **Resolution & Prevention**:
  - Migrate mutable/replayable summary tables to `PRIMARY KEY` or use atomic partition replacement (`TEMPORARY PARTITION` + `REPLACE PARTITION` / `INSERT OVERWRITE` on explicit partitions) instead of `INSERT INTO` with `SUM` columns.
  - Add post-load reconciliation assertions against source/staging totals before marking the batch complete.

## Case 2: `INSERT OVERWRITE ... PARTITION (*)` Leaving Stale Data When Upstream Omits a Slice
- **Symptom**: A downstream daily report showed unexpected residual rows for a date partition after an upstream partition was intentionally empty or missing during a replay using `INSERT OVERWRITE dw.dwd_events PARTITION (*) SELECT ...`.
- **Root Cause**: In StarRocks, `INSERT OVERWRITE ... PARTITION (*)` only overwrites partitions present in the `SELECT` output; partitions absent from the result set are not automatically cleared.
- **Investigation Steps**:
  1. Run `SHOW PARTITIONS FROM dw.dwd_events;` to compare existing partitions against the expected replay window.
  2. Check upstream source counts for the missing date slice to confirm whether zero rows were produced or upstream failed silently.
- **Resolution & Prevention**:
  - Pass an explicit partition list or use a controlled `TEMPORARY PARTITION` + `REPLACE PARTITION` workflow for deterministic partition ranges.
  - Add an upstream completeness gate so missing source partitions halt or explicitly clear the target partition before swap.

## Case 3: Non-Deterministic Deduplication Causing Drift Across Replays
- **Symptom**: Re-running a `PRIMARY KEY` load for the same historical date range produced slightly different attribute values (`status`, `updated_at`, `channel`) across two replays even though source data appeared unchanged.
- **Root Cause**: The staging `SELECT` used `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY event_time DESC)` without a deterministic tie-breaker when multiple events shared the exact same `event_time`, or included non-deterministic expressions (`uuid()`, `rand()`).
- **Investigation Steps**:
  1. Inspect the ETL query plan and `ROW_NUMBER()` window specification.
  2. Query source rows with identical `(order_id, event_time)` to verify tie-breaking ambiguity.
- **Resolution & Prevention**:
  - Add a deterministic secondary sort key (such as `ORDER BY event_time DESC, event_seq DESC, ingest_ts DESC`) and remove non-deterministic functions from business projections.
