# PASS

Omni · `unknown` · Thinker TP1 · full · 10 rounds

Fresh sessions. Prefill uses scheduler wall time. Click time starts at the planned recording end.
P95 requires 20 samples. Missing click times are excluded from latency statistics.

## Matched first actions

OFF uses the second uncached session. Cold follows a reset. Warm repeats the input, including misses.

| Seed | Cache | First tool and arguments | Reused tokens | Prefill ms | First correct action ms |
|---|---|---|---|---|---|
| 13173 | off | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 176.676 | 5514.52 |
| 13173 | cold | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 186.340 | 5802.133 |
| 13173 | warm | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 1088 | 179.819 | 5742.261 |
| 13174 | off | `{"arguments": {"x": 188, "y": 175}, "name": "click"}` | 0 | 176.729 | 5539.415 |
| 13174 | cold | `{"arguments": {"x": 188, "y": 175}, "name": "click"}` | 0 | 180.961 | 5811.547 |
| 13174 | warm | `{"arguments": {"x": 188, "y": 175}, "name": "click"}` | 1088 | 180.817 | 5745.25 |
| 13175 | off | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 176.308 | 5721.193 |
| 13175 | cold | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 213.886 | 5750.901 |
| 13175 | warm | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 1088 | 182.464 | 5750.894 |
| 13176 | off | `{"arguments": {"x": 750, "y": 167}, "name": "click"}` | 0 | 178.302 | 5523.878 |
| 13176 | cold | `{"arguments": {"x": 750, "y": 167}, "name": "click"}` | 0 | 182.669 | 5712.741 |
| 13176 | warm | `{"arguments": {"x": 750, "y": 167}, "name": "click"}` | 1088 | 178.051 | 5792.625 |
| 13177 | off | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 180.042 | 5582.639 |
| 13177 | cold | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 183.228 | 5672.326 |
| 13177 | warm | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 1088 | 178.988 | 5858.229 |
| 13178 | off | `{"arguments": {"x": 175, "y": 175}, "name": "click"}` | 0 | 177.450 | 5555.356 |
| 13178 | cold | `{"arguments": {"x": 175, "y": 175}, "name": "click"}` | 0 | 178.792 | 5684.961 |
| 13178 | warm | `{"arguments": {"x": 175, "y": 175}, "name": "click"}` | 1088 | 177.827 | 5734.768 |
| 13179 | off | `{"arguments": {"x": 200, "y": 156}, "name": "click"}` | 0 | 178.659 | 5635.791 |
| 13179 | cold | `{"arguments": {"x": 200, "y": 156}, "name": "click"}` | 0 | 200.010 | 5573.518 |
| 13179 | warm | `{"arguments": {"x": 200, "y": 156}, "name": "click"}` | 1088 | 174.326 | 5551.598 |
| 13180 | off | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 174.620 | 5520.982 |
| 13180 | cold | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 0 | 226.035 | 5604.381 |
| 13180 | warm | `{"arguments": {"x": 750, "y": 750}, "name": "click"}` | 1088 | 178.976 | 5574.584 |
| 13181 | off | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 182.105 | 5564.71 |
| 13181 | cold | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 185.665 | 5673.747 |
| 13181 | warm | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 1088 | 179.807 | 5584.509 |
| 13182 | off | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 175.484 | 5522.71 |
| 13182 | cold | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 0 | 178.688 | 5620.936 |
| 13182 | warm | `{"arguments": {"x": 250, "y": 750}, "name": "click"}` | 1088 | 178.868 | 5581.14 |

## All cases

| Case | APC | Hits / N | Mean reused tokens | Prefill p50 ms | Correct click p50 ms | Timeouts |
|---|---|---|---|---|---|---|
| cold | off | 0/10 | 0.0 | 177.057 | 5535.271 | 0 |
| cold | on | 0/10 | 0.0 | 184.447 | 5679.354 | 0 |
| repeat | off | 0/10 | 0.0 | 177.09 | 5547.385 | 0 |
| repeat | on | 10/10 | 1088.0 | 178.982 | 5738.515 | 0 |
| reference | off | 0/10 | 0.0 | 176.806 | 5569.744 | 0 |
| reference | on | 0/10 | 0.0 | 181.408 | 5694.923 | 0 |
| schema | off | 0/10 | 0.0 | 175.845 | 5564.273 | 0 |
| schema | on | 10/10 | 1088.0 | 179.289 | 5658.108 | 0 |
| instructions | off | 0/10 | 0.0 | 175.635 | 5530.54 | 0 |
| instructions | on | 0/10 | 0.0 | 180.791 | 5708.331 | 0 |
| salt | off | 0/10 | 0.0 | 176.28 | 5556.557 | 0 |
| salt | on | 0/10 | 0.0 | 180.348 | 5687.103 | 0 |
| reset | off | 0/10 | 0.0 | 178.374 | 5548.773 | 0 |
| reset | on | 0/10 | 0.0 | 180.256 | 5681.735 | 0 |

## Peak device memory

Whole-device MiB sampled every 500 ms, including startup. Peaks may occur at different times.

| Local rank | Cache OFF | Cache ON |
|---|---|---|
| 0 | 75639 | 75639 |

## Paired OFF minus ON in ms

Positive values mean less time with caching. Only interpret timing after checking verdict and hit counts.

| Case | Prefill p50 | Correct click p50 | Paired clicks | Identical first calls |
|---|---|---|---|---|
| cold | -6.113 | -156.05 | 10 | 10/10 |
| repeat | -1.76 | -118.921 | 10 | 10/10 |
| reference | -5.366 | -85.065 | 10 | 10/10 |
| schema | -2.836 | -74.981 | 10 | 10/10 |
| instructions | -6.454 | -153.799 | 10 | 10/10 |
| salt | -3.073 | -118.988 | 10 | 10/10 |
| reset | -2.574 | -119.514 | 10 | 10/10 |
