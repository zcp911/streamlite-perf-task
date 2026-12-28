"""Hidden verifier for the streamlite Performance Optimization task (20 tests).

Run:  SE_REPO=/app/repo pytest -q /tests/test_hidden.py
The oracle (baseline_ref.RefEngine) is a pristine copy of the original slow
implementation. Results must match it (same rows, same query values within 1e-9
relative) and the candidate must be >= 10x faster on the benchmark workloads.
"""
import hashlib
import json
import os
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("SE_REPO", "/app/repo"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))

import gen_ref as gen            # noqa: E402
import baseline_ref as ref       # noqa: E402
import streamlite as cand        # noqa: E402

SPEEDUP_REQUIRED = 10.0


def _approx_equal(a, b, rel=1e-9):
    if a == b:
        return True
    if a is None or b is None:
        return False
    return abs(a - b) <= rel * max(1.0, abs(a), abs(b))


def _cmp_rows(got, want, ctx=""):
    assert len(got) == len(want), f"{ctx}: rows {len(got)} != {len(want)}"
    for i, (g, w) in enumerate(zip(got, want)):
        assert g[0] == w[0] and g[1] == w[1], f"{ctx}: row {i} key {g[:2]} != {w[:2]}"
        assert _approx_equal(g[2], w[2]), f"{ctx}: row {i} sum {g[2]} != {w[2]}"


def _run_ops(Engine, ops, window, lateness):
    """Run an op script on one engine and record every observable output."""
    eng = Engine(window_seconds=window, allowed_lateness_seconds=lateness)
    out = []
    for kind, arg in ops:
        if kind == "ingest":
            eng.ingest(arg)
            out.append(("i", eng.ingested, eng.late_dropped))
        elif kind == "query":
            out.append(("q", eng.query(*arg)))
        else:
            out.append(("a", [(int(r[0]), r[1], float(r[2])) for r in eng.advance_watermark(arg)]))
    return out


