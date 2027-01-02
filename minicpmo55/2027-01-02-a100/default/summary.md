# FAIL

Omni · `unknown` · Thinker TP1 · full · 10 rounds

Fresh sessions. Prefill uses scheduler wall time. Click time starts at the planned recording end.
P95 requires 20 samples. Missing click times are excluded from latency statistics.

## Matched first actions

OFF uses the second uncached session. Cold follows a reset. Warm repeats the input, including misses.

| Seed | Cache | First tool and arguments | Reused tokens | Prefill ms | First correct action ms |
|---|---|---|---|---|---|
| 13173 | off | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 140.951 | 4893.557 |
| 13173 | cold | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 147.324 | 4632.382 |
| 13173 | warm | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 1088 | 140.646 | 4740.658 |
| 13174 | off | `{"arguments": {"x": 200, "y": 175}, "name": "click"}` | 0 | 144.406 | 4788.071 |
| 13174 | cold | `{"arguments": {"x": 200, "y": 175}, "name": "click"}` | 0 | 141.772 | 4660.85 |
| 13174 | warm | `{"arguments": {"x": 188, "y": 175}, "name": "click"}` | 1088 | 142.367 | 4639.768 |
| 13175 | off | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 148.372 | 4806.48 |
| 13175 | cold | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 142.510 | 4717.593 |
| 13175 | warm | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 1088 | 140.277 | 4676.918 |
| 13176 | off | `{"arguments": {"x": 750, "y": 150}, "name": "click"}` | 0 | 144.722 | 4861.049 |
| 13176 | cold | `{"arguments": {"x": 750, "y": 150}, "name": "click"}` | 0 | 144.982 | 4734.979 |
| 13176 | warm | `{"arguments": {"x": 750, "y": 167}, "name": "click"}` | 1088 | 139.982 | 4703.833 |
| 13177 | off | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 143.998 | 4793.816 |
| 13177 | cold | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 141.470 | 4671.745 |
| 13177 | warm | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 1088 | 142.129 | 4670.507 |
| 13178 | off | `{"arguments": {"x": 200, "y": 175}, "name": "click"}` | 0 | 141.571 | 4796.811 |
| 13178 | cold | `{"arguments": {"x": 200, "y": 175}, "name": "click"}` | 0 | 140.837 | 4636.134 |
| 13178 | warm | `{"arguments": {"x": 175, "y": 175}, "name": "click"}` | 1088 | 140.358 | 4636.531 |
| 13179 | off | `{"arguments": {"x": 200, "y": 156}, "name": "click"}` | 0 | 144.337 | 4794.88 |
| 13179 | cold | `{"arguments": {"x": 200, "y": 156}, "name": "click"}` | 0 | 141.645 | 4679.426 |
| 13179 | warm | `{"arguments": {"x": 188, "y": 175}, "name": "click"}` | 1088 | 141.358 | 4667.918 |
| 13180 | off | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 154.108 | 5023.008 |
| 13180 | cold | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 146.711 | 4696.709 |
| 13180 | warm | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 1088 | 139.188 | 4722.391 |
| 13181 | off | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 142.425 | 4934.94 |
| 13181 | cold | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 142.361 | 4652.717 |
| 13181 | warm | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 1088 | 138.744 | 4859.952 |
| 13182 | off | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 146.771 | 4927.895 |
| 13182 | cold | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 141.797 | 4691.705 |
| 13182 | warm | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 1088 | 142.401 | 4645.544 |

## All cases

| Case | APC | Hits / N | Mean reused tokens | Prefill p50 ms | Correct click p50 ms | Timeouts |
|---|---|---|---|---|---|---|
| cold | off | 0/10 | 0.0 | 143.87 | 4809.987 | 0 |
| cold | on | 0/10 | 0.0 | 142.079 | 4675.585 | 0 |
| repeat | off | 0/10 | 0.0 | 144.372 | 4833.764 | 0 |
| repeat | on | 10/10 | 1088.0 | 140.502 | 4673.713 | 0 |
| reference | off | 0/10 | 0.0 | 144.105 | 4802.824 | 0 |
| reference | on | 0/10 | 0.0 | 142.495 | 4667.222 | 0 |
| schema | off | 0/10 | 0.0 | 144.172 | 4836.792 | 0 |
| schema | on | 10/10 | 1088.0 | 139.786 | 4664.113 | 0 |
| instructions | off | 0/10 | 0.0 | 144.101 | 4813.668 | 0 |
| instructions | on | 0/10 | 0.0 | 143.247 | 4667.033 | 0 |
| salt | off | 0/10 | 0.0 | 143.842 | 4806.804 | 0 |
| salt | on | 0/10 | 0.0 | 142.272 | 4670.629 | 0 |
| reset | off | 0/10 | 0.0 | 144.772 | 4894.885 | 0 |
| reset | on | 0/10 | 0.0 | 142.2 | 4658.128 | 0 |

## Peak device memory

Whole-device MiB sampled every 500 ms, including startup. Peaks may occur at different times.

| Local rank | Cache OFF | Cache ON |
|---|---|---|
| 0 | 75903 | 75903 |

## Paired OFF minus ON in ms

Positive values mean less time with caching. Only interpret timing after checking verdict and hit counts.

| Case | Prefill p50 | Correct click p50 | Paired clicks | Identical first calls |
|---|---|---|---|---|
| cold | 0.77 | 132.525 | 10 | 10/10 |
| repeat | 3.33 | 150.6 | 10 | 6/10 |
| reference | 1.76 | 137.098 | 10 | 10/10 |
| schema | 5.06 | 166.064 | 10 | 8/10 |
| instructions | 1.421 | 154.167 | 10 | 10/10 |
| salt | 1.561 | 150.616 | 10 | 10/10 |
| reset | 2.296 | 214.599 | 10 | 10/10 |

## Findings

- 1 OFF/cold/warm first calls differ
- 1/repeat tool mismatch
- 3 OFF/cold/warm first calls differ
- 3/repeat tool mismatch
- 3/schema tool mismatch
- 5 OFF/cold/warm first calls differ
- 5/repeat tool mismatch
- 5/schema tool mismatch
- 6 OFF/cold/warm first calls differ
- 6/repeat tool mismatch
