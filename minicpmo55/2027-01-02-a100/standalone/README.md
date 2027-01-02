# Standalone first-click replay

[Back to the A100 report](../README.md) · [Thinker configuration](thinker-tp1.yaml)

The client and server both used [#13608 at `b0984118`](https://github.com/vllm-project/vllm-omni/pull/13608/commits/b0984118769e085bdf6b2df954e535d804b7ea08) with the standard `minicpmo_5_5_thinker_only` pipeline and prefix caching disabled. Each command opened a fresh session. These checks exercised the client without the follow-up scheduler or the prefix policy from #13173.

| Seed and record | Target center | First click | First click after planned end of speech (ms) |
|---|---|---|---:|
| [13173](13173.json) | (750, 750) | (750, 750) | 4,754.45 |
| [13174](13174.json) | (250, 250) | (175, 175) | 4,743.23 |
| [13175](13175.json) | (750, 750) | (750, 750) | 4,786.46 |
| [13176](13176.json) | (750, 250) | (750, 150) | 4,771.47 |

Each first click hit the target. All four commands exited 0, with one call per session and no early calls or timeouts. The client alone cannot verify a cache hit. See [traced runs](../README.md#browse-the-records) for scheduler measurements.

Run against a compatible server with the two local mono PCM16 WAVs. The question asks the model to click the red square.

```bash
for seed in 13173 13174 13175 13176
do
  python -m benchmarks.duplex_prefix.replay \
    --model "$SERVED_MODEL" --port "$PORT" --seed "$seed" \
    --question click-red.wav --reference ref.wav
done
```
