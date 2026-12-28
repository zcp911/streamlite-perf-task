"""Deterministic synthetic event stream and workload generator (stdlib only)."""

import random

WINDOW_SECONDS = 60


def make_events(n: int = 20000, n_keys: int = 200, seed: int = 7,
                out_of_order_rate: float = 0.15):
    """Return n events as (ts, key, value): ts increases overall, ~15% arrive late."""
    rng = random.Random(seed)
    ts = 0
    events = []
    for _ in range(n):
        ts += rng.randint(0, 20)
        t = ts
        if rng.random() < out_of_order_rate:
            t = ts - rng.randint(1, 900)
            if t < 0:
                t = 0
        key = f"k{rng.randrange(n_keys):04d}"
        value = round(rng.uniform(-20.0, 80.0), 2)
        events.append((t, key, value))
    return events


def make_workload(events, n_queries: int = 300, n_watermarks: int = 30, seed: int = 11):
    """Return (queries, watermarks): queries are (key, window_start) pairs."""
    rng = random.Random(seed)
    max_ts = max(e[0] for e in events)
    queries = []
    for _ in range(n_queries):
        e = events[rng.randrange(len(events))]
        queries.append((e[1], (e[0] // WINDOW_SECONDS) * WINDOW_SECONDS))
    watermarks = sorted(rng.randint(0, max_ts) for _ in range(n_watermarks))
    return queries, watermarks
