#!/usr/bin/env python3
"""Generate date/partition batches and health check SQL for StarRocks backfills."""
import argparse
from datetime import date, timedelta


def iter_batches(start: date, end: date, batch_days: int):
    cur = start
    idx = 1
    while cur <= end:
        batch_end = min(cur + timedelta(days=batch_days - 1), end)
        yield idx, cur, batch_end
        cur = batch_end + timedelta(days=1)
        idx += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan contiguous date batches for StarRocks backfill.")
    parser.add_argument("--start-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end-date", required=True, help="YYYY-MM-DD (inclusive)")
    parser.add_argument("--batch-days", type=int, default=7)
    parser.add_argument("--concurrency", type=int, default=2)
    args = parser.parse_args()

    start = date.fromisoformat(args.start_date)
    end = date.fromisoformat(args.end_date)
    if end < start:
        raise SystemExit("--end-date must be >= --start-date")
    if args.batch_days < 1 or args.concurrency < 1:
        raise SystemExit("--batch-days and --concurrency must be >= 1")

    print("-- Pre-flight cluster & query health checks")
    print("SHOW BACKENDS;")
    print("SHOW FRONTENDS;")
    print("SHOW PROC '/current_queries';")
    print("SHOW MATERIALIZED VIEWS;")
    print()
    print(f"-- Recommended max concurrent write jobs per table: {args.concurrency}")
    for idx, b_start, b_end in iter_batches(start, end, args.batch_days):
        print(f"Batch {idx:02d}: {b_start.isoformat()} .. {b_end.isoformat()}")


if __name__ == "__main__":
    main()
