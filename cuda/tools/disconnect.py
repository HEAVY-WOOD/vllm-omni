"""Qwen2.5-Omni #13079 HTTP/SSE controls and connection-close test. Private loopback only."""
import base64
import collections
import http.client
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import threading
import time

COUNT=100
MODEL="Qwen/Qwen2.5-Omni-3B"
GROUPS=("text","speech","disconnect")
CLOCK=time.monotonic

def save(path,x):
    tmp=path.with_suffix(".new")
    tmp.write_text(json.dumps(x,indent=2,ensure_ascii=False)+"\n")
    tmp.replace(path)

def lines(p):
    if not p.exists(): return []
    raw=p.read_bytes()
    return [json.loads(row) for row in raw.split(b"\n")[:-1] if row]

def send(port,group):
    dropping=group=="disconnect"
    body=dict(model=MODEL,messages=[dict(role="user",content="sea "*3000)],
              modalities=["text"] if group=="text" else ["text","audio"],max_tokens=2,stream=True)
    start=CLOCK()
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=120)
    rid=None
    audio=text=0
    dropped=done=False
    try:
        conn.request("POST","/v1/chat/completions",json.dumps(body),
                     {"Content-Type":"application/json","Connection":"close","Accept":"text/event-stream"})
        with conn.getresponse() as r:
            if r.status!=200: raise ValueError((r.status,r.read(400)))
            if "text/event-stream" not in r.getheader("content-type",""): raise ValueError("not SSE")
            # readline returns at the first SSE line; iter_content with a large buffer can hide a disconnect.
            while True:
                raw=r.readline(16<<20)
                if not raw: break
                if not raw.startswith(b"data:"): continue
                payload=raw[5:].strip()
                if payload==b"[DONE]":
                    done=True
                    break
                chunk=json.loads(payload)
                if "error" in chunk: raise ValueError(str(chunk["error"])[:420])
                if not rid: rid=chunk.get("id")
                if not rid or chunk.get("id",rid)!=rid: raise ValueError("Missing or inconsistent ID")
                modality=chunk.get("modality")
                for choice in chunk.get("choices",[]):
                    delta=choice.get("delta") or {}
                    value=delta.get("content")
                    if not value: continue
                    if modality=="audio":
                        audio+=len(base64.b64decode(value,validate=True))
                    elif modality=="text":
                        text+=len(value)
                if dropping and text:
                    if audio: raise ValueError("audio arrived before disconnect")
                    dropped=True
                    break
    finally:
        conn.close()
    if not (rid and text and dropped==dropping and done!=dropping):
        raise ValueError(("incomplete or missed SSE",rid,text,dropped,done))
    if (group in ("speech","recovery") and audio<=44) or (group in ("text","disconnect") and audio):
        raise ValueError(("unexpected audio size",audio,group))
    return dict(group=group,id=rid,http=200,audio_bytes=audio,text_chars=text,disconnect=dropped,done=done,
                start=start,end=CLOCK())

def endpoint(port,path):
    h=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
    try:
        h.request("GET",path)
        with h.getresponse() as r:
            if r.status!=200: raise ValueError(r.status)
            return r.read()
    finally: h.close()

def find_id(s,ids):
    # A worker can suffix the external request ID. Match at a delimiter, never at a partial ID.
    if s in ids: return s
    for i in range(len(s)-1,0,-1):
        if s[i] in "-_:@." and s[:i] in ids: return s[:i]
    return None

