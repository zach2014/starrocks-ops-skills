# Case Studies: StarRocks Backfill Version Storms & Resource Contention

## Case 1: High-Concurrency Single-Day Backfill Triggering `-235` (`too many versions`) and Compaction Backlog
- **Symptom**: A 180-day historical backfill was launched as 180 parallel single-day write jobs against a partitioned StarRocks table. Mid-run, write jobs failed with `-235` (`too many versions`) and `SHOW BACKENDS` showed rising compaction pressure across BE nodes.
- **Root Cause**: Firing many concurrent small write tasks generated frequent rowsets/versions faster than background compaction could merge them, pushing tablets past the version limit.
- **Investigation Steps**:
  1. Inspect BE status and running queries via `SHOW BACKENDS;` and `SHOW PROC '/current_queries';`.
  2. Check `be.INFO` for version count / compaction warnings on affected tablets and review active job concurrency.
- **Resolution & Prevention**:
  - Stop/drain excess parallel write jobs, allow background compaction to catch up until version counts stabilize, and switch to contiguous multi-day batches (such as weekly/monthly slices) with low per-table concurrency (`2` to `4`).

## Case 2: Unisolated Backfill Starving Live BI Queries and Causing Cascade Slowdowns
- **Symptom**: During a daytime backfill of 90 days of traffic data, live BI dashboard queries timed out and overall cluster response degraded sharply.
- **Root Cause**: Backfill sessions shared default compute and memory pools with interactive BI workloads without a dedicated Resource Group or concurrency cap, saturating BE CPU/memory and causing cascading slowdowns.
- **Investigation Steps**:
  1. Check `SHOW PROC '/current_queries';` and `SHOW BACKENDS;` to identify heavy backfill queries holding CPU/memory.
  2. Check `fe.log` and `be.INFO` for memory pressure, slow execution, or lock/publish contention.
- **Resolution & Prevention**:
  - Assign backfill jobs to a dedicated `Resource Group` (`cpu_core_limit`, `mem_limit`, `concurrency_limit`), run large historical backfills during off-peak windows, and validate latency after pilot batches before scaling out.

## Case 3: Base Table Backfill Triggering Unthrottled Downstream Async MV Rebuilds
- **Symptom**: Backfilling 60 days of a base fact table caused multiple downstream asynchronous materialized views to trigger overlapping refresh tasks and saturate cluster compute.
- **Root Cause**: Downstream async MVs had automatic refresh enabled with wide partition windows (`auto_refresh_partitions_limit` or `partition_refresh_number` unthrottled) while base table partitions were updated in rapid succession.
- **Investigation Steps**:
  1. Run `SHOW MATERIALIZED VIEWS;` and inspect `information_schema.task_runs` to see queued or running MV refresh tasks.
  2. Check MV properties (`partition_refresh_number`, `auto_refresh_partitions_limit`, `excluded_trigger_tables`).
- **Resolution & Prevention**:
  - Throttle MV refresh properties (`partition_refresh_number`, `auto_refresh_partitions_limit`, `excluded_trigger_tables`) or coordinate bounded partition refreshes after base table batches complete.
