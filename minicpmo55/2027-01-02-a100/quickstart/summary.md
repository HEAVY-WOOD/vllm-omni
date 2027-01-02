# NO_HIT

Omni · `unknown` · Thinker TP1 · smoke · 1 rounds

Fresh sessions. Prefill uses scheduler wall time. Click time starts at the planned recording end.
P95 requires 20 samples. Missing click times are excluded from latency statistics.

## Matched first actions

OFF uses the second uncached session. Cold follows a reset. Warm repeats the input, including misses.

| Seed | Cache | First tool and arguments | Reused tokens | Prefill ms | First correct action ms |
|---|---|---|---|---|---|
| 13173 | off | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 140.661 | 4770.981 |
| 13173 | cold | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 139.452 | 4709.37 |
| 13173 | warm | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 132.608 | 4697.43 |

## All cases

| Case | APC | Hits / N | Mean reused tokens | Prefill p50 ms | Correct click p50 ms | Timeouts |
|---|---|---|---|---|---|---|
| cold | off | 0/1 | 0.0 | 144.709 | 4759.118 | 0 |
| cold | on | 0/1 | 0.0 | 139.452 | 4709.37 | 0 |
| repeat | off | 0/1 | 0.0 | 140.661 | 4770.981 | 0 |
| repeat | on | 0/1 | 0.0 | 132.608 | 4697.43 | 0 |

## Peak device memory

Whole-device MiB sampled every 500 ms, including startup. Peaks may occur at different times.

| Local rank | Cache OFF | Cache ON |
|---|---|---|
| 0 | 74645 | 74645 |

## Paired OFF minus ON in ms

Positive values mean less time with caching. Only interpret timing after checking verdict and hit counts.

| Case | Prefill p50 | Correct click p50 | Paired clicks | Identical first calls |
|---|---|---|---|---|
| cold | 5.258 | 49.748 | 1 | 1/1 |
| repeat | 8.053 | 73.551 | 1 | 1/1 |
