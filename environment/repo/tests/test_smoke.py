"""Public smoke tests (6). The hidden verifier is stricter."""

import pytest

from streamlite import StreamEngine


def test_basic_tumbling_sum_and_boundaries():
    eng = StreamEngine(window_seconds=60)
    eng.ingest([(0, "a", 1.0), (59, "a", 2.0), (60, "a", 4.0)])
    assert eng.query("a", 0) == 3.0
    assert eng.query("a", 60) == 4.0
    assert eng.query("a", 120) is None


def test_query_unknown_key_returns_none():
    eng = StreamEngine()
    eng.ingest([(10, "a", 1.0)])
    assert eng.query("b", 0) is None
    assert eng.query("a", 60) is None


def test_watermark_finalizes_sorted_rows():
    eng = StreamEngine(window_seconds=60)
    eng.ingest([(10, "b", 1.0), (10, "a", 2.0), (70, "a", 5.0)])
    rows = eng.advance_watermark(60)
    assert rows == [(0, "a", 2.0), (0, "b", 1.0)]
    assert eng.query("a", 0) == 2.0
    assert eng.query("a", 60) == 5.0


def test_late_events_after_finalization_are_dropped():
    eng = StreamEngine(window_seconds=60)
    eng.ingest([(10, "a", 1.0)])
    eng.advance_watermark(60)
    assert eng.late_dropped == 0
    eng.ingest([(20, "a", 100.0)])
    assert eng.late_dropped == 1
    assert eng.query("a", 0) == 1.0


def test_allowed_lateness_delays_finalization():
    eng = StreamEngine(window_seconds=60, allowed_lateness_seconds=30)
    eng.ingest([(10, "a", 1.0), (40, "a", 2.0)])
    assert eng.advance_watermark(60) == []
    assert eng.advance_watermark(90) == [(0, "a", 3.0)]


def test_out_of_order_events_land_in_event_time_window():
    eng = StreamEngine(window_seconds=60)
    eng.ingest([(100, "a", 1.0), (5, "a", 2.0), (130, "a", 4.0)])
    assert eng.query("a", 0) == 2.0
    assert eng.query("a", 60) == 1.0
    assert eng.query("a", 120) == 4.0
