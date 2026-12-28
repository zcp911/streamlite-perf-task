# Strong-model attempt #2 — deepseek-v4.1-flash (opencode-go API)

Date: 2026-12-28. Same protocol: instruction + repo files only, single shot, no tools.
Output contract: one fenced block `FILE: streamlite/engine.py` with the complete file.

- Model `deepseek-v4.1-flash` (opencode-go endpoint), temperature 0, max_tokens 32768,
  "think briefly" instruction (otherwise the reasoning mode consumes the whole budget).
- Usage: prompt 3,841 tok, completion 4,416 tok (reasoning 3,453), 27 s.
- Raw answer: `raw/deepseek-v4.1-flash.output.txt` (4,206 chars).

## Independent verification

| Check | Result |
|---|---|
| hidden verifier | **20 / 20 passed** (4.1 s) |
| diff | `streamlite/engine.py` +65/-39 → 1 file |
| default workload 20k/300q/30w | total 0.0229 s vs baseline 0.486 s → **21x** |
| big workload 30k/250q/20w | 0.0364 s vs 0.614 s → 17x |
| fresh workload 15k/200q/20w | 0.0176 s vs 0.247 s → 14x |
