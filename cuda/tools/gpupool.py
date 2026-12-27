"""Synthetic GPU-resident sender and receiver on separate 3090s. Private TCP only."""
import importlib.metadata as md
import json
import multiprocessing as mp
import os
from pathlib import Path
import socket
import sys
import time
from types import SimpleNamespace as NS

OUT=Path(os.environ["OUT"])
PART=os.environ["WHICH"]
SIZE=16<<20
CAP=SIZE+2*4096
ADDR="127.0.0.1"
BASE=dict(host=ADDR,protocol="tcp",memory_pool_device="cuda:0",memory_pool_size=CAP,buffer_ttl_seconds=60)
def record(phase,**values):
    row=dict(phase=phase,part=PART,**values)
    path=OUT/"phase.json"
    tmp=path.with_suffix(".new")
    tmp.write_text(json.dumps(row)+"\n")
    tmp.replace(path)
    print("PROBE",json.dumps(row),flush=True)

def stack(index):
    assert os.environ["CUDA_VISIBLE_DEVICES"]==str(index)
    assert [n for _,n in socket.if_nameindex()]==["lo"]
    import torch
    import mooncake.engine
    from vllm_omni.distributed.omni_connectors.connectors import mooncake_transfer_engine_connector as mc
    from vllm_omni.worker import omni_data_plane as dp
    assert md.version("mooncake-transfer-engine-cuda13")=="0.3.14"
    assert Path(mooncake.engine.__file__).is_relative_to(sys.prefix)
    assert all(Path(m.__file__).is_relative_to(os.environ["SRC"]) for m in (mc,dp))
    assert mc.TransferEngine is mooncake.engine.TransferEngine
    assert torch.cuda.device_count()==1 and "3090" in torch.cuda.get_device_name(0)
    torch.set_num_threads(1)
    torch.cuda.set_device(0)
    return torch,mc.MooncakeTransferEngineConnector,dp.OmniRunnerDataPlane

def capacity(c):
    with c.allocator.lock: return sum(n for _,n in c.allocator.free_blocks)

def check(c,cap,stage):
    assert c.pool.is_cuda and str(c.pool.device)=="cuda:0" and c.pool.numel()==cap
    assert c.protocol=="tcp" and c.base_ptr==c.pool.data_ptr() and c.base_ptr
    assert c.can_put==(stage==0) and capacity(c)==cap
    return dict(physical_gpu=stage,capacity=cap,cuda=True,registered=True,protocol=c.protocol)

def received():
    rows=Path("/proc/net/dev").read_text().splitlines()
    return int(next(s for s in rows if "lo:" in s).split(":")[1].split()[0])

def pattern(torch,seed,count):
    # Generate expected bytes independently in the two processes.
    return torch.randint(0,256,(count,),dtype=torch.uint8,generator=torch.Generator().manual_seed(seed))

def receiver(pipe):
    torch,MC,_=stack(1)
    c=MC(dict(BASE,role="receiver",stage_id=1))
    try:
        pipe.send(check(c,CAP,1))
        while True:
            msg=pipe.recv()
            if msg is None: break
            key,meta,seed,count,serialized=msg
            res=c.get("0","1",key,metadata=meta)
            assert res is not None,key
            obj,n=res
            assert n==meta["data_size"]
            expected=pattern(torch,seed,count)
            if serialized:
                assert obj["tag"]==key and torch.equal(obj["hidden_states"].cpu(),expected)
            else:
                try:
                    assert obj.tensor.is_cuda and torch.equal(obj.tensor.cpu(),expected)
                finally: obj.release()
            torch.cuda.synchronize()
            assert capacity(c)==CAP
            pipe.send((key,n,capacity(c)))
    finally:
        c.close()
        pipe.close()

def plane(DP,MC,size):
    cfg=dict(BASE,role="sender",zmq_port=(42185 if size==4096 else 42186),memory_pool_size=size)
    m=NS(stage_id=0,async_chunk=False,model_stage="thinker",worker_type="ar",
         custom_process_next_stage_input_func="vllm_omni.model_executor.stage_input_processors.qwen2_5_omni.thinker2talker_full_payload",
         stage_connector_config={"name":MC.__name__,"extra":cfg})
    return DP(NS(model_config=m),m)

def payload(torch,key,seed,n,serialized):
    expected=pattern(torch,seed,n)
    if serialized: return {"hidden_states":expected,"tag":key}
    return expected.cuda()

def read(pipe,key,meta,seed,n,serialized=False):
    before=received()
    pipe.send((key,meta,seed,n,serialized))
    assert pipe.poll(50) and pipe.recv()==(key,meta["data_size"],CAP)
    total=received()-before
    assert total>=meta["data_size"]
    return total

