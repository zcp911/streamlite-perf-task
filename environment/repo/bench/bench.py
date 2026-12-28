"""Benchmark: ingest + queries + watermark advances on a fixed synthetic stream.

Usage:
    python -m bench.bench --events 20000 --keys 200 --queries 300 --runs 3
Prints JSON: ingest_ms / query_ms / watermark_ms (median over runs) and totals.
"""

import argparse
import json
import time

from bench.gen_events import make_events, make_workload
from streamlite import StreamEngine


def run_once(events, queries, watermarks, window_seconds):
    t0 = time.perf_counter()
    eng = StreamEngine(window_seconds=window_seconds)
    eng.ingest(events)
    ingest = time.perf_counter() - t0

    t0 = time.perf_counter()
    for key, w_start in queries:
        eng.query(key, w_start)
    query = time.perf_counter() - t0

    t0 = time.perf_counter()
    for wm in watermarks:
        eng.advance_watermark(wm)
    wm_t = time.perf_counter() - t0
    return ingest, query, wm_t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", type=int, default=20000)
    ap.add_argument("--keys", type=int, default=200)
    ap.add_argument("--queries", type=int, default=300)
    ap.add_argument("--watermarks", type=int, default=30)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--window", type=int, default=60)
    args = ap.parse_args()

    events = make_events(args.events, args.keys, args.seed)
    queries, watermarks = make_workload(events, args.queries, args.watermarks, args.seed + 4)

    runs = []
    for _ in range(args.runs):
        runs.append(run_once(events, queries, watermarks, args.window))

    def med(i):
        return sorted(r[i] for r in runs)[len(runs) // 2] * 1000.0

    ingest_ms, query_ms, wm_ms = med(0), med(1), med(2)
    print(json.dumps({"ingest_ms": round(ingest_ms, 1),
                      "query_ms": round(query_ms, 1),
                      "watermark_ms": round(wm_ms, 1),
                      "total_ms": round(ingest_ms + query_ms + wm_ms, 1),
                      "events": args.events, "queries": args.queries,
                      "watermarks": args.watermarks, "runs": args.runs}))


if __name__ == "__main__":
    main()
