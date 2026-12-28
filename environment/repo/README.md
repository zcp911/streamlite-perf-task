# streamlite

A tiny event-time streaming aggregation engine (pure Python standard library).

- `StreamEngine(window_seconds=60, allowed_lateness_seconds=0)`
- `ingest(events)` — events are `(ts, key, value)`; a window `[start, start+W)`
  is final once `watermark >= start + W + allowed_lateness_seconds`; events arriving
  after their window is final are counted in `late_dropped` and ignored.
- `advance_watermark(w)` — moves the watermark forward (never backwards) and
  returns finalized `(window_start, key, total)` rows sorted by `(window_start, key)`.
- `query(key, window_start)` — sum for that key/window, or `None` if no event.

Run: `python -m pytest -q tests/test_smoke.py` and `python -m bench.bench`.
