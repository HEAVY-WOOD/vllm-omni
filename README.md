# Mooncake request cleanup after a client disconnect

Supporting records for [vLLM-Omni PR #13098](https://github.com/vllm-project/vllm-omni/pull/13098) and [issue #13079](https://github.com/vllm-project/vllm-omni/issues/13079). The four three-stage serving runs compare [the baseline](https://github.com/vllm-project/vllm-omni/commit/c887de2b199c59ec0de2f313e0b73274ab755d63) with [the fix](https://github.com/vllm-project/vllm-omni/commit/e46f18eb77e635c7804d206c2207d97d4676a095). The subsequent [test-only commit](https://github.com/vllm-project/vllm-omni/commit/ca76397eeda66a130ed543cc0a790fbdb4414e06) came after these runs.

## Verify offline

Download the snapshot linked from the PR and run this in the extracted directory with Python 3.10 or later.

```sh
python3 -B verify.py
```

[The verifier](verify.py) uses only the standard library. It checks [file hashes](SHA256SUMS), reruns the archived analyses, matches requests to worker events, recomputes the table and compares all 400 rows of [disconnects.csv](disconnects.csv). It requires no network, GPU, model or vLLM installation. It does not start a server or load the live observer.

| Sender pool | Run | Large / small unread | Request cleanup | TTL cleanup | Free MiB before recovery |
| --- | --- | ---: | ---: | ---: | ---: |
| Pinned CPU | [before](cpu/records/before) | 8 / 92 | 0 | 100 | 322.73 |
| Pinned CPU | [after](cpu/records/after) | 5 / 95 | 100 | 0 | 512.00 |
| CUDA | [before](cuda/records/before) | 7 / 93 | 0 | 100 | 346.34 |
| CUDA | [after](cuda/records/after) | 5 / 95 | 100 | 0 | 512.00 |

**What counted as cleanup?** Each disconnected request produced a stage 0 publication with no matching stage 1 read. The table counts successful prefix cleanups for those keys, including deferred cleanup. In each fixed run, 99 release calls returned zero before the cleanup happened. One returned one after cleanup. [The data plane](https://github.com/vllm-project/vllm-omni/blob/e46f18eb77e635c7804d206c2207d97d4676a095/vllm_omni/worker/omni_data_plane.py#L1034-L1071) defers reclamation while the producer is still active. The CSV distinguishes `release_return_count` from `request_cleanup`.

To inspect one case, search for `chatcmpl-cpu-after-201` in [requests](cpu/records/after/requests.jsonl), [abort messages](cpu/records/after/server.log) and [worker events](cpu/records/after/events.jsonl). The worker ID adds an eight-digit hexadecimal suffix. Compare with [baseline TTL messages](cpu/records/before/server.log) for the same workload. IDs are local to each run.

**How was free space measured?** The verifier samples the 512 MiB stage 0 pool 2–3 seconds after the last disconnect, before recovery, and checks the 4 KiB alignment of each pending entry. Large entries are 24,757,295 bytes and small ones are 55 bytes. The mix varies with timing. Both senders eventually returned to full capacity in every run. These values measure reusable space inside allocated pools. They say nothing about a drop in process RSS or VRAM usage.

## Records and setup

| Experiment | Observations | Configuration | Client and observer | Analysis |
| --- | --- | --- | --- | --- |
| Pinned CPU | [Records](cpu/records) | [YAML](cpu/config) | [Client](cpu/tools/disconnect.py) · [Observer](cpu/tools/observer/sitecustomize.py) | [Report](cpu/reports/verification.json) · [Script](cpu/reports/verify.py) |
| CUDA | [Records](cuda/records) | [YAML](cuda/config) | [Client](cuda/tools/disconnect.py) · [Observer](cuda/tools/observer/sitecustomize.py) | [Report](cuda/reports/verification.json) · [Script](cuda/reports/verify.py) |
| CUDA reuse and overlap | [Before](cuda/records/probe-before) · [After](cuda/records/probe-after) | [Probe settings and code](cuda/tools/gpupool.py) | [Observer](cuda/tools/observer/sitecustomize.py) | [Report](cuda/reports/probes.json) · [Script](cuda/reports/check_probes.py) |

- [Environment](environment.json) and [model asset checksums](model-assets.json) identify the software, two 24 GiB RTX 3090s and [Qwen2.5-Omni-3B configuration](https://huggingface.co/Qwen/Qwen2.5-Omni-3B/tree/f75b40e3da2003cdd6e1829b1f420ca70797c34e). Both pool types used GPU workers, dummy weights, eager execution and native TCP loopback on both hops. Stages ran on GPUs 0, 1 and 0. Stage 1 reused its input connector as a sender. The three `init` records show actual capacities of 512, 512 and 128 MiB.
- Each run sent 100 text streams, 100 complete text/audio streams, 100 text/audio streams closed after the first nonempty text delta, then one recovery speech request. The client used `/v1/chat/completions`, `"sea " * 3000` and `max_tokens=2`. It waited 3 seconds before recovery and observed another 76 seconds with a 60-second TTL. The two hops were matched by key and length for 101 completed speech requests per run.
- Each serving directory contains the launch arguments, 301 client records, worker events, filtered server messages, the pre-shutdown measurement and the result including the service exit status. The pool sampler attempts a snapshot every 0.5 seconds and skips busy locks. Events record method returns. A release may precede the final put.
- The separate CUDA probe filled a 4 KiB pool with an unread 128-byte tensor. The next put failed on the baseline until explicit cleanup. The fix allowed immediate reuse. In three confirmed overlaps on the fixed revision, the probe reclaimed only the unread block while a 16 MiB transfer was active. The receiver checked that payload and a separate request's 128 bytes against generated bytes. The offline audit checks the recorded outcomes and loopback counters. It cannot replay those live byte comparisons.

<details>
<summary>How the live runs were configured</summary>

The two pool types used separate Mooncake builds. For each pool, the YAML resolves the base deployment from `src/before` or `src/after` under that pool's directory. Use the corresponding vLLM-Omni revisions in [environment.json](environment.json). The following example is the normalized [CPU after launch](cpu/records/after/launch.json). `MODEL` points to the local configuration and tokenizer assets. Each run used its own isolated network and process namespace.

```sh
export MC13079_PORT=42180
vllm serve "$MODEL" --omni --served-model-name Qwen/Qwen2.5-Omni-3B \
  --deploy-config config/after.yaml --host 127.0.0.1 --port 42160 \
  --stage-init-timeout 900 --init-timeout 900
```

For live instrumentation the experiment set `WHICH` to the run name, `SRC` to the checkout, `OUT` to a fresh result directory and `MC13079_LOG` to its `events.jsonl`. It put the checkout and `tools/observer` on the experiment processes' Python path. The observer wraps connector calls in those processes. The original driver invoked `disconnect.run(out, cmd, 42160)` to launch the service and send the requests. The probe ran separately. The archived collection scripts retain their isolation checks. Host-specific scheduling, namespace setup and model files are excluded. Use the offline command above to audit this snapshot.

</details>

## Scope and redaction

The export keeps every row of the four request streams, all 11,376 serving events and 61 probe events. Request and worker IDs and process numbers were remapped consistently per run. Monotonic times share a run-relative origin. Local paths were replaced with portable equivalents. The CSV is derived. The two serving reports were regenerated for the exported file hashes. All non-hash measurements and the probe report match the original analyses.

`server.log` and `run.log` are **filtered excerpts**. They retain abort, TTL, token-trimming, transport and probe messages where present, including the expected baseline pool exhaustion. The CPU build reported that Mooncake EP was unavailable. Its import messages are retained. Both CPU runs completed with the TCP Transfer Engine. Repeated abort messages are counted by unique request ID. Machine identifiers, stack frames, startup noise and generated media are excluded.

These runs do not cover hardware RDMA, GPUDirect RDMA, cross-host traffic or real-weight model quality. The dummy-weight runs emitted token-trimming warnings. Native write failures were simulated separately in unit tests.

Codex assisted with the experiments, redaction, verification scripts and documentation.
