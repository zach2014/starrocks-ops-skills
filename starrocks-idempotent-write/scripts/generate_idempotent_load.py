#!/usr/bin/env python3
"""Render a safe StarRocks idempotent load script using temporary partition swap or explicit overwrite."""
import argparse


def build_temp_partition_sql(
    db: str,
    table: str,
    part_name: str,
    temp_part_name: str,
    lower_bound: str,
    upper_bound: str,
    select_sql: str,
) -> str:
    fqn = f"`{db}`.`{table}`"
    return f"""-- Pre-check: inspect table DDL, partitions, and active/recent loads
SHOW CREATE TABLE {fqn};
SHOW PARTITIONS FROM {fqn};
SHOW LOAD FROM `{db}` LIMIT 20;

-- 1. Clean up any stale temporary partition from a prior failed run
ALTER TABLE {fqn} DROP TEMPORARY PARTITION IF EXISTS `{temp_part_name}`;

-- 2. Create isolated temporary partition
ALTER TABLE {fqn} ADD TEMPORARY PARTITION `{temp_part_name}` VALUES [({lower_bound}), ({upper_bound}));

-- 3. Load deterministic dataset into temporary partition
INSERT INTO {fqn} TEMPORARY PARTITION (`{temp_part_name}`)
{select_sql.strip()};

-- 4. Quality gate: inspect loaded row count and partition state before atomic swap
SELECT COUNT(*) AS loaded_rows FROM {fqn} TEMPORARY PARTITION (`{temp_part_name}`);
SHOW TEMPORARY PARTITIONS FROM {fqn};

-- 5. Atomic partition replacement (swap only when quality gate passes)
ALTER TABLE {fqn} REPLACE PARTITION (`{part_name}`) WITH TEMPORARY PARTITION (`{temp_part_name}`);

-- 6. Cleanup temporary partition
ALTER TABLE {fqn} DROP TEMPORARY PARTITION IF EXISTS `{temp_part_name}`;
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate StarRocks temporary-partition idempotent SQL.")
    parser.add_argument("--db", required=True)
    parser.add_argument("--table", required=True)
    parser.add_argument("--part-name", required=True)
    parser.add_argument("--temp-part-name", required=True)
    parser.add_argument("--lower-bound", required=True, help="Quoted literal e.g. '2026-11-14'")
    parser.add_argument("--upper-bound", required=True, help="Quoted literal e.g. '2026-11-15'")
    parser.add_argument("--select-sql", required=True)
    args = parser.parse_args()

    print(
        build_temp_partition_sql(
            db=args.db,
            table=args.table,
            part_name=args.part_name,
            temp_part_name=args.temp_part_name,
            lower_bound=args.lower_bound,
            upper_bound=args.upper_bound,
            select_sql=args.select_sql,
        )
    )


if __name__ == "__main__":
    main()