def summarize(rows,events,log,which):
    ids={r["id"]:r["group"] for r in rows}
    issues=[]
    def check(val,why):
        if not val: issues.append(why)
    check(len(ids)==len(rows),"duplicate response ID")
    groups=collections.Counter(ids.values())
    check(all(groups[g]==COUNT for g in GROUPS) and groups["recovery"]==1,"incomplete controls")
    errors=[s for s in ("MC13079_OBSERVER_ERROR","Pool exhausted","Rejecting put for","RDMA write failed",
                       "RDMA Get timed out","Abort failed for request","release_request_resources on replica")
            if s in log]
    check(not errors and not any(e["event"]=="error" or e.get("ok") is False for e in events),"transport/observer errors")
    initial=[r for r in events if r["event"]=="init"]
    check({r["stage"] for r in initial if r["protocol"]=="tcp" and r["pool"]=="cuda:0" and r["is_cuda"] and r["registered"]
           and r["ttl"]==60 and f"/src/{which}/" in r["source"]}=={0,1,2},"missing actual CUDA pool or wrong code")
    check({r["stage"] for r in initial if r["can_put"]}=={0,1},"sender roles")
    resumed=set()
    for line in log.splitlines():
        if "Aborted request(s)" in line:
            for token in re.findall(r"[a-zA-Z0-9_.:@-]+",line.split("Aborted request(s)")[-1]):
                if rid:=find_id(token,ids): resumed.add(rid)
    drops={rid for rid,g in ids.items() if g=="disconnect"}
    aborted=resumed & drops
    check(bool(aborted),"no server-confirmed abort")
    actions=collections.defaultdict(list)
    released=set()
    for e in events:
        if e["event"] in ("put","get","cleanup"):
            key=e.get("key") or e.get("prefix","")
            if rid:=find_id(key,ids): actions[rid].append(e)
        if e["event"]=="release" and e["stage"]==0:
            for label in e["ids"]:
                if rid:=find_id(label,ids): released.add(rid)
    full={rid for rid,g in ids.items() if g in ("speech","recovery")}
    complete={rid for rid in full if {e["stage"] for e in actions[rid] if e["event"]=="get"}=={1,2}}
    check(complete==full,"full speech not correlated with both TCP hops")
    check(bool(aborted & released),"no stage-0 release correlated with an abort")
    expired=set()
    for line in log.splitlines():
        if "TTL expired" in line and "cleaned up stale buffer for " in line:
            expired.add(line.split("cleaned up stale buffer for ")[-1].split()[0])
    held=set()
    pools={0:[],1:[]}
    closed={r["id"]:r["end"] for r in rows}
    for e in events:
        if e["event"]!="pool" or e["stage"] not in pools: continue
        pools[e["stage"]].append(e)
        for key in e["pending"]:
            rid=find_id(key,ids)
            if rid in aborted and key not in e["active"] and e["t"]-closed[rid]>=3:
                held.add(key)
    actual_ttl={k for k in expired if find_id(k,ids) in aborted}
    cleanup={}; leftovers=[]; large=0; published=0
    for rid in sorted(aborted & released):
        consumed={e["key"] for e in actions[rid] if e["event"]=="get"}
        pubs=[e for e in actions[rid] if e["event"]=="put" and e["stage"]==0 and e["key"] not in consumed]
        for e in pubs:
            published+=1
            if e["size"]>=1<<20: large+=1
            done=[a for a in actions[rid] if a["event"]=="cleanup" and a["stage"]==0 and a["count"]>0
                  and e["key"].partition("@")[0].rpartition("_")[0]+"_"==a["prefix"] and -.2<=a["t"]-e["t"]<60]
            if done:
                cleanup[e["key"]]=max(0,round(done[0]["t"]-e["t"],5))
            else: leftovers.append(e["key"])
    baseline={k for k in leftovers if k in actual_ttl and k in held}
    check(bool(published),"no confirmed unread publication")
    if which=="before":
        check(bool(baseline),"no unread stage-0 entry retained to TTL")
    else:
        check(bool(cleanup) and not leftovers,"no direct reclamation or lingering unread publication")
        check(not expired,"TTL needed for an entry after fix")
    pool_summary={}
    for stage,samples in pools.items():
        if not samples:
            issues.append(f"no pool samples {stage}")
            continue
        last=samples[-1]
        check(not last["pending"] and not last["active"] and last["free"]==last["capacity"],f"pool {stage} not restored")
        pool_summary[stage]=dict(samples=len(samples),capacity=last["capacity"],min_free=min(x["free"] for x in samples),
                                 final_free=last["free"],max_pending=max(len(x["pending"]) for x in samples))
    return dict(which=which,passed=not issues,issues=issues,errors=errors,requests=dict(groups),
                verified_speech_both_hops=len(complete),confirmed_aborts=len(aborted),
                confirmed_aborts_with_stage0_release=len(aborted & released),unread_stage0=published,
                unread_stage0_over_1MiB=large,held_over_3s=len(held),ttl_all=len(expired),
                held_to_ttl_stage0=len(baseline),reclaimed_before_ttl_stage0=len(cleanup),
                max_reclaim_s=max(cleanup.values(),default=None),pools=pool_summary)

