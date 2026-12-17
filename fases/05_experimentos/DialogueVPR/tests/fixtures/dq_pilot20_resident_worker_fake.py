#!/usr/bin/env python3
import json,os,sys,time
session=sys.argv[1];mode=sys.argv[2];fd=int(os.environ["DQ_PILOT_STATUS_FD"]);sequence=0
def send(kind,stage,slot=None,detail=None):
 global sequence;sequence+=1;os.write(fd,(json.dumps({"schema_version":"1.0","contract_version":"dq-pilot20-resident-ipc-v1","session_id":session,"sequence":sequence,"monotonic_ns":time.monotonic_ns(),"kind":kind,"stage":stage,"slot":slot,"request_id":f"r{slot}" if slot else None,"detail":detail or {}},sort_keys=True,separators=(",",":"))+"\n").encode())
send("STAGE","PRELOAD");send("STAGE","MODEL_LOADING")
if mode=="load-timeout":time.sleep(5)
send("STAGE","MODEL_READY");send("CUDA_SNAPSHOT","MODEL_READY",detail={"cuda_allocated_bytes":100,"cuda_reserved_bytes":200,"cuda_peak_allocated_bytes":100,"cuda_peak_reserved_bytes":200})
for slot in (1,2):
 send("STAGE","PROCESSING",slot);send("STAGE","GENERATING",slot)
 if mode==f"generate-{slot}-timeout":time.sleep(5)
 if mode=="fail-generation" and slot==1:raise SystemExit(3)
 send("STAGE","IDLE",slot)
send("STAGE","RELEASING");send("RELEASED","RELEASING",detail={"cuda_allocated_after_release_bytes":0,"cuda_reserved_after_release_bytes":0});send("WORKER_EXITING","RELEASING",detail={"model_loads":1,"generate_calls":2})