def _compare_ops_engines(Engine, window, lateness, seed, rounds=25, n_events=200):
    rng = random.Random(seed)
    ops = []
    t = 0
    for rnd in range(rounds):
        ev = []
        for _ in range(n_events):
            t += rng.randint(0, 20)
            ts = t
            if rng.random() < 0.2:
                ts = max(0, t - rng.randint(1, 900))
            ev.append((ts, f"k{rng.randrange(24):02d}", round(rng.uniform(-10, 90), 2)))
        ops.append(("ingest", ev))
        for _ in range(15):
            w = rng.randrange(0, max(t, 60) + 60)
            ops.append(("query", (f"k{rng.randrange(24):02d}", (w // window) * window)))
        if rnd % 2 == 0:
            ops.append(("advance", rng.randint(0, t)))
    return _run_ops(Engine, ops, window, lateness)


# --------------------------------------------------------------------------
# correctness (1-16)
# --------------------------------------------------------------------------
def test_01_public_api_surface():
    eng = cand.StreamEngine(window_seconds=60, allowed_lateness_seconds=0)
    assert eng.window_seconds == 60 and eng.allowed_lateness_seconds == 0
    assert eng.ingested == 0 and eng.late_dropped == 0
    eng2 = cand.StreamEngine()
    assert eng2.window_seconds == 60 and eng2.allowed_lateness_seconds == 0
    for bad in (0, -5):
        try:
            cand.StreamEngine(window_seconds=bad)
            raise AssertionError("window_seconds<=0 must raise ValueError")
        except ValueError:
            pass
    try:
        cand.StreamEngine(allowed_lateness_seconds=-1)
        raise AssertionError("allowed_lateness<0 must raise ValueError")
    except ValueError:
        pass


def test_02_basic_tumbling_sums_and_boundaries():
    eng = cand.StreamEngine(window_seconds=60)
    eng.ingest([(0, "a", 1.0), (59, "a", 2.0), (60, "a", 4.0), (119, "a", 8.0)])
    assert _approx_equal(eng.query("a", 0), 3.0)
    assert _approx_equal(eng.query("a", 60), 12.0)
    assert eng.query("a", 120) is None
    assert eng.ingested == 4


def test_03_unknown_key_or_window_returns_none():
    eng = cand.StreamEngine()
    eng.ingest([(10, "a", 1.0)])
    assert eng.query("b", 0) is None
    assert eng.query("a", 60) is None
    assert eng.query("a", 999) is None


def test_04_watermark_finalizes_sorted_rows():
    eng = cand.StreamEngine(window_seconds=60)
    eng.ingest([(10, "b", 1.0), (10, "a", 2.0), (70, "a", 5.0), (5, "b", 3.0)])
    rows = eng.advance_watermark(60)
    _cmp_rows(rows, [(0, "a", 2.0), (0, "b", 4.0)], "wm60")
    assert _approx_equal(eng.query("a", 0), 2.0)
    assert _approx_equal(eng.query("a", 60), 5.0)
    assert eng.advance_watermark(60) == []


def test_05_late_events_after_finalization_are_dropped_and_counted():
    eng = cand.StreamEngine(window_seconds=60)
    eng.ingest([(10, "a", 1.0)])
    assert eng.advance_watermark(60) == [(0, "a", 1.0)]
    eng.ingest([(20, "a", 100.0), (0, "a", 5.0)])
    assert eng.late_dropped == 2
    assert eng.ingested == 3
    assert _approx_equal(eng.query("a", 0), 1.0)


def test_06_allowed_lateness_delays_finalization():
    eng = cand.StreamEngine(window_seconds=60, allowed_lateness_seconds=30)
    eng.ingest([(10, "a", 1.0), (40, "a", 2.0)])
    assert eng.advance_watermark(60) == []
    assert eng.advance_watermark(89) == []
    rows = eng.advance_watermark(90)
    _cmp_rows(rows, [(0, "a", 3.0)], "wm90")
    # at watermark 90 the window is final: ts=29 would be at boundary end+lat exactly
    eng.ingest([(29, "a", 7.0)])
    assert eng.late_dropped == 1


def test_07_watermark_never_moves_backwards():
    eng = cand.StreamEngine(window_seconds=60)
    eng.ingest([(10, "a", 1.0), (130, "a", 2.0)])
    assert eng.advance_watermark(200) == [(0, "a", 1.0), (120, "a", 2.0)]
    assert eng.advance_watermark(100) == []
    assert eng.advance_watermark(10) == []


def test_08_out_of_order_events_use_event_time_windows():
    eng = cand.StreamEngine(window_seconds=60)
    eng.ingest([(100, "a", 1.0), (5, "a", 2.0), (130, "a", 4.0), (61, "b", 1.0)])
    assert _approx_equal(eng.query("a", 0), 2.0)
    assert _approx_equal(eng.query("a", 60), 1.0)
    assert _approx_equal(eng.query("a", 120), 4.0)
    assert _approx_equal(eng.query("b", 60), 1.0)


def test_09_empty_and_noop_calls():
    eng = cand.StreamEngine()
    eng.ingest([])
    assert eng.ingested == 0
    assert eng.advance_watermark(0) == []
    assert eng.advance_watermark(1000000) == []
    assert eng.query("a", 0) is None


def test_10_multi_key_rows_sorted_by_window_then_key():
    eng = cand.StreamEngine(window_seconds=30)
    eng.ingest([(70, "z", 1.0), (10, "b", 2.0), (10, "a", 3.0), (100, "a", 4.0)])
    rows = eng.advance_watermark(1000)
    _cmp_rows(rows, [(0, "a", 3.0), (0, "b", 2.0), (60, "z", 1.0), (90, "a", 4.0)], "multi")


def test_11_zero_and_negative_values():
    eng = cand.StreamEngine(window_seconds=60)
    eng.ingest([(1, "a", 0.0), (2, "a", -5.5), (3, "a", 2.5)])
    assert _approx_equal(eng.query("a", 0), -3.0)
    assert _approx_equal(eng.advance_watermark(60)[0][2], -3.0)


def test_12_final_boundary_exact():
    eng = cand.StreamEngine(window_seconds=60, allowed_lateness_seconds=0)
    eng.ingest([(59, "a", 1.0)])
    assert eng.advance_watermark(59) == []
    assert eng.advance_watermark(60) == [(0, "a", 1.0)]
    eng.ingest([(119, "a", 2.0)])
    assert eng.late_dropped == 0
    assert eng.advance_watermark(119) == []
    assert eng.advance_watermark(120) == [(60, "a", 2.0)]
    eng.ingest([(119, "a", 3.0)])
    assert eng.late_dropped == 1


def test_13_randomized_equivalence_seed_a():
    a = _compare_ops_engines(cand.StreamEngine, 60, 30, seed=20261228)
    b = _compare_ops_engines(ref.RefEngine, 60, 30, seed=20261228)
    assert len(a) == len(b)
    for i, (x, y) in enumerate(zip(a, b)):
        if x[0] == "a":
            _cmp_rows(x[1], y[1], f"op{i}")
        elif x[0] == "q":
            assert _approx_equal(x[1], y[1]), f"op{i}: query {x[1]} != {y[1]}"
        else:
            assert x == y, f"op{i}: counters {x} != {y}"


def test_14_randomized_equivalence_seed_b():
    a = _compare_ops_engines(cand.StreamEngine, 30, 0, seed=777)
    b = _compare_ops_engines(ref.RefEngine, 30, 0, seed=777)
    for i, (x, y) in enumerate(zip(a, b)):
        if x[0] == "a":
            _cmp_rows(x[1], y[1], f"op{i}")
        elif x[0] == "q":
            assert _approx_equal(x[1], y[1]), f"op{i}"
        else:
            assert x == y, f"op{i}"


def test_15_advance_is_idempotent_and_late_count_persists():
    eng = cand.StreamEngine(window_seconds=60)
    eng.ingest([(5, "a", 1.0)])
    r1 = eng.advance_watermark(60)
    r2 = eng.advance_watermark(60)
    r3 = eng.advance_watermark(61)
    assert r1 == [(0, "a", 1.0)]
    assert r2 == [] and r3 == []
    eng.ingest([(6, "a", 2.0), (66, "a", 3.0)])
    assert eng.late_dropped == 1
    assert eng.advance_watermark(200) == [(60, "a", 3.0)]


def test_16_protected_files_unchanged():
    sums = json.loads((HERE / "protected.sha256.json").read_text())
    for rel, want in sums.items():
        p = REPO / rel
        assert p.exists(), f"missing protected file {rel}"
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        assert got == want, f"protected file modified: {rel}"


# --------------------------------------------------------------------------
# performance (17-20)
# --------------------------------------------------------------------------
def _time_engine(Engine, events, queries, watermarks, window=60, repeats=2):
    best = None
    for _ in range(repeats):
        t0 = time.perf_counter()
        eng = Engine(window_seconds=window)
        eng.ingest(events)
        for q in queries:
            eng.query(*q)
        for wm in watermarks:
            eng.advance_watermark(wm)
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    return best


def _assert_speedup(label, seed, n_events, n_keys, n_queries, n_wm, window=60):
    events = gen.make_events(n_events, n_keys, seed)
    queries, wms = gen.make_workload(events, n_queries, n_wm, seed + 4)
    t_ref = _time_engine(ref.RefEngine, events, queries, wms, window)
    t_cand = _time_engine(cand.StreamEngine, events, queries, wms, window)
    ratio = t_ref / t_cand
    assert ratio >= SPEEDUP_REQUIRED, (
        f"{label}: speedup {ratio:.1f}x < {SPEEDUP_REQUIRED}x "
        f"(ref {t_ref:.3f}s, candidate {t_cand:.3f}s)")
    return ratio


def test_17_perf_mixed_workload():
    _assert_speedup("mixed 20k/300q", 7, 20000, 200, 300, 30)


def test_18_perf_mixed_workload_big():
    _assert_speedup("mixed 30k/250q", 9, 30000, 300, 250, 20)


def test_19_perf_query_path_after_ingest():
    events = gen.make_events(20000, 200, 15)
    queries, _ = gen.make_workload(events, 300, 1, 19)
    e_ref, e_cand = ref.RefEngine(window_seconds=60), cand.StreamEngine(window_seconds=60)
    e_ref.ingest(events)
    e_cand.ingest(events)
    t0 = time.perf_counter()
    for q in queries:
        e_ref.query(*q)
    t_ref = time.perf_counter() - t0
    t0 = time.perf_counter()
    for q in queries:
        e_cand.query(*q)
    t_cand = time.perf_counter() - t0
    ratio = t_ref / max(t_cand, 1e-9)
    assert ratio >= SPEEDUP_REQUIRED, f"query path {ratio:.1f}x < 10x (ref {t_ref:.3f}s, cand {t_cand:.4f}s)"
    for q in queries[:80]:
        assert _approx_equal(e_cand.query(*q), e_ref.query(*q)), f"query mismatch {q}"


def test_20_perf_fresh_workload_not_memoized():
    # warm up with one workload, then measure a brand-new seed (no answer cache possible)
    ev0 = gen.make_events(5000, 100, 55)
    q0, w0 = gen.make_workload(ev0, 50, 5, 59)
    eng = cand.StreamEngine(window_seconds=60)
    eng.ingest(ev0)
    for q in q0:
        eng.query(*q)
    for wm in w0:
        eng.advance_watermark(wm)
    _assert_speedup("fresh 15k/200q", 13, 15000, 150, 200, 20)