def run(out,cmd,port):
    which=os.environ["WHICH"]
    assert os.environ["CUDA_VISIBLE_DEVICES"]=="0,1" and os.getpid()==1
    assert (out/"allowed").is_file()
    events=out/"events.jsonl"
    log=out/"server.log"
    rows=[]
    def progress(phase,**kw):
        save(out/"phase.json",dict(phase=phase,requests=len(rows),t=CLOCK(),**kw))
    save(out/"launch.json",dict(command=cmd,groups=GROUPS,count=COUNT,ttl=60,devices=[0,1,0],which=which))
    progress("starting")
    with log.open("w") as logfile:
        service=subprocess.Popen(cmd,stdout=logfile,stderr=subprocess.STDOUT)
    def alive():
        if service.poll() is not None: raise RuntimeError(f"server exit {service.returncode}")
    def request(group,index):
        alive()
        progress("requests",group=group,index=index)
        row=send(port,group)
        with (out/"requests.jsonl").open("a") as writer: print(json.dumps(row),file=writer)
        rows.append(row)
        if index in (1,5) or index%10==0: print(which,group,index,row["http"],row["audio_bytes"],flush=True)
    def headroom():
        # Avoid turning the retention comparison into a deliberate pool-exhaustion stress test.
        start=CLOCK()
        while True:
            alive()
            samples=[e for e in lines(events) if e["event"]=="pool" and e["stage"]==0]
            if samples and CLOCK()-samples[-1]["t"]<5 and samples[-1]["free"]>=160<<20: return
            if CLOCK()-start>80: raise RuntimeError("stage-0 pool unavailable or too little headroom")
            progress("headroom")
            time.sleep(1)
    result=None
    try:
        deadline=CLOCK()+960
        while CLOCK()<deadline:
            alive()
            try:
                endpoint(port,"/health")
                if json.loads(endpoint(port,"/v1/models"))["data"]: break
            except (OSError,ValueError,http.client.HTTPException): pass
            time.sleep(2)
        else: raise TimeoutError("readiness")
        print("service ready",which,flush=True)
        for group in GROUPS:
            for index in range(1,COUNT+1):
                if group=="disconnect":
                    headroom()
                request(group,index)
                if index==1 and group=="speech":
                    e=lines(events)
                    if not {0,1,2}.issubset({x["stage"] for x in e if x["event"]=="init"}):
                        raise RuntimeError("missing stage trace")
                    if not {1,2}.issubset({x["stage"] for x in e if x["event"]=="get"}):
                        raise RuntimeError("missing a TCP hop")
                if group=="disconnect": time.sleep(.12)
                if index==5: time.sleep(1)
        time.sleep(3)
        headroom()
        request("recovery",1)
        progress("observing",seconds=76)
        # 60 s TTL plus the connector's 10 s sweep and a margin.
        for _ in range(38):
            time.sleep(2)
            alive()
        endpoint(port,"/health")
        result=summarize(rows,lines(events),log.read_text(errors="replace"),which)
        save(out/"measurement.json",result)
    except Exception as exc:
        progress("error",error=repr(exc)[:650])
        raise
    finally:
        if service.poll() is None:
            service.terminate()
            try: service.wait(timeout=52)
            except subprocess.TimeoutExpired:
                service.kill()
                service.wait(timeout=8)
                raise RuntimeError("service shutdown timeout")
    assert result is not None
    result["service_exit"]=service.returncode
    shutdown=log.read_text(errors="replace")
    if service.returncode not in (0,-signal.SIGTERM,143) or "MRv2 connector shutdown exceeded" in shutdown:
        result["passed"]=False
        result["issues"].append("check server shutdown")
    save(out/"result.json",result)
    progress("complete",passed=result["passed"])
    print(json.dumps(result,indent=2))

