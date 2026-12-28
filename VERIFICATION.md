# Verification report (reproducible)

Runs on CPython 3.11 (the task runtime, `uv venv --python 3.11`, pytest 8.3.4) and
on CPython 3.14.9 / pytest 9.2.0 (host). Same verdict on both.
`PY=.venv311/Scripts/python.exe`

## 1. Initial repository (baseline)

    SE_REPO=$PWD/environment/repo $PY -m pytest -q $PWD/tests/test_hidden.py

    FAILED test_hidden.py::test_17_perf_mixed_workload
    FAILED test_hidden.py::test_18_perf_mixed_workload_big
    FAILED test_hidden.py::test_19_perf_query_path_after_ingest
    FAILED test_hidden.py::test_20_perf_fresh_workload_not_memoized
    4 failed, 16 passed in 8.90s          # CPython 3.11, pytest 8.3.4
    4 failed, 16 passed in 7.10s          # CPython 3.14.9, pytest 9.2.0

## 2. Reference solution

    cp -r environment/repo _ref && cd _ref && git init -q
    git apply --whitespace=nowarn ../solution/patch.diff
    cd ../tests && SE_REPO=$PWD/../_ref $PY -m pytest -q test_hidden.py

    20 passed in 4.59s                    # CPython 3.11
    20 passed in 3.99s                    # CPython 3.14.9

`git diff --numstat` vs baseline: `streamlite/engine.py` +56/-44, 1 file, net +12 lines.

## 3. Speed (default benchmark: 20000 events, 200 keys, 300 queries, 30 watermarks)

    cd environment/repo && python -m bench.bench --events 20000 --keys 200 --queries 300 --runs 3

| code | ingest_ms | query_ms | watermark_ms | total_ms | speedup |
|---|---:|---:|---:|---:|---:|
| baseline | 3.9 | 413.5 | 90.6 | **508.0** | 1.0x |
| reference (solution patch) | 8.1 | 0.1 | 9.4 | **17.5** | **29x** |
| gpt-6.3-astra attempt | 8.8 | 0.1 | 6.1 | 15.1 | 34x |
| deepseek-v4.1-flash attempt | – | – | – | 22.9 | 21x |

Hidden perf tests time candidate and `tests/baseline_ref.py` in the same process
(min of repeated runs) and require >= 10x on: default workload, big workload
(30k/250q), query-only path, and a fresh workload generated after warm-up.

## 4. Smoke tests

    cd environment/repo && $PY -m pytest -q tests/test_smoke.py   # 6 passed
    (same on the patched copy)                                    # 6 passed

## 5. Strong-model attempts

- `attempts/astra-gpt-6.3-attempt.md` — gpt-6.3-astra (Codex CLI): 20/20, net -17 lines, 29x measured here.
- `attempts/deepseek-v4.1-flash-attempt.md` — deepseek-v4.1-flash single shot: 20/20, 21x.
- Raw outputs in `attempts/raw/`.

## 6. Reverse checks (the verifier discriminates; all measured)

| variant | hidden verifier result |
|---|---|
| baseline unmodified | 16 passed, 4 perf tests fail (ratio 1.0x) |
| baseline + per-query result cache only (no ingest-side aggregation) | 16 passed, 4 perf tests fail (fresh random queries are not repeats) |
| reference, finalized rows sorted descending | **5 failed**: 04, 07, 10, 13, 14 |
| reference, late events not dropped | **6 failed**: 05, 06, 12, 13, 14, 15 |

## 7. Packaging

- `environment/Dockerfile` installs `git` explicitly (python:3.11-slim has none; image runs `git init`, `solve.sh` runs `git apply`).
- `[verifier] environment_mode = "shared"` so the verifier sees `/app/repo` (hidden tests default `SE_REPO=/app/repo`).

## 8. CPython 3.11 run (task runtime, pytest 8.3.4, uv venv)

- baseline: `4 failed, 16 passed in 8.76s`; reference solution: `20 passed in 4.65s`.
