"""Orquestador durable CPU-testable para Fase B residente de dos requests."""
from __future__ import annotations
import hashlib,json,os
from pathlib import Path
from typing import Any,Mapping
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntime,DQPilotRuntimeError,atomic_private_json
from research.dq_pilot_generation_transaction_v1 import GenerationTransaction

class ResidentSessionError(RuntimeError):pass
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def atomic_state(path:Path,document:Mapping[str,Any])->None:
 payload=canonical(document)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp")
 with tmp.open("wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
 os.replace(tmp,path);os.chmod(path,0o600)
class ResidentSession:
 def __init__(self,root:Path,*,runtime:DQPilotRuntime,monitor,session_id:str,lease:Mapping[str,Any]):
  self.root=root;self.runtime=runtime;self.monitor=monitor;self.session_id=session_id;self.lease=dict(lease);self.state_path=root/"session-state.json"
 @classmethod
 def prepare(cls,root:Path,*,runtime:DQPilotRuntime,monitor,session_id:str,lease:Mapping[str,Any]):
  if root.exists():raise ResidentSessionError("session root preexistente")
  if lease!={"contract_version":"dq-pilot19-resident-lease-v1","status":"PENDING_OPERATOR_AUTHORIZATION","approved":False,"gpu_authorized":False,"session_id":session_id,"maximum_model_loads":1,"maximum_generate_calls":2,"concurrent_generations":1,"automatic_retries":0,"fallbacks":0,"reusable":False}:raise ResidentSessionError("lease pending incompatible")
  root.mkdir(parents=True,mode=0o700);os.chmod(root,0o700);atomic_private_json(root/"lease.pending.json",lease);state={"contract_version":"dq-pilot19-resident-session-state-v1","session_id":session_id,"status":"READY_CPU_SIMULATION","generation":0,"model_loads":0,"generate_calls":0,"completed":[],"active":None,"uncertain":False,"phase_b_gpu_authorized":False};atomic_state(root/"session-state.json",state);return cls(root,runtime=runtime,monitor=monitor,session_id=session_id,lease=lease)
 @classmethod
 def open(cls,root:Path,*,runtime:DQPilotRuntime,monitor):
  state=json.loads((root/"session-state.json").read_text());lease=json.loads((root/"lease.pending.json").read_text());session=cls(root,runtime=runtime,monitor=monitor,session_id=state["session_id"],lease=lease)
  if state.get("active") is not None or state.get("uncertain"):raise ResidentSessionError("sesión incierta; no repetir inferencia")
  return session
 def state(self):return json.loads(self.state_path.read_text())
 def execute(self,*,request_path:Path,authorization:Mapping[str,Any],identities:Mapping[str,Any],slot:int)->Mapping[str,Any]:
  if slot not in {1,2}:raise ResidentSessionError("slot Fase B inválido")
  state=self.state();request=json.loads(request_path.read_text());request_id=request["request_id"]
  committed=self.root/f"request-{slot}/commit.json"
  if committed.is_file():
   commit=json.loads(committed.read_text());return json.loads((self.root/commit["projection_ref"]).read_text())
  if state["completed"] and self.runtime.load_count == 0:
   raise ResidentSessionError("modelo residente no recuperable tras restart/unload; nueva lease requerida")
  if len(state["completed"])>=2 or slot!=len(state["completed"])+1:raise ResidentSessionError("orden/límite de requests inválido")
  if request.get("session_id")!=self.session_id:raise ResidentSessionError("request de otra sesión")
  if any(row["request_id"]==request_id for row in state["completed"]):raise ResidentSessionError("request duplicado")
  reservation=self.root/f"request-{slot}/authorization.reserved.json"
  if reservation.parent.exists():raise ResidentSessionError("request slot ya reservado")
  reservation.parent.mkdir(parents=True,exist_ok=False);atomic_private_json(reservation,{"contract_version":"dq-pilot19-request-reservation-v1","slot":slot,"request_id":request_id,"request_sha256":sha(request_path),"authorization_sha256":hashlib.sha256(canonical(authorization)+b"\n").hexdigest(),"single_use":True})
  state["active"]={"slot":slot,"request_id":request_id,"stage":"AUTH_RESERVED"};state["generation"]+=1;atomic_state(self.state_path,state)
  operation=self.root/f"request-{slot}/operation"
  try:result=self.runtime.execute(request_path=request_path,authorization=authorization,operation_root=operation,identities=identities)
  except Exception:
   state=self.state();journal_path=operation/"request-journal.json"
   if journal_path.is_file():
    transaction=GenerationTransaction(operation,request_sha256=sha(request_path),request_id=request_id);action=transaction.resume_action();state["active"]["stage"]=transaction.journal()["state"]
    if action=="RETURN_TERMINAL":
     terminal=json.loads((operation/"terminal-commit.json").read_text());rejection={"contract_version":"dq-pilot19-resident-request-rejection-commit-v1","slot":slot,"request_id":request_id,"request_sha256":sha(request_path),"terminal_commit_sha256":sha(operation/"terminal-commit.json"),"terminal_status":terminal["status"],"host_decision_sha256":sha(operation/"host-decision.json")};atomic_private_json(self.root/f"request-{slot}/rejection-commit.json",rejection);state["completed"].append({"slot":slot,"request_id":request_id,"rejection_commit_sha256":sha(self.root/f"request-{slot}/rejection-commit.json"),"status":terminal["status"]});state["active"]=None;state["uncertain"]=False;state["model_loads"]=self.runtime.load_count;state["generate_calls"]=self.runtime.generate_count;state["status"]="HOST_REJECTED_TERMINAL"
    elif action in {"RESUME_VALIDATION","RESUME_PUBLICATION","RESUME_TERMINAL_COMMIT"}:
     state["status"]="RECOVERY_REQUIRED_NO_GENERATE";state["uncertain"]=False
    else:
     state["status"]="FAILED_UNCERTAIN_NO_RETRY";state["uncertain"]=True
   else:
    state["status"]="FAILED";state["uncertain"]=True;state["active"]["stage"]="FAILED_BEFORE_TRANSACTION"
   atomic_state(self.state_path,state);raise
  projection_path=operation/"generation-projection.json";commit={"contract_version":"dq-pilot19-resident-request-commit-v1","slot":slot,"request_id":request_id,"request_sha256":sha(request_path),"projection_ref":str(projection_path.relative_to(self.root)),"projection_sha256":sha(projection_path),"authorization_reservation_sha256":sha(reservation)};atomic_private_json(committed,commit)
  state=self.state();state["completed"].append({"slot":slot,"request_id":request_id,"commit_sha256":sha(committed)});state["active"]=None;state["model_loads"]=self.runtime.load_count;state["generate_calls"]=self.runtime.generate_count;state["status"]="AWAITING_SECOND_REQUEST" if slot==1 else "REQUESTS_COMPLETED_AWAITING_RELEASE";atomic_state(self.state_path,state);return result
 def close(self)->Mapping[str,Any]:
  state=self.state()
  if len(state["completed"])!=2 or state["active"] is not None:raise ResidentSessionError("sesión no lista para release")
  release=dict(self.runtime.close());atomic_private_json(self.root/"release.json",release);self.monitor.emit("POSTFLIGHT",{"completed_requests":2});summary=self.monitor.finish();state=self.state();state["status"]="COMPLETED" if summary["status"]=="MONITOR_PASS" and self.runtime.state=="CLOSED" else "FAILED";state["release_sha256"]=sha(self.root/"release.json");state["monitor_summary_sha256"]=sha(self.monitor.root/"summary.json");atomic_state(self.state_path,state);return {"release":release,"monitor":summary,"state":state}