def selftest(out):
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    from unittest.mock import patch
    notified=threading.Event()
    class Mock(BaseHTTPRequestHandler):
        protocol_version="HTTP/1.1"
        def log_message(self,*a): pass
        def do_POST(self):
            body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert self.path=="/v1/chat/completions" and body["stream"] and body["max_tokens"]==2
            if self.server.mode=="http":
                self.send_error(500)
                return
            self.send_response(200)
            self.send_header("content-type","text/event-stream")
            self.send_header("Connection","close")
            self.end_headers()
            def push(s):
                self.wfile.write(b"data: "+s.encode()+b"\n\n")
                self.wfile.flush()
            def part(mod,content):
                push(json.dumps(dict(id="chatcmpl-unit",modality=mod,choices=[dict(delta=dict(content=content))])))
            if self.server.mode=="error":
                push(json.dumps({"error":"test"}))
                return
            part("text","Hi")
            if self.server.mode=="drop":
                self.connection.settimeout(2)
                if self.connection.recv(1)==b"": notified.set()
                return
            if self.server.mode=="truncated": return
            if "audio" in body["modalities"]: part("audio",base64.b64encode(b"x"*100).decode())
            push("[DONE]")
    with ThreadingHTTPServer(("127.0.0.1",0),Mock) as h:
        t=threading.Thread(target=h.serve_forever,daemon=True)
        t.start()
        for name,mode in [("text","ok"),("speech","ok"),("disconnect","drop"),("recovery","ok")]:
            h.mode=mode
            row=send(h.server_port,name)
            assert row["disconnect"]==(name=="disconnect")
        assert notified.wait(2)
        for mode in ("error","http","truncated"):
            h.mode=mode
            try: send(h.server_port,"speech")
            except ValueError: pass
            else: raise AssertionError(mode)
        h.shutdown()
    for which in ("before","after"):
        ids=["chatcmpl-test-"+str(i) for i in (1,10,11,12)]
        assert find_id(ids[1]+"-1a2b3c4d_0_0@0_1",{ids[0]}) is None
        rows=[dict(id=i,group=g,end=1.) for i,g in zip(ids,GROUPS+("recovery",))]
        events=[dict(stage=i,event="init",can_put=i<2,protocol="tcp",pool="cuda:0",is_cuda=True,registered=True,ttl=60,source=f"/src/{which}/vllm_omni/x") for i in range(3)]
        events+=[dict(event="get",stage=i,key=r+f"_{i-1}_0@{i-1}_{i}") for r in [ids[1],ids[3]] for i in [1,2]]
        rid=ids[2];key=rid+"_0_0@0_1"
        events.extend([dict(event="put",key=key,stage=0,size=123,t=1.),dict(event="release",ids=[rid],stage=0)])
        log=f"Aborted request(s) ['{rid}']\n"
        if which=="before":
            events.append(dict(event="pool",stage=0,pending={key:123},active=[],capacity=4096,free=0,t=5.))
            log+="TTL expired (60.0s): cleaned up stale buffer for "+key+"\n"
        else:
            events.append(dict(event="cleanup",stage=0,count=1,prefix=rid+"_0_",t=1.5))
        events.extend(dict(event="pool",stage=i,pending={},active=[],capacity=4096,free=4096,t=78.) for i in range(2))
        with patch.object(sys.modules[__name__],"COUNT",1):
            result=summarize(rows,events,log,which)
            assert result["passed"],result
            assert not summarize(rows,events,"",which)["passed"]
            assert not summarize(rows,[e for e in events if e["event"]!="get"],log,which)["passed"]
            assert not summarize(rows,[e for e in events if e["event"] not in {"cleanup","pool"}],log,which)["passed"]
            assert not summarize(rows,events,log+"Pool exhausted",which)["passed"]
    print("SELFTEST OK: SSE, EOF on first text, full audio control, HTTP/stream errors, ID boundary, expected positives and negatives")
