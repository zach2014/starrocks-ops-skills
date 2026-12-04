#!/usr/bin/env python3
"""Generate diagnostic SQL queries and bounded refresh commands for StarRocks Async MVs."""
import argparse
from datetime import date, timedelta


def iter_partition_ranges(start: date, end: date, step_days: int):
    cur = start
    idx = 1
    while cur <= end:
        b_end = min(cur + timedelta(days=step_days - 1), end)
        yield idx, cur, b_end
        cur = b_end + timedelta(days=1)
        idx += 1


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate StarRocks Async MV inspection and bounded refresh SQL."
    )
    parser.add_argument("--db", required=True, help="Target database name")
    parser.add_argument("--mv", required=True, help="Asynchronous materialized view name")
    parser.add_argument("--start-date", help="Optional start date YYYY-MM-DD for bounded refresh")
    parser.add_argument("--end-date", help="Optional end date YYYY-MM-DD (inclusive)")
    parser.add_argument("--step-days", type=int, default=7, help="Days per refresh batch")
    args = parser.parse_args()

    fqn = f"`{args.db}`.`{args.mv}`"
    print("-- 1. Inspect MV status, DDL, and active queries")
    print(f"SHOW MATERIALIZED VIEWS FROM `{args.db}` WHERE NAME = '{args.mv}';")
    print(f"SHOW CREATE MATERIALIZED VIEW {fqn};")
    print("SHOW PROC '/current_queries';")
    print()
    print("-- 2. Inspect recent task runs, timeouts, and errors")
    print(
        "SELECT * FROM information_schema.task_runs "
        f"WHERE `definition` LIKE '%{args.mv}%' ORDER BY `create_time` DESC LIMIT 20;"
    )
    print()

    if args.start_date and args.end_date:
        start = date.fromisoformat(args.start_date)
        end = date.fromisoformat(args.end_date)
        if end < start:
            raise SystemExit("--end-date must be >= --start-date")
        if args.step_days < 1:
            raise SystemExit("--step-days must be >= 1")

        print("-- 3. Bounded partition refresh batches (adjust partition literal format to match DDL)")
        for idx, b_start, b_end in iter_partition_ranges(start, end, args.step_days):
            next_day = (b_end + timedelta(days=1)).isoformat()
            print(
                f"-- Batch {idx:02d}: [{b_start.isoformat()} .. {b_end.isoformat()}]
"
                f"REFRESH MATERIALIZED VIEW {fqn} "
                f"PARTITION START ('{b_start.isoformat()}') END ('{next_day}') WITH SYNC MODE;"
            )


if __name__ == "__main__":
    main()
