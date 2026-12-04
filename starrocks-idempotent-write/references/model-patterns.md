# StarRocks Write Patterns by Table Model

| Table Model | Recommended Replay Pattern | Key Hazard | Mitigation |
| --- | --- | --- | --- |
| `DUPLICATE KEY` | `INSERT OVERWRITE t PARTITION (p1, p2) SELECT ...` or `TEMPORARY PARTITION` swap | `PARTITION (*)` leaves stale partitions when upstream omits a slice | Pass explicit partition list; stage via `TEMPORARY PARTITION` |
| `PRIMARY KEY` | Deduplicated `INSERT INTO t SELECT ...` (with deterministic `ROW_NUMBER()`) | Duplicate keys in source batch or non-deterministic `ORDER BY` | Deduplicate subquery on PK before `INSERT INTO`; add tie-breaker column |
| `AGGREGATE KEY` | Full partition/table overwrite or `TEMPORARY PARTITION` swap | `SUM` / `REPLACE_IF_NOT_NULL` double-counts on repeated `INSERT INTO` | Avoid incremental `INSERT INTO` on additive metrics; prefer `PRIMARY KEY` |
| `UNIQUE KEY` | Deduplicated `INSERT INTO t SELECT ...` or partition overwrite | Unsorted/ambiguous updates | Prefer `PRIMARY KEY` model for modern StarRocks workloads |

## Diagnostic & Rollback Triage Commands
- Inspect cluster and running queries: `SHOW BACKENDS; SHOW FRONTENDS; SHOW PROC '/current_queries';`
- Inspect load jobs & publish state: `SHOW LOAD FROM <db>;`
- Inspect logs by ID: `grep "<query_id>" fe.log` and `grep "<instance_id>" be.INFO`
