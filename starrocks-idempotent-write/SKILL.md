---
name: starrocks-idempotent-write
description: Generate idempotent StarRocks data write, partition overwrite, temporary partition swap, and Primary Key upsert SQL/scripts while preventing Aggregate SUM duplication, dynamic partition holes, non-deterministic rows, and import/compaction cascades. Use when writing, refactoring, or auditing StarRocks ETL/ELT loads.
---

# StarRocks Idempotent Write

Design StarRocks write patterns that produce identical state under retries and replays without exposing partial or corrupted data or degrading cluster health.

## Methodology & Guardrails

1. **Mitigate first & verify top-down**:
   - Inspect target `SHOW CREATE TABLE`, `SHOW PARTITIONS FROM <table>`, `SHOW LOAD`, and relevant FE/BE logs (`fe.log`, `be.INFO`) before modifying production tables.
   - Distinguish load/publish failures from query/compaction degradation so retries do not amplify existing backpressure.
2. **Match table model to write semantics**:
   - **Duplicate Key (`INSERT OVERWRITE`)**: Use atomic partition overwrite for deterministic partition-scoped batch rebuilds. Prefer explicit partition names or bounded partition lists over `PARTITION (*)` when upstream partitions can be missing—`PARTITION (*)` will not drop old partitions absent from the query result.
   - **Primary Key (`INSERT INTO` / `PARTIAL UPDATE`)**: Rely on key-level upsert semantics only when the incoming projection is **strictly deduplicated** on the primary key using deterministic ordering (`ROW_NUMBER() OVER (PARTITION BY <pk> ORDER BY <ts_col> DESC, <tie_breaker> DESC)`). Never use non-deterministic tie-breakers or missing order keys.
   - **Aggregate Key (`SUM` / `REPLACE_IF_NOT_NULL`)**: Do **not** use `SUM` metric columns for replayable incremental loads unless paired with a strict partition/table replacement strategy; repeated `INSERT INTO` inflates additive metrics. Prefer Primary Key + overwrite/upsert for mutable entities and metrics.
3. **Stage in temporary partitions for high-value tables**:
   - Create a temporary partition (`ALTER TABLE ... ADD TEMPORARY PARTITION ...`), load into `TEMPORARY PARTITION (...)`, run data quality checks (row counts, null keys, duplicate/date bounds), and atomically swap (`ALTER TABLE ... REPLACE PARTITION (...) WITH TEMPORARY PARTITION (...)`).
   - Always clean up leftover temporary partitions on failure or completion (`ALTER TABLE ... DROP TEMPORARY PARTITION ...`).
4. **Enforce determinism & schema/partition alignment**:
   - Eliminate `rand()`, `uuid()`, unseeded sampling, or `NOW()`/`CURRENT_TIMESTAMP()` inside row transformations unless explicitly stamped as an audit metadata column rather than business logic.
   - Ensure partition bounds, data types, and distribution keys match the target table definition.

## Workflow

1. Identify target table model (`Duplicate`, `Primary Key`, `Aggregate`, `Unique`), partition strategy (range/list/unpartitioned), and write grain (full partition, incremental batch, partial column update).
2. Choose the safest atomic pattern (`INSERT OVERWRITE` with explicit partitions vs. `TEMPORARY PARTITION` staging + `REPLACE PARTITION` vs. deduplicated Primary Key `INSERT INTO`).
3. Include pre-check/post-check SQL assertions (row count, key uniqueness/bounds, `SHOW LOAD` / partition check) and cleanup steps.
4. Highlight StarRocks-specific risks (`PARTITION (*)` omitting missing partitions, Aggregate `SUM` double-counting, rowset/version buildup, or import/compaction cascades).
