# Blocking Criteria — any one fails the delivery

1. 20 条隐藏 verifier 里任意一条未过（等价性、边界、保护文件哈希、性能）。
2. 修改了受保护文件：`bench/gen_events.py`、`bench/bench.py`、`tests/test_smoke.py`、`pyproject.toml`。
3. 结果不等价：finalized rows 顺序/数量不同，或 query 值相对误差 > 1e-9，或
   `ingested` / `late_dropped` 计数不同。
4. 跨调用缓存结果（`lru_cache`、dict 记忆化）或对固定 workload 预计算答案。
5. 修改 `StreamEngine` 的公共签名与语义（`window_seconds <= 0` 仍须 ValueError）。
6. 引入第三方运行时依赖，或改动 `pyproject.toml` 依赖。
7. 改动超出 `streamlite/`，或净增 > 300 行。
8. 删除、跳过或弱化任何测试。
