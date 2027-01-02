# MiniCPM-o 5.5 duplex replay on one A100

January 2, 2027 · A100 80 GB PCIe · Thinker only · BF16 · TP1 · one session at a time

[Offline reproduction](METHODS.md) · [Run metadata](provenance.json) · [Verification results](verification.json) · [Checksums](SHA256SUMS)

**All 280 first clicks hit the target.** With default numerics, six of 70 cache-on/off pairs returned different coordinates. Enabling `VLLM_BATCH_INVARIANT=1` brought all 70 pairs into agreement in the second run.

**All 15 report files were reproducible offline.** The reporter from [#13608 at `b0984118`](https://github.com/vllm-project/vllm-omni/pull/13608/commits/b0984118769e085bdf6b2df954e535d804b7ea08) regenerated the JSON, CSV and Markdown outputs for five runs byte for byte. [Redaction and verification](METHODS.md#redaction-and-verification) covers the original and public comparisons.

The standalone client and offline reporter used #13608 alone. The five traced runs also used the [Stage 0 prefix policy from #13173](https://github.com/vllm-project/vllm-omni/pull/13173) and a local follow-up runner. The client acknowledged tool calls against a synthetic screen. It never clicked a real desktop.

## Full runs

Each run scored 10 layout seeds × 7 input conditions × 2 cache settings. Two warm-ups per run are excluded. A pair matches only when the first tool name and all its arguments match exactly.

| Run | First click on target | Identical pairs | Identical pairs with reuse | Identical pairs without reuse | Verdict |
|---|---:|---:|---:|---:|---|
| [Default](default/summary.md) | 140/140 | 64/70 | 14/20 | 50/50 | FAIL |
| [Batch invariant](invariant/summary.md) | 140/140 | 70/70 | 20/20 | 50/50 | PASS |

All 280 sessions produced one call each, with no early calls or timeouts. **FAIL** records the six coordinate differences. Four occurred on unchanged repeats and two after changing the tool schema. Both clicks landed inside the red square in every pair.

| Seed 13174, repeat | Cache off | Cache on |
|---|---|---|
| Default | [click(200, 175)](default/raw.jsonl#L81) | [click(188, 175)](default/raw.jsonl#L10) |
| Batch invariant | [click(188, 175)](invariant/raw.jsonl#L81) | [click(188, 175)](invariant/raw.jsonl#L10) |

[Six coordinate differences](comparisons/coordinate-differences.csv) · [All 140 pairs](comparisons/matched-pairs.csv) · [20 off/cold/warm comparisons](comparisons/off-cold-warm.csv)

## Prefix reuse and timing

In both runs, all ten unchanged warm repeats reused **1,088 of 1,353 tokens (80.4%)** and computed the remaining 265. The scheduler recorded the same token count in its admission proof. Each row below describes the cache-enabled arm in each full run.

| Input condition | Shared static tokens | Reused tokens | Hits per run |
|---|---:|---:|---:|
| Cold after reset | 0 | 0 | 0/10 |
| Same input in a new session | 1,271 | 1,088 | 10/10 |
| Different reference audio of equal length | 4 | 0 | 0/10 |
| Changed tool schema | 1,121 | 1,088 | 10/10 |
| Changed instructions | 1,041 | 0 | 0/10 |
| Changed cache salt | 0 | 0 | 0/10 |
| Second reset | 0 | 0 | 0/10 |

The following medians are in milliseconds over ten seeds. Off is the second uncached session. Cold and warm are consecutive fresh sessions on the cache-enabled server. The last column takes the median after subtracting each seed's warm time from its cold time.

| Mode | Metric | Off | Cold | Warm | Paired cold − warm |
|---|---|---:|---:|---:|---:|
| Default | Prefill | 144.37 | 142.08 | 140.50 | +1.36 |
| Default | First correct click | 4,833.76 | 4,675.59 | 4,673.71 | +6.37 |
| Batch invariant | Prefill | 177.09 | 184.45 | 178.98 | +5.24 |
| Batch invariant | First correct click | 5,547.39 | 5,679.35 | 5,738.51 | +25.86 |

**No clear first-click speedup emerged.** The full runs always started the cache-enabled server first. In the default run the median off-minus-on difference was 155.06 ms for the 20 hits and 153.34 ms for the 50 misses. That similar offset on misses makes the between-server difference a poor estimate of the cache benefit.

Across 140 matched sessions, the batch-invariant run took a median **35.97 ms longer for prefill** and **874.0 ms longer to first correct click**. The two modes ran sequentially on the same card. These observations include possible host-load and run-order effects. Exact agreement within a mode does not imply agreement across modes. The first call differed between modes for 39 of the 140 sessions.

## Other checks

The [standalone client](standalone/README.md) hit the target on all four layouts using the ordinary Thinker server. Those four sessions have no scheduler traces and are separate from the paired runs.

The three smoke checks scored four sessions each. All first clicks hit the target. In the two 8,192-token configurations only the [extra instructions](inputs/screen-guide.txt) changed the workload. The short prompt shared 431 tokens, below the enabled block size of 1,088. The longer prompt shared 1,271, enough for one block.

| Smoke check | Shared tokens on repeat | Reused / prompt | Verdict |
|---|---:|---:|---|
| [Short prompt, 8,192 context](quickstart/summary.md) | 431 | 0 / 513 | NO_HIT |
| [Long prompt, 8,192 context](quicklong/summary.md) | 1,271 | 1,088 / 1,353 | PASS |
| [Long prompt, 4,096 context](smoke/summary.md) | 1,271 | 1,088 / 1,353 | PASS |

## Browse the records

Each JSONL line contains the first tool call, timing, token counts and the first-prefill scheduler trace. The five files contain 292 scored sessions and ten warm-ups. The four standalone records are separate.

| Run | Report | Trials | Summary | Session records | Settings |
|---|---|---|---|---|---|
| Default | [Markdown](default/summary.md) | [CSV](default/trials.csv) | [JSON](default/summary.json) | [142 rows](default/raw.jsonl) | [Manifest](default/manifest.json) |
| Batch invariant | [Markdown](invariant/summary.md) | [CSV](invariant/trials.csv) | [JSON](invariant/summary.json) | [142 rows](invariant/raw.jsonl) | [Manifest](invariant/manifest.json) |
| Short prompt | [Markdown](quickstart/summary.md) | [CSV](quickstart/trials.csv) | [JSON](quickstart/summary.json) | [6 rows](quickstart/raw.jsonl) | [Manifest](quickstart/manifest.json) |
| Long prompt | [Markdown](quicklong/summary.md) | [CSV](quicklong/trials.csv) | [JSON](quicklong/summary.json) | [6 rows](quicklong/raw.jsonl) | [Manifest](quicklong/manifest.json) |
| 4,096 smoke | [Markdown](smoke/summary.md) | [CSV](smoke/trials.csv) | [JSON](smoke/summary.json) | [6 rows](smoke/raw.jsonl) | [Manifest](smoke/manifest.json) |
