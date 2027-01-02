# Rebuild and audit the A100 results

[Report](README.md) · [Source revisions](provenance.json) · [Verification counts](verification.json) · [File checksums](SHA256SUMS)

## Offline reproduction

Use Git, a POSIX shell and Python 3.11–3.14. The reporter uses the Python standard library. This check needs no checkpoint, WAV files, GPU or running server.

Run the following in a fresh directory. The first repository contains the evidence. The second fetches the exact reporter used in the experiment. For a pinned copy of the evidence, use the commit shown on this file's GitHub permalink.

```bash
set -eu
git clone -c core.autocrlf=false --single-branch --branch bench-results/minicpmo55-duplex-prefix \
  https://github.com/HEAVY-WOOD/vllm-omni.git records
git init -q replay
git -C replay config core.autocrlf false
git -C replay fetch --depth 1 https://github.com/HEAVY-WOOD/vllm-omni.git \
  b0984118769e085bdf6b2df954e535d804b7ea08
git -C replay checkout FETCH_HEAD -- benchmarks/__init__.py benchmarks/duplex_prefix
D="$PWD/records/minicpmo55/2027-01-02-a100"
(
  cd "$D"
  if command -v sha256sum >/dev/null
  then
    sha256sum -c SHA256SUMS
  else
    shasum -a 256 -c SHA256SUMS
  fi
)
cd replay
unset PYTHONPATH
mkdir rebuilt
for run in default invariant smoke quickstart quicklong
do
  expected=0
  if [ "$run" = default ]
  then
    expected=1
  fi
  if [ "$run" = quickstart ]
  then
    expected=2
  fi
  rc=0
  python3 -B -S -m benchmarks.duplex_prefix.results \
    "$D/$run" --out "rebuilt/$run" || rc=$?
  test "$rc" -eq "$expected"
  for file in summary.json trials.csv summary.md
  do
    cmp "$D/$run/$file" "rebuilt/$run/$file"
  done
done
echo "All 15 files match"
```

The default run returns **1** for differing click arguments. The short-prompt smoke run returns **2** because no repeat hit a cache block. The other three runs return **0**. The loop checks the exit status as well as the three files for each run.

## What ran

