"""Offline audit of the experiment records. Report only aggregate counts and capacities."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

def audit(p):
    def read(name): return [json.loads(s) for s in (p/name).read_text().splitlines()]
    clients=read("requests.jsonl")
    by_id={x["id"]:x for x in clients}
    assert len(by_id)==len(clients)
    events=read("events.jsonl")
    log=(p/"server.log").read_text(errors="replace")
    releases={}
    pubs={}
    gets={}
    reclaim={}
    samples=[]
    for e in events:
        if e["event"]=="init":
            assert e["protocol"]=="tcp" and e["pool"]=="cuda:0" and e["is_cuda"] and e["registered"] and e["ttl"]==60
        if e["event"]=="put" and e["stage"]==0:
            assert e["ok"] and e["key"] not in pubs
            pubs[e["key"]]=e
        if e["event"]=="get":
            assert e["key"] not in gets
            gets[e["key"]]=e
        if e["event"]=="cleanup" and e["stage"]==0:
            assert e["prefix"] not in reclaim
            reclaim[e["prefix"]]=e
        if e["event"]=="release" and e["stage"]==0:
            for rid in e["ids"]: releases.setdefault(rid,e)
        if e["event"]=="pool" and e["stage"]==0: samples.append(e)
    expired={s.split("cleaned up stale buffer for ")[-1].strip() for s in log.splitlines()
             if "TTL expired" in s and "cleaned up stale buffer for " in s}
    aborts=set()
    for s in log.splitlines():
        if "Aborted request(s)" in s:
            aborts.update(re.findall(r"chatcmpl-[a-zA-Z0-9_-]+",s.split("Aborted request(s)")[-1]))
    def match(rid):
        # Match the public token plus its 8-character random, worker-only suffix.
        if rid in by_id: return rid
        trimmed=re.sub(r"-[0-9a-fA-F]{8}$","",rid)
        return trimmed if trimmed in by_id else None
    groups={}
    for name in ("text","speech","disconnect","recovery"):
        ids={rid for rid,req in by_id.items() if req['group']==name}
        requests=[by_id[i] for i in ids]
        consumed=set()
        left=[]
        for key,e in pubs.items():
            rid=key.rsplit("_",3)[0]
            if match(rid) not in ids: continue
            if key in gets:
                assert gets[key]['size']==e['size'] and gets[key]['stage']==1
                consumed.add(match(rid)); continue
            prefix=key.split("@")[0].rsplit("_",1)[0]+"_"
            reaped=reclaim.get(prefix)
            times=[s["t"] for s in samples if key in s["pending"] and key not in s["active"]]
            left.append(dict(bytes=e['size'],ttl=key in expired,observed_abort=rid in aborts,
                             observed_release=rid in releases,free_before_ttl=bool(reaped and -.2<=reaped['t']-e['t']<60),
                             held_3s_after_release=bool(times and rid in releases and max(times)-releases[rid]['t']>=3)))
        groups[name]=dict(http200=sum(r['http']==200 for r in requests),audio=sum(r['audio_bytes']>44 for r in requests),
                          closed_early=sum(r['disconnect'] and not r['done'] for r in requests),
                          server_aborts=len({match(a) for a in aborts} & ids),
                          release_notified=len({match(r) for r in releases} & ids),received_stage0=len(consumed),
                          unread_stage0=len(left),unread_bytes_histogram=dict(Counter(k['bytes'] for k in left)),
                          **{k:sum(r[k] for r in left) for k in ('ttl','observed_abort','observed_release','free_before_ttl','held_3s_after_release')})
    return dict(groups=groups,peak_unread_and_pending=max(len(x["pending"]) for x in samples),
                pool_capacity=samples[0]["capacity"],min_sampled_free=min(x["free"] for x in samples),
                final_free=samples[-1]["free"],ttl_all=len(expired),cleanup_entries=sum(r["count"] for r in reclaim.values()),
                final_pending=len(samples[-1]["pending"]),final_active=len(samples[-1]['active']))
if __name__=="__main__":
    print(json.dumps({Path(x).name:audit(Path(x)) for x in sys.argv[1:]},indent=2))
