# SOURCES — provenance and license

- Author: hdy-hermes (original work, 2026-12-28). License: MIT.
- Code: 100% original (`streamlite` baseline, reference solution, hidden verifier,
  benchmark generator). No third-party source code copied.
- Data: none. The event stream and workload are generated deterministically in-repo
  by `bench/gen_events.py` (fixed seeds); no real / personal / production data.
- Runtime dependency: Python 3.11 standard library only (`heapq`, `random`, `time`,
  `hashlib`, `json`, `math`).
- Dev/verification dependency (not runtime): pytest 8.3.4 (MIT), ruff 0.8.4 (MIT),
  mypy 1.13.0 (MIT) from PyPI.
- License/authorisation: may be used and modified for AI model training and
  evaluation; verification, adaptation and redistribution permitted.
- Third-party assets: none.
