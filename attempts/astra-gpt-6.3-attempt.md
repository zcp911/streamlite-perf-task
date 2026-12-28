# Strong-model attempt #1 — gpt-6.3-astra (Pirten channel, Codex CLI)

Date: 2026-12-28. Task #22978 (streamlite). Protocol: only `instruction.md` + repo
files, no hidden tests, no reference solution; work copy `_astra/repo`.

## Setup

- gpt-6.3-astra via Codex CLI (`CODEX_HOME=E:/pirten-work/codex-home`, model
  `gpt-6.3-astra`, reasoning effort high), one round, sandbox danger-full-access.
- Prompt (verbatim):

     你在 E:/pirten-work 工作区。这是一个性能优化任务：读 agent-market/deliverables/22978/instruction.md（完整题面），
     读 agent-market/deliverables/22978/environment/repo 下的基线代码。请把 agent-market/deliverables/22978/_astra/repo 当作工作副本：
     只修改其中 streamlite/engine.py（可在 streamlite/ 下新增模块），让 StreamEngine 在基准工作负载上比基线快至少 10 倍、
     结果与基线一致（finalized rows 同序、query 值相对误差 <=1e-9、ingested/late_dropped 计数相同）。约束：只用标准库；
     不改 bench/、tests/、pyproject.toml；净增 <=300 行；不得跨调用缓存结果。改完用
     python -m bench.bench --events 20000 --keys 200 --queries 300 --runs 3 自测速度，
     python -m pytest -q tests/test_smoke.py 确认 smoke 通过，然后汇报改了什么、加速比多少。

- Usage: 108,209 tokens. Raw report: `raw/gpt-6.3-astra.round1.txt`.

## Independent verification (hidden verifier unchanged)

| Check | Result |
|---|---|
| `SE_REPO=_astra/repo pytest -q tests/test_hidden.py` | **20 / 20 passed** (4.0 s) |
| diff | `streamlite/engine.py` +27/-44 → 1 file, net **-17** lines |
| default workload 20k/300q/30w | total 0.0166 s vs baseline 0.486 s → **29x** |
| big workload 30k/250q/20w | 0.0248 s vs 0.614 s → 25x |
| fresh workload 15k/200q/20w | 0.0118 s vs 0.247 s → 21x |
| model's own claim | 34.09x on its own timing (514.7 ms → 15.1 ms) |
