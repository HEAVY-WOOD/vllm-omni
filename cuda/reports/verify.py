"""Verify per-key lifetimes and exactly matched receipts. No request IDs are written to the report."""
import hashlib
import json
from pathlib import Path
from collections import Counter
import statistics
import sys
from audit import audit

def load(p): return json.loads(p.read_text())
def events(p): return [json.loads(s) for s in p.read_text().splitlines()]
def check(folder,part):
    p=folder/part
    measured=load(p/"result.json")
    x=audit(p)
    timeline=events(p/"events.jsonl")
    req=events(p/"requests.jsonl")
    aborted={r["id"] for r in req if r["disconnect"]}
    by_key={r["key"]:r for r in timeline if r["event"]=="put"}
    gets={r["key"]:r for r in timeline if r["event"]=="get"}
    releases={i:r for r in timeline if r["event"]=="release" and r["stage"]==0 for i in r["ids"]}
    cleanups={r["prefix"]:r for r in timeline if r["event"]=="cleanup" and r["stage"]==0}
    samples=[r for r in timeline if r["event"]=="pool" and r["stage"]==0]
    unmatched=set(by_key)-set(gets)
    assert len(by_key)==sum(r["event"]=="put" for r in timeline)
    for k,g in gets.items():
        assert by_key[k]["size"]==g["size"] and g["stage"]==by_key[k]["stage"]+1
    since_put=[]; held=[]; sizes=Counter()
    for k in unmatched:
        b=by_key[k]
        if b["stage"]!=0: continue
        rid=k.rsplit("_",3)[0]
        assert (rid in aborted or rid.rsplit("-",1)[0] in aborted) and rid in releases
        prefix=k.split("@")[0].rsplit("_",1)[0]+"_"
        sizes[b["size"]]+=1
        if part=="after":
            free=cleanups[prefix]
            assert free["count"]==1
            since_put.append(round(1000*(free["t"]-b["t"]),3))
        else:
            lasts=[r["t"] for r in samples if k in r["pending"] and k not in r["active"]]
            assert lasts
            held.append(max(lasts)-releases[rid]["t"])
    g=x["groups"]["disconnect"]
    assert measured["passed"] and measured["service_exit"]==0
    assert x["final_free"]==x["pool_capacity"] and x["final_pending"]==0
    assert g["server_aborts"]==g["closed_early"]==g["release_notified"]==100
    assert g["unread_stage0"]==measured["unread_stage0"]==sum(sizes.values())
    assert g["unread_stage0"]==g["observed_abort"]==g["observed_release"]
    assert g["unread_stage0"]==(g["ttl"] if part=="before" else g["free_before_ttl"])
    assert x["groups"]["speech"]["audio"]==100 and x["groups"]["recovery"]["audio"]==1
    assert x["groups"]["text"]["http200"]==100 and x["groups"]["text"]["audio"]==0
    assert measured["verified_speech_both_hops"]==101
    init=[e for e in timeline if e["event"]=="init"]
    assert len(init)==3
    assert {e["stage"]:e["visible"] for e in init}=={0:"0",1:"1",2:"0"}
    assert all(e["is_cuda"] and e["registered"] and e["pool"]=="cuda:0" and e["protocol"]=="tcp" for e in init)
    assert len(req)==301 and len({r["id"] for r in req})==301
    assert all(r["http"]==200 for r in req)
    assert all(r["done"] and not r["disconnect"] for r in req if r["group"]!="disconnect")
    assert all(not r["done"] and r["disconnect"] for r in req if r["group"]=="disconnect")
    last_drop=max(r["end"] for r in req if r["group"]=="disconnect")
    recovery,=[r for r in req if r["group"]=="recovery"]
    post=[s for s in samples if last_drop+2<s["t"]<recovery["start"]]
    assert post and samples[-1]["t"]-recovery["end"]>70
    x["stage_gpu_map"]={e["stage"]:int(e["visible"]) for e in init}
    x["cuda_registered"]=True
    x["after_disconnects_before_recovery"]=[dict(free_bytes=s["free"],pending=len(s["pending"]),active=len(s["active"])) for s in post]
    x["observation_after_recovery_s"]=round(samples[-1]["t"]-recovery["end"],2)
    x["gpu_indices"]=load(folder/"summary.json")[part]["gpu_indices"]
    assert x["gpu_indices"]==[0,1]
    x["revision"]=load(folder/"summary.json")[part]["commit"]
    x["release_to_last_held_sample_min_s"]=round(min(held),3) if held else None
    x["max_observed_put_to_cleanup_ms"]=max(since_put,default=None)
    x["median_observed_put_to_cleanup_ms"]=statistics.median(since_put) if since_put else None
    x["combined_unread_bytes"]=sum(k*v for k,v in sizes.items())
    x["aligned_unread_bytes"]=sum(((k+4095)//4096)*4096*v for k,v in sizes.items())
    x["received_bytes_matched_by_size"]=sum(g["size"] for g in gets.values())
    x["sha256"]={s:hashlib.sha256((p/s).read_bytes()).hexdigest() for s in ("events.jsonl","requests.jsonl","server.log")}
    return x

if __name__=="__main__":
    folder=Path(sys.argv[1])
    for part in ("before","after"):
        assert load(folder/part/"launch.json")["groups"]==["text","speech","disconnect"]
    print(json.dumps({part:check(folder,part) for part in ("before","after")},indent=2))
