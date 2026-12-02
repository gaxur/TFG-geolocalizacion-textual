"""IPC JSONL estándar-library entre worker GPU residente y supervisor CPU."""
from __future__ import annotations
import json,os,time
from typing import Any,Mapping
class ResidentIPCError(ValueError):pass
class StatusPublisher:
 def __init__(self,fd:int,*,session_id:str):self.fd=fd;self.session_id=session_id;self.sequence=0
 def publish(self,kind:str,*,stage:str,slot:int|None=None,request_id:str|None=None,detail:Mapping[str,Any]|None=None)->None:
  self.sequence+=1;doc={"schema_version":"1.0","contract_version":"dq-pilot20-resident-ipc-v1","session_id":self.session_id,"sequence":self.sequence,"monotonic_ns":time.monotonic_ns(),"kind":kind,"stage":stage,"slot":slot,"request_id":request_id,"detail":dict(detail or {})};raw=json.dumps(doc,sort_keys=True,separators=(",",":"),allow_nan=False).encode()+b"\n"
  if len(raw)>65536:raise ResidentIPCError("mensaje IPC demasiado grande")
  os.write(self.fd,raw)
def validate_message(document:Mapping[str,Any],*,session_id:str,expected_sequence:int)->dict[str,Any]:
 required={"schema_version","contract_version","session_id","sequence","monotonic_ns","kind","stage","slot","request_id","detail"}
 if set(document)!=required or document.get("schema_version")!="1.0" or document.get("contract_version")!="dq-pilot20-resident-ipc-v1" or document.get("session_id")!=session_id or document.get("sequence")!=expected_sequence or type(document.get("monotonic_ns")) is not int or document.get("kind") not in {"STAGE","CUDA_SNAPSHOT","RELEASED","WORKER_EXITING"} or not isinstance(document.get("detail"),Mapping):raise ResidentIPCError("mensaje IPC incompatible")
 return dict(document)
