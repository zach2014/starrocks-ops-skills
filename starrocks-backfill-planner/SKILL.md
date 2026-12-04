---
name: starrocks-backfill-planner
description: Plan, batch, and safeguard historical or late-arriving data backfills on StarRocks MPP clusters. Covers resource group isolation, batching to prevent too-many-versions (-235), upstream/downstream lineage and async materialized view impact, and rollback readiness. Use when backfilling partitions, replaying historical dates, or handling late data in StarRocks.
---

# StarRocks Backfill Planner

Execute StarRocks backfills safely without starving live BI queries, creating tablet version storms (`-235`), or triggering unthrottled materialized view cascades.

## Pre-Backfill Checks

1. **Lineage & Downstream Impact**:
   - Identify downstream tables, ETL jobs, and **asynchronous materialized views** (`SHOW MATERIALIZED VIEWS`) referencing the target table/partitions.
   - Check whether async materialized views have automatic refresh enabled and inspect `partition_refresh_number`, `auto_refresh_partitions_limit`, and `excluded_trigger_tables`.
2. **Volume & Compaction Budget**:
   - Estimate affected partitions, total row/data volume, and time span.
   - Never fire hundreds or thousands of tiny single-day/single-hour write jobs concurrently against the same table—small rowsets accumulate versions and can trigger `-235` (`too many versions`) or heavy compaction stalls.
3. **Recovery & Rollback Readiness**:
   - Verify whether catalog trash (`catalog_trash_expire_second`), snapshot backups (`BACKUP` / `RESTORE`), or temporary partition swaps are available before modifying historical ranges.

## Execution Strategy

1. **Isolate Compute & Concurrency**:
   - Run backfill sessions under a dedicated **Resource Group** (`CREATE RESOURCE GROUP ...`) with bounded `cpu_core_limit`, `mem_limit`, and `concurrency_limit` so ad-hoc/BI queries retain headroom.
   - Cap concurrent write jobs per target table (typically `2` to `4` depending on BE count and rowset size).
2. **Batch Contiguous Partitions**:
   - Group contiguous partitions into controlled batches (for example, weekly or monthly slices rather than 365 single-partition jobs) so each job writes substantial segments cleanly.
   - Order batches chronologically or by business priority (most recent/active partitions first when SLA-driven, or oldest-to-newest when sequential state matters).
3. **Validate Between Batches**:
   - Check row counts, partition coverage, and key business metrics after initial pilot batch(es) before scaling out across the full window.

## Output Structure

When creating a backfill plan, provide:
- **Scope & Risk Summary** (date/partition range, affected tables/MVs, main failure modes)
- **Resource Group & Concurrency Settings**
- **Batched Execution Schedule** (batch size, ordering, SQL/command pattern)
- **Validation & Rollback Plan**