def single(stack0,pipe):
    torch,MC,DP=stack0
    p=plane(DP,MC,4096)
    try:
        c=p._omni_connector
        init=check(c,4096,0)
        record("published pool ready",**init)
        for serial in (False,True):
            key="control"+str(int(serial))+"_0_0"
            ok,n,meta=c.put("0","1",key,payload(torch,key,42,2048,serial))
            assert ok and meta['is_fast_path']!=serial
            total=read(pipe,key,meta,42,2048,serial)
            assert capacity(c)==4096
            record("payload checked",serialized=serial,wire_payload=n,loopback_rx=total)
        a=payload(torch,"A",17,128,False)
        b=payload(torch,"B",18,128,False)
        assert c.put("0","1","A_0_0",a)[0] and capacity(c)==0
        start=time.monotonic()
        released=p.release_shm_resources(["A"])
        free=capacity(c)
        assert p.release_shm_resources(["A"])==0
        assert (released,free)==((1,4096) if PART=="after" else (0,0))
        assert time.monotonic()-start<60
        ok,n,meta=c.put("0","1","B_0_0",b)
        first=ok
        if PART=="before":
            assert not ok and capacity(c)==0
            c.cleanup("A_0_0","0","1")
            assert capacity(c)==4096
            ok,n,meta=c.put("0","1","B_0_0",b)
        assert ok and n==128
        read(pipe,"B_0_0",meta,18,128)
        assert capacity(c)==4096
        row=dict(sender=init,reclaimed=released,free_after_release=free,first_followup_ok=first,
                 retry_after_explicit_cleanup=PART=="before",final_free=capacity(c),bytes_checked=128,
                 serialized_and_raw_ok=True)
        record("unread and reuse checked",**row)
        return row
    finally: p.close()

def race(stack0,pipe):
    torch,MC,DP=stack0
    p=plane(DP,MC,CAP)
    scans=[]
    try:
        c=p._omni_connector
        check(c,CAP,0)
        for i in range(6):
            rid=f"act{i}"
            key=f"{rid}_0_0"
            nk=f"other{i}_0_0"
            full_key=key+"@0_1"
            ok,n,meta=c.put("0","1",key,payload(torch,key,100+i,SIZE,False))
            assert ok and n==SIZE
            assert c.put("0","1",rid+"_0_1",payload(torch,"",9,128,False))[0]
            ok,m,neighbor=c.put("0","1",nk,payload(torch,nk,800+i,128,False))
            assert ok and m==128 and capacity(c)==0
            reuse=torch.full((4096,),77,dtype=torch.uint8,device="cuda:0")
            base=received()
            pipe.send((key,meta,100+i,SIZE,False))
            deadline=time.monotonic()+8
            while time.monotonic()<deadline:
                rx=received()-base
                if rx>=65536: break
                time.sleep(.0001)
            assert rx>=65536
            with c._local_buffers_lock:
                started=full_key in c._in_flight_buffers
            count=p.release_shm_resources([rid])
            with c._local_buffers_lock:
                active=full_key in c._in_flight_buffers
                avail=capacity(c)
                assert nk+"@0_1" in c._local_buffers and rid+"_0_1@0_1" not in c._local_buffers
                if active: assert avail==4096 and started and full_key in c._local_buffers
            rx2=received()-base
            assert count==1 and p.release_shm_resources([rid])==0
            assert c.put("0","1","reuse_0_0",reuse)[0]
            assert pipe.poll(40) and pipe.recv()==(key,SIZE,CAP)
            assert p.release_shm_resources(["reuse"])==1 and capacity(c)==CAP-4096
            read(pipe,nk,neighbor,800+i,128)
            torch.cuda.synchronize()
            assert capacity(c)==CAP and not c._local_buffers and not c._in_flight_buffers and not c._unread_chunks
            row=dict(run=i+1,confirmed=started and active and 65536<=rx<=rx2<SIZE,rx_start=rx,rx_end=rx2,
                     reclaimed=count,free_during=avail,active_bytes=SIZE,other_bytes=128,final_free=capacity(c))
            scans.append(row)
            record("transfer overlap",**row)
            if sum(r["confirmed"] for r in scans)==3: break
    finally: p.close()
    return scans

def main():
    assert os.getpid()==1 and os.environ["CUDA_VISIBLE_DEVICES"]=="0,1"
    record("initialize GPU workers")
    ctx=mp.get_context("spawn")
    client,server=ctx.Pipe()
    os.environ["CUDA_VISIBLE_DEVICES"]="1"
    child=ctx.Process(target=receiver,args=(server,))
    child.start()
    server.close()
    os.environ["CUDA_VISIBLE_DEVICES"]="0"
    try:
        s=stack(0)
        assert client.poll(95)
        receiver_init=client.recv()
        single_result=single(s,client)
        attempts=race(s,client) if PART=="after" else []
        client.send(None)
        child.join(20)
        assert child.exitcode==0
    finally:
        if child.is_alive():
            child.terminate()
            child.join(5)
        client.close()
    confirmed=sum(t["confirmed"] for t in attempts)
    events=[json.loads(row) for row in (OUT/"events.jsonl").read_text().splitlines()]
    assert all(r["is_cuda"] and r["registered"] and r["visible"]==str(r["stage"]) for r in events if r["event"]=="init")
    assert {r["stage"] for r in events if r["event"]=="init"}=={0,1}
    assert not [r for r in events if r["event"]=="error"]
    result=dict(which=PART,receiver=receiver_init,single=single_result,race=attempts,confirmed_overlaps=confirmed,
                passed=PART=="before" or confirmed>=3)
    (OUT/"result.json").write_text(json.dumps(result,indent=2)+"\n")
    record("complete",passed=result["passed"],overlaps=confirmed)
if __name__=="__main__": main()
