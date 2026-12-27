"""Rebuild the PR table and per-disconnect index from the exported records. Standard library only."""

import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from collections import Counter

ROOT = Path(__file__).resolve().parent
MIB = 1 << 20


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()]


def check_files():
    checked = set()
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = ROOT / name
        assert path.resolve().is_relative_to(ROOT) and not path.is_symlink()
        assert name not in checked and hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
        checked.add(name)
    assert {"README.md", "verify.py", "disconnects.csv", "environment.json"} <= checked
    print(f"SHA-256 verified for {len(checked)} files")


def replay(pool, script, saved):
    path = ROOT / pool
    output = subprocess.check_output(
        [sys.executable, "-B", "-E", "-s", str(path / "reports" / script), str(path / "records")],
        cwd=ROOT,
    )
    saved_report = read(path / "reports" / saved)
    assert json.loads(output) == saved_report, (pool, saved)
    return saved_report


def inspect_run(pool, part, report, writer):
    root = ROOT / pool / "records"
    path = root / part
    summary = read(root / "summary.json")[part]
    assert summary["commit"] == read(ROOT / "environment.json")["vllm_omni"][part]
    assert summary == dict(read(path / "result.json"), commit=summary["commit"], gpu_indices=[0, 1])
    assert summary == dict(
        read(path / "measurement.json"), service_exit=0, commit=summary["commit"], gpu_indices=[0, 1]
    )
    events = rows(path / "events.jsonl")
    clients = rows(path / "requests.jsonl")
    log = (path / "server.log").read_text(encoding="utf-8")
    assert len(clients) == len({r["id"] for r in clients}) == 301
    assert Counter(r["group"] for r in clients) == dict(text=100, speech=100, disconnect=100, recovery=1)
    assert all(r["http"] == 200 and r["start"] <= r["end"] for r in clients)
    assert all(e["event"] != "error" and e.get("ok", True) for e in events)
    init = [e for e in events if e["event"] == "init"]
    assert len(init) == 3 and {e["stage"] for e in init if e["can_put"]} == {0, 1}
    assert {e["stage"]: e["cap"] // MIB for e in init} == {0: 512, 1: 512, 2: 128}
    assert all(e["protocol"] == "tcp" and e["ttl"] == 60 for e in init)
    assert all(e["pool"] == ("cpu" if pool == "cpu" else "cuda:0") for e in init)
    assert all(f"/src/{part}/" in e["source"] for e in init)
    last_close = max(r["end"] for r in clients if r["group"] == "disconnect")
    (recovery,) = [r for r in clients if r["group"] == "recovery"]
    pools = {s: [e for e in events if e["event"] == "pool" and e["stage"] == s] for s in (0, 1)}
    for samples in pools.values():
        end = samples[-1]
        assert end["t"] > recovery["end"] + 70 and end["free"] == end["capacity"]
        assert not end["pending"] and not end["active"]
    # Stage 0 is the sender whose capacity is reported in the PR.
    post = [s for s in pools[0] if 2 <= s["t"] - last_close <= 3 and s["t"] < recovery["start"]]
    assert post and all(not s["active"] and s["pending"] == post[0]["pending"] for s in post)
    pending = post[0]["pending"]
    free = 512 * MIB - sum((n + 4095) // 4096 * 4096 for n in pending.values())
    assert all(s["free"] == free for s in post)

    puts = {e["key"]: e for e in events if e["event"] == "put"}
    gets = {e["key"]: e for e in events if e["event"] == "get"}
    released = {
        rid: e for e in events if e["event"] == "release" and e["stage"] == 0 for rid in e["ids"]
    }
    workers = {rid.rsplit("-", 1)[0]: rid for rid in released}
    assert len(puts) == 302 and len(gets) == 202 and len(workers) == len(released) == 301
    cleaned = [e for e in events if e["event"] == "cleanup" and e["stage"] == 0]
    cleanups = {e["prefix"]: e for e in cleaned}
    assert len(cleanups) == len(cleaned) and all(e["count"] == 1 for e in cleaned)
    expired = set(re.findall(r"cleaned up stale buffer for (\S+)", log))
    aborted = {
        r
        for s in log.splitlines()
        if "Aborted request(s)" in s
        for r in re.findall(r"chatcmpl-[a-zA-Z0-9_-]+", s)
    }
    assert len(aborted) == 100
    sizes = Counter()
    for req in clients:
        rid = workers[req["id"]]
        first, second = rid + "_0_0@0_1", rid + "_1_0@1_2"
        if req["group"] != "disconnect":
            assert req["done"] and not req["disconnect"] and rid not in aborted
            if req["group"] == "text":
                assert req["audio_bytes"] == 0 and first not in puts
            else:
                assert req["audio_bytes"] > 44
                for stage, key in enumerate((first, second)):
                    assert puts[key]["stage"] == stage and gets[key]["stage"] == stage + 1
                    assert puts[key]["size"] == gets[key]["size"] > 0
            continue
        assert req["disconnect"] and not req["done"] and req["text_chars"] > 0
        assert rid in aborted and puts[first]["stage"] == 0 and first not in gets
        size = puts[first]["size"]
        sizes[size] += 1
        # A producer can finish its final put after the release notification.
        cleanup = cleanups.get(rid + "_0_")
        count = cleanup["count"] if cleanup else 0
        returned = released[rid]["count"]
        assert count == int(part == "after")
        if cleanup:
            assert 0 <= cleanup["t"] - puts[first]["t"] < 60
            assert returned == int(cleanup["t"] <= released[rid]["t"])
        else:
            assert returned == 0
        assert (first in expired) == (first in pending) == (part == "before")
        if first in pending:
            assert pending[first] == size
        writer.writerow(
            [
                pool,
                part,
                req["id"],
                rid,
                size,
                int(rid in aborted),
                int(rid in released),
                returned,
                int(first in gets),
                count,
                int(first in expired),
                int(first in pending),
            ]
        )
    assert len(expired) == len(pending) == report["ttl_all"] == 100 - len(cleanups)
    assert set(sizes) == {55, 24757295} and report["cleanup_entries"] == len(cleanups)
    print(
        f"{pool:<5} {part:<6} {sizes[24757295]:>5} {sizes[55]:>5} {len(cleanups):>7} "
        f"{len(expired):>5} {free / MIB:>10.2f}"
    )
    return len(clients), len(events)


def rebuild():
    index = io.StringIO()
    writer = csv.writer(index, lineterminator="\n")
    writer.writerow(
        [
            "pool",
            "revision",
            "client_id",
            "worker_id",
            "bytes",
            "aborted",
            "release_notified",
            "release_return_count",
            "read_by_stage_1",
            "request_cleanup",
            "ttl_cleanup",
            "pending_before_recovery",
        ]
    )
    requests = observations = 0
    print("pool  run    large small cleanup   TTL   free MiB")
    for pool in ("cpu", "cuda"):
        report = replay(pool, "verify.py", "verification.json")
        for part in ("before", "after"):
            n, m = inspect_run(pool, part, report[part], writer)
            requests += n
            observations += m
    print(f"{requests} requests, {observations} serving events, 400 disconnects")
    probes = replay("cuda", "check_probes.py", "probes.json")
    for part in ("before", "after"):
        probe = probes[part]
        print(
            f"CUDA {part}: {probe['free_after_release']} bytes free, immediate reuse = {probe['immediate_reuse']}"
        )
    print(
        f"CUDA after: {probes['after']['confirmed_overlaps']}/{probes['after']['attempted_overlap']} overlaps"
    )
    return index.getvalue().encode("utf-8")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O or PYTHONOPTIMIZE to enable the verification assertions.")
    check_files()
    assert rebuild() == (ROOT / "disconnects.csv").read_bytes(), "disconnect index differs"
    print("Reports and per-request index match the exported records.")
