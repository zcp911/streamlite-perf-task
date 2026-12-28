# B6 Performance Optimization · 流处理引擎 — Harbor task package

Harbor-format task: `streamlite` event-time streaming aggregation engine — make
query / watermark at least 10x faster with identical results.

```
task.toml            Harbor metadata
instruction.md       task statement shown to the solver
environment/         Dockerfile + initial repo (slow but correct baseline)
solution/            solve.sh + patch.diff (reference solution)
tests/               hidden verifier: test.sh, test_hidden.py, baseline_ref.py,
                     gen_ref.py, protected.sha256.json, reward.toml
rubric.md            13 graded items with commands
blocking_criteria.md hard-fail rules
attempts/            strong-model attempts (prompt, raw output, per-test score)
SOURCES.md           provenance and license
VERIFICATION.md      reproducible run logs
verify_local.py      optional local runner (no docker required)
```

Local check without Docker:

    SE_REPO=environment/repo python -m pytest -q tests/test_hidden.py   # 16 passed, 4 perf failed
    # apply solution/patch.diff to a git copy of environment/repo: 20 passed
