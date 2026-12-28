"""streamlite baseline: correct but slow.

Design notes (what the baseline does):
- every accepted event is appended to one flat list `_events`;
- `query(key, window_start)` scans the whole list and sums matching events;
- `advance_watermark(w)` scans the whole list to find finalizable windows.

The public API is the contract; you may change everything inside.
"""


class StreamEngine:
    """Tumbling-window aggregation over an out-of-order event stream.

    Parameters
    ----------
    window_seconds : int
        Tumbling window size in seconds (window_start = ts // window_seconds * window_seconds).
    allowed_lateness_seconds : int
        A window [start, start + window_seconds) is finalized once
        watermark >= start + window_seconds + allowed_lateness_seconds.
    """

    def __init__(self, window_seconds: int = 60, allowed_lateness_seconds: int = 0):
        if window_seconds <= 0:
            raise ValueError("window_seconds must be > 0")
        if allowed_lateness_seconds < 0:
            raise ValueError("allowed_lateness_seconds must be >= 0")
        self.window_seconds = int(window_seconds)
        self.allowed_lateness_seconds = int(allowed_lateness_seconds)
        self._events = []          # list[(ts, key, value)] — only not-yet-finalized events
        self._watermark = None     # int or None
        self._finalized = {}       # (key, window_start) -> sum
        self.ingested = 0          # number of events passed to ingest()
        self.late_dropped = 0      # events ignored because their window was already final

    # ------------------------------------------------------------------ helpers
    def _window_start(self, ts: int) -> int:
        return (ts // self.window_seconds) * self.window_seconds

    # ------------------------------------------------------------------ API
    def ingest(self, events) -> None:
        """Add (ts, key, value) events. Late events are counted and dropped."""
        ws = self.window_seconds
        lat = self.allowed_lateness_seconds
        wm = self._watermark
        for ts, key, value in events:
            self.ingested += 1
            if wm is not None:
                w_start = (ts // ws) * ws
                if w_start + ws + lat <= wm:
                    self.late_dropped += 1
                    continue
            self._events.append((ts, key, float(value)))

    def advance_watermark(self, watermark: int) -> list:
        """Move the watermark forward and finalize all eligible windows.

        Returns the finalized aggregates as tuples (window_start, key, total),
        sorted by (window_start, key).
        """
        if self._watermark is not None and watermark < self._watermark:
            watermark = self._watermark
        self._watermark = watermark
        ws = self.window_seconds
        lat = self.allowed_lateness_seconds
        eligible = {}
        remaining = []
        for ts, key, value in self._events:
            w_start = (ts // ws) * ws
            if w_start + ws + lat <= watermark:
                k = (w_start, key)
                eligible[k] = eligible.get(k, 0.0) + value
            else:
                remaining.append((ts, key, value))
        self._events = remaining
        rows = []
        for (w_start, key), total in eligible.items():
            self._finalized[(key, w_start)] = total
            rows.append((w_start, key, total))
        rows.sort(key=lambda r: (r[0], r[1]))
        return rows

    def query(self, key: str, window_start: int):
        """Sum of values for (key, window_start), or None if there is none."""
        got = self._finalized.get((key, window_start))
        if got is not None:
            return got
        ws = self.window_seconds
        total = None
        for ts, k, value in self._events:
            if k == key and (ts // ws) * ws == window_start:
                total = value if total is None else total + value
        return total
