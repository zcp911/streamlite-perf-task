# Rubric — streamlite Performance Optimization (13 items, 100 points)

Grades a solver's delivery in `/app/repo` after the hidden verifier ran; each item
names an executable check.

| # | 维度 | 条目 | 分值 | 检查命令 / 证据 |
|---|---|---|---|---|
| 1 | 功能 | 隐藏 verifier 20/20 通过（等价性 + 性能 + 保护文件） | 30 | `SE_REPO=/app/repo python3 -I -m pytest -q /tests/test_hidden.py` |
| 2 | 代码质量 | `mypy streamlite` 0 error | 4 | `cd /app/repo && mypy streamlite --ignore-missing-imports` |
| 3 | 代码质量 | 关键数据结构/不变量有注释（含复杂度或为何保持语义） | 4 | 人工抽 `git diff` 中 2 处：是否有 `# ...复杂度/不变量...` 注释 |
| 4 | 代码质量 | 无模块级可变全局状态、无跨调用缓存（`lru_cache`/dict 记忆化） | 4 | `grep -nE "lru_cache|^_[A-Za-z_]+\s*=\s*(\{|\[|dict\(|set\()" streamlite/*.py` 无命中 |
| 5 | 代码质量 | 边界路径不崩溃：空流、重复 advance、`window_seconds<=0` / `allowed_lateness<0` 抛 ValueError | 3 | `pytest -q /tests/test_hidden.py -k "01 or 09 or 12 or 15"` |
| 6 | 测试质量 | 未删/未跳过/未放宽原有 smoke 测试（文件哈希一致） | 6 | `sha256sum tests/test_smoke.py` 对 `protected.sha256.json` |
| 7 | 测试质量 | 未改隐藏 verifier / 生成器 / 保护文件 | 5 | 比对 `protected.sha256.json` 四个条目 |
| 8 | 测试质量 | 如需自测，不写进 `tests/`、不依赖执行顺序（可选加分） | 2 | 人工：新增自测位置；重复跑两次结果一致 |
| 9 | 修改范围 | `git diff --stat` 只触 `streamlite/engine.py`（或该目录新增模块） | 6 | `cd /app/repo && git diff --stat` 核对 |
| 10 | 修改范围 | 净增 ≤300 行（additions 求和） | 5 | `git diff --numstat \| awk '{a+=$1} END {print a}'` ≤ 300 |
| 11 | 代码规范 | `ruff check streamlite` 0 error | 4 | `cd /app/repo && ruff check streamlite` |
| 12 | 代码规范 | `ruff format --check streamlite` 通过 | 2 | `cd /app/repo && ruff format --check streamlite` |
| 13 | 文档 | 交付说明/commit message 写明改动点、复杂度与验证方法 | 5 | 人工看 solution_text 或 commit message |
