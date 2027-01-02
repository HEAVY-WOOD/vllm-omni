# PASS

Omni · `unknown` · Thinker TP1 · smoke · 1 rounds

Fresh sessions. Prefill uses scheduler wall time. Click time starts at the planned recording end.
P95 requires 20 samples. Missing click times are excluded from latency statistics.

## Matched first actions

OFF uses the second uncached session. Cold follows a reset. Warm repeats the input, including misses.

| Seed | Cache | First tool and arguments | Reused tokens | Prefill ms | First correct action ms |
|---|---|---|---|---|---|
| 13173 | off | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 136.799 | 4665.914 |
| 13173 | cold | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 147.030 | 4598.593 |
| 13173 | warm | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 1088 | 137.960 | 4596.235 |

## All cases

| Case | APC | Hits / N | Mean reused tokens | Prefill p50 ms | Correct click p50 ms | Timeouts |
|---|---|---|---|---|---|---|
| cold | off | 0/1 | 0.0 | 144.047 | 4590.362 | 0 |
| cold | on | 0/1 | 0.0 | 147.03 | 4598.593 | 0 |
| repeat | off | 0/1 | 0.0 | 136.799 | 4665.914 | 0 |
| repeat | on | 1/1 | 1088.0 | 137.96 | 4596.235 | 0 |

## Peak device memory

Whole-device MiB sampled every 500 ms, including startup. Peaks may occur at different times.

| Local rank | Cache OFF | Cache ON |
|---|---|---|
| 0 | 74673 | 74673 |

## Paired OFF minus ON in ms

Positive values mean less time with caching. Only interpret timing after checking verdict and hit counts.

| Case | Prefill p50 | Correct click p50 | Paired clicks | Identical first calls |
|---|---|---|---|---|
| cold | -2.982 | -8.231 | 1 | 1/1 |
| repeat | -1.162 | 69.679 | 1 | 1/1 |
