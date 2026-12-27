"""Test-only observation in this experiment's Python processes. No writes to target source."""
import os
if os.environ.get("MC13079_LOG") and os.environ.get("WHICH") in ("before","after"):
    import functools
    import importlib.machinery as machinery
    import json
    import sys
    import threading
    import time

    engine="vllm_omni.distributed.omni_connectors.connectors.mooncake_transfer_engine_connector"
    plane="vllm_omni.worker.omni_data_plane"
    def emit(event,stage,**kw):
        try:
            data=dict(t=time.monotonic(),pid=os.getpid(),stage=stage,event=event,**kw)
            fd=os.open(os.environ["MC13079_LOG"],os.O_APPEND|os.O_CREAT|os.O_WRONLY,0o600)
            try:
                os.write(fd,(json.dumps(data,separators=(",",":"))+"\n").encode())
            finally: os.close(fd)
        except Exception as exc:
            print("MC13079_OBSERVER_ERROR",repr(exc),file=sys.stderr,flush=True)

    def snapshot(c):
        # No changes to the allocator or transfer state. Never wait on a busy lock.
        if not c._local_buffers_lock.acquire(False):
            return
        try:
            if not c.allocator.lock.acquire(False):
                return
            try:
                free=sum(n for _,n in c.allocator.free_blocks)
                pending={k:sum(item[1]) for k,item in c._local_buffers.items()}
                active=list(c._in_flight_buffers)
            finally: c.allocator.lock.release()
        finally: c._local_buffers_lock.release()
        emit("pool",c.stage_id,free=free,capacity=c.pool_size,pending=pending,active=active)

    def poll(c):
        try:
            while not c._closed:
                snapshot(c)
                time.sleep(.5)
        except Exception as exc:
            emit("error",c.stage_id,error=repr(exc))

    def trace(cls,name,kind):
        original=getattr(cls,name)
        @functools.wraps(original)
        def wrapped(self,*args,**kw):
            result=original(self,*args,**kw)
            try:
                if kind=="init":
                    emit("init",self.stage_id,can_put=self.can_put,port=self.zmq_port,peer=self.sender_zmq_port,
                         protocol=self.protocol,pool=str(self.pool.device),cap=self.pool_size,is_cuda=bool(self.pool.is_cuda),visible=os.environ.get("CUDA_VISIBLE_DEVICES"),registered=self.pool.data_ptr()==self.base_ptr,
                         source=sys.modules[engine].__file__,ttl=self.buffer_ttl_seconds)
                    if self.can_put:
                        threading.Thread(target=poll,args=(self,),daemon=True,name="lab-pool-observer").start()
                elif kind=="release":
                    emit(kind,self._stage_id,ids=list(args[0] if args else kw["request_ids"]),count=result)
                elif kind=="cleanup":
                    if result: emit(kind,self.stage_id,prefix=(args[0] if args else kw["key_prefix"]),count=result)
                elif kind=="put" or (kind=="get" and result is not None):
                    def item(pos,key): return args[pos] if len(args)>pos else kw[key]
                    k=self._make_key(item(2,kind+"_key"),item(0,"from_stage"),item(1,"to_stage"))
                    emit(kind,self.stage_id,key=k,size=int(result[1]),ok=bool(result[0]) if kind=="put" else True)
            except Exception as exc:
                emit("error",getattr(self,"stage_id",-1),error=repr(exc))
            return result
        setattr(cls,name,wrapped)

    class WatchedLoader(machinery.SourceFileLoader):
        def exec_module(self,mod):
            super().exec_module(mod)
            if not os.path.realpath(mod.__file__).startswith(os.environ["SRC"]+os.sep):
                raise RuntimeError("Unexpected vLLM-Omni source")
            if mod.__name__==engine:
                cls=mod.MooncakeTransferEngineConnector
                for name,kind in [("__init__","init"),("put","put"),("get","get"),("cleanup_prefix","cleanup")]:
                    if callable(getattr(cls,name,None)): trace(cls,name,kind)
            else:
                trace(mod.OmniRunnerDataPlane,"release_shm_resources","release")

    class LabImport:
        @staticmethod
        def find_spec(fullname,path=None,target=None):
            if fullname not in (engine,plane): return None
            spec=machinery.PathFinder.find_spec(fullname,path)
            if spec is not None and isinstance(spec.loader,machinery.SourceFileLoader):
                spec.loader=WatchedLoader(fullname,spec.origin)
            return spec
    sys.meta_path.insert(0,LabImport)