| Component | Revision | Role |
|---|---|---|
| [Replay and reporting, #13608](https://github.com/vllm-project/vllm-omni/pull/13608) | `b0984118` | Standalone client and server, paired client, offline reporter |
| [Stage 0, #13173](https://github.com/vllm-project/vllm-omni/pull/13173) | `8fa87068` | Verified prefix reuse in the five traced runs |
| Follow-up runner | `87f7032d`, local child of `b0984118` | GPU deployment, scheduler trace collection and memory sampling |
| Combined source tree | `8909291fcce195fcf02002730afc5df615a6874d` | Temporary merge of the runner and prefix policy |

The inference server ran from a Git archive, so the original manifests report `revision: unknown`. The [source metadata](provenance.json) records the verified revisions. Before and after the experiments, the combined source tree matched all 8,033 archived paths and the standalone tree matched all 8,022. The replay and reporting modules were identical in both trees. Each manifest carries the benchmark file hashes.

Both full runs used the same A100 80 GB PCIe card, a local vLLM 0.36.0 GPU environment with MiniCPM support modules, PyTorch 2.14.0+cu132, Transformers 5.25.1 and NVIDIA driver 570.133.20. The Thinker ran in eager BF16 with FlashAttention 2, synchronous scheduling, one session at a time and temperature zero. Both encoder caches were disabled. Only TP1 was tested.

The follow-up runner was local at capture time. **Offline reproduction is self-contained with #13608.** A new live comparison additionally requires the runner, #13173, the model and local audio. The following is the full-run recipe, with portable placeholders for the checkpoint, input WAVs and output paths. Supply the [same long instructions](inputs/screen-guide.txt). Use a fresh output directory for each invocation.

```bash
full_run() {
  python -m benchmarks.duplex_prefix --checkpoint "$MODEL" --gpus 0 \
    --question click-red.wav --reference "$MODEL/assets/ref_audio_en.wav" \
    --extra-instructions "$D/inputs/screen-guide.txt" \
    --mode full --seed 13173 --rounds 10 --order on,off \
    --context 4096 --util 0.95 --tail 12 --grace 12 --startup 1150 --out "$1"
}
(unset VLLM_BATCH_INVARIANT && full_run runs/default)
(export VLLM_BATCH_INVARIANT=1 && full_run runs/invariant)
```

Run the two commands separately because the default comparison exits 1. The request uses a mono PCM16 recording of “Click the red square” and the English reference asset. The alternate reference is a circular shift of the same clip. Original WAVs are excluded. A different recording can change the live result.

## Measurement details

Each call is checked against a synthetic red square. Its center is generated from the screen seed. The client counts a hit if **both** integer coordinates are within 125 of the center on a 0–1,000 grid, the final speech packet has been sent and the first call is timely. Matching arguments requires exact equality. For example, two clicks can both hit a target yet fail the equality check.

- First-click latency runs from the planned end of the question to client receipt of the first correct tool call. The client timestamps receipt before enqueueing the event. It includes transport and replay pacing. Model startup is excluded.
- Prefill is scheduler wall time from the first dispatch through the last successful prefill reply. The probe excludes its initial context hashing and history scan.
- The active arm accepts a prefix only when attention and recurrent blocks agree with the request. Each JSONL line contains the first-prefill trace. Check `proof == reused`, `computed + reused == prompt` and alignment to `block`. The `common` field bounds possible reuse. A shared prefix alone does not establish a hit.
- The full runs used seeds 13173–13182, one unscored warm-up per arm and seven cases per seed. The recording, reference, screen and configuration match within each on/off pair. Seeds 13175 and 13180 produce the same repeat stimulus. Pairing still uses the seed, case and arm.
- Device peaks include startup and were sampled every 500 ms. The full runs peaked at 75,903 MiB by default and 75,639 MiB with batch invariance. Separate process samples found no other work on that card during the two full runs. Another card on the host was busy for part of the second run. The 4,096-token smoke check saw other work during startup and is used only as a functional check.

| Run | Context | Server order | Instructions | Deployment profiles |
|---|---:|---|---|---|
| Default | 4,096 | on → off | Long | [On](default/on.yaml) · [Off](default/off.yaml) |
| Batch invariant | 4,096 | on → off | Long | [On](invariant/on.yaml) · [Off](invariant/off.yaml) |
| Smoke | 4,096 | on → off | Long | [On](smoke/on.yaml) · [Off](smoke/off.yaml) |
| Short prompt | 8,192 | off → on | No extra guide | [On](quickstart/on.yaml) · [Off](quickstart/off.yaml) |
| Long prompt | 8,192 | off → on | Long | [On](quicklong/on.yaml) · [Off](quicklong/off.yaml) |

## Redaction and verification

1. Checked the original capture files against their checksum inventory. Compared every embedded scheduler trace with the separate scheduler file for the same arm and trial. All 302 matched, including ten warm-ups with index `-1`. The [four standalone records](standalone/README.md) have no scheduler traces.
2. Regenerated all 15 original outputs from the private inputs with the pinned reporter. Each file matched its live counterpart byte for byte, including runs with nonzero verdicts.
3. Replaced session, stimulus, audio and context identifiers with consistent aliases. Equal inputs keep equal aliases. Removed paths, ports, hardware identifiers, absolute timestamps and audio fingerprints. Only the scheduling and workload fields needed for inspection are retained in the manifests. No credentials, recordings, model files or server logs are included.
4. Preserved original numeric measurements, tool calls, order, verdicts and warm-ups. In each public `summary.json` only `input_id` values changed. All five CSV files and five Markdown reports are byte-identical to the original outputs. The ten peak-memory pairs preserve the inputs needed to rebuild the memory tables.
5. Regenerated the five reports from the redacted records. Each of the 15 files matched its public counterpart byte for byte. The [checksums](SHA256SUMS) cover all files in this report directory except the checksum list itself.

The per-session evidence is limited to the client records and first-prefill traces. It does not capture every model step or the entire WebSocket stream. These results apply to the tested deployment. They do not establish a general speedup or numerical equivalence on other workloads.
