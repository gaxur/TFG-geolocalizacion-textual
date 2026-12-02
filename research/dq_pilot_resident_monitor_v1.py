"""Monitor externo CPU-only para sesiones residentes DQ-Pilot."""
from __future__ import annotations
import json,os,time,threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any,Callable,Mapping,Protocol

STAGES=("PRELOAD","MODEL_LOADING","MODEL_READY","PROCESSING","GENERATING","IDLE","RELEASING","POSTFLIGHT")
TRANSITIONS={None:{"PRELOAD"},"PRELOAD":{"MODEL_LOADING","POSTFLIGHT"},"MODEL_LOADING":{"MODEL_READY","RELEASING"},"MODEL_READY":{"PROCESSING","GENERATING","IDLE","RELEASING"},"PROCESSING":{"GENERATING","IDLE","RELEASING"},"GENERATING":{"PROCESSING","IDLE","RELEASING"},"IDLE":{"PROCESSING","GENERATING","RELEASING"},"RELEASING":{"POSTFLIGHT"},"POSTFLIGHT":set()}
class ResidentMonitorError(RuntimeError):pass
class SampleProvider(Protocol):
 def sample(self,*,target_pid:int|None,stage:str|None)->Mapping[str,Any]:...
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def append_jsonl(path:Path,document:Mapping[str,Any])->None:
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open("ab") as stream:stream.write(canonical(document)+b"\n");stream.flush();os.fsync(stream.fileno())
def atomic(path:Path,document:Mapping[str,Any])->None:
 payload=canonical(document)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
@dataclass(frozen=True)
class MonitorPolicy:
 interval_seconds:float=1.0
 minimum_available_bytes:int=40*1024**3
 maximum_psi_avg10:float=0.10
 maximum_owned_rss_bytes:int=32*1024**3
 fail_on_swap_io:bool=True
 fail_on_direct_reclaim:bool=True
 fail_on_oom:bool=True
 required_stages:tuple[str,...]=STAGES
 def __post_init__(self):
  if self.interval_seconds<=0 or self.minimum_available_bytes<1 or self.maximum_owned_rss_bytes<1:raise ValueError("política monitor inválida")
class ProcSampleProvider:
 """Lee /proc; no importa ni consulta CUDA."""
 def sample(self,*,target_pid:int|None,stage:str|None)->Mapping[str,Any]:
  mem={line.split(":",1)[0]:int(line.split(":",1)[1].strip().split()[0])*1024 for line in Path("/proc/meminfo").read_text().splitlines()};wanted={"pswpin","pswpout","pgmajfault","pgscan_direct","pgsteal_direct","oom_kill"};vm={k:int(v) for k,v in (line.split() for line in Path("/proc/vmstat").read_text().splitlines()) if k in wanted};psi={}
  for line in Path("/proc/pressure/memory").read_text().splitlines():parts=line.split();psi[parts[0]]=float(dict(x.split("=",1) for x in parts[1:])["avg10"])
  rss=swap=0;alive=False
  if target_pid is not None and Path(f"/proc/{target_pid}/status").is_file():
   values={line.split(":",1)[0]:line.split(":",1)[1].strip() for line in Path(f"/proc/{target_pid}/status").read_text().splitlines() if ":" in line};rss=int(values.get("VmRSS","0 kB").split()[0])*1024;swap=int(values.get("VmSwap","0 kB").split()[0])*1024;alive=True
  return {"target_alive":alive,"process_rss_bytes":rss,"process_swap_bytes":swap,"host_available_bytes":mem["MemAvailable"],"swap_used_bytes":mem["SwapTotal"]-mem["SwapFree"],"memory_psi_avg10":max(psi.values()),"vmstat":vm,"stage":stage}
class ResidentMonitor:
 def __init__(self,root:Path,*,run_id:str,provider:SampleProvider,policy:MonitorPolicy=MonitorPolicy(),clock:Callable[[],float]=time.monotonic,wall_clock:Callable[[],float]=time.time,sleep:Callable[[float],None]=time.sleep):
  self.root=root;self.run_id=run_id;self.provider=provider;self.policy=policy;self.clock=clock;self.wall_clock=wall_clock;self.sleep=sleep;self.stage=None;self.stage_sequence=0;self.sample_sequence=0;self.target_pid=None;self.failed_reason=None;self._stop=threading.Event();self._thread=None;self.samples=[];self.events=[];self.cuda=[];self._lock=threading.Lock();self._sample_lock=threading.Lock()
 @property
 def failed(self):return self.failed_reason is not None
 def register_target(self,pid:int)->None:
  if type(pid)is not int or pid<1:raise ResidentMonitorError("PID inválido")
  self.target_pid=pid
 def start(self)->None:
  if self.root.exists():raise ResidentMonitorError("monitor root preexistente")
  self.root.mkdir(parents=True,mode=0o700);os.chmod(self.root,0o700);atomic(self.root/"policy.json",{"contract_version":"dq-pilot19-monitor-policy-v1",**self.policy.__dict__});self._thread=threading.Thread(target=self._loop,daemon=True);self._thread.start()
 def emit(self,stage:str,detail:Mapping[str,Any]|None=None)->None:
  with self._lock:
   if self.failed:raise ResidentMonitorError("monitor fallido")
   if stage not in STAGES or stage not in TRANSITIONS[self.stage]:self.failed_reason="STATUS_PROTOCOL_VIOLATION";raise ResidentMonitorError(f"transición inválida {self.stage}->{stage}")
   self.stage_sequence+=1;event={"schema_version":"1.0","contract_version":"dq-pilot19-monitor-stage-v1","run_id":self.run_id,"sequence":self.stage_sequence,"monotonic_ns":int(self.clock()*1e9),"wall_time_s":self.wall_clock(),"stage":stage,"detail":dict(detail or {})};append_jsonl(self.root/"stage-events.jsonl",event);self.events.append(event);self.stage=stage
   self.sample_once()
   if self.failed:raise ResidentMonitorError(self.failed_reason)
 def cuda_snapshot(self,snapshot:Mapping[str,Any])->None:
  allowed={"allocated_bytes","reserved_bytes","max_allocated_bytes","max_reserved_bytes"}
  if set(snapshot)!=allowed or any(value is not None and (type(value)is not int or value<0) for value in snapshot.values()):raise ResidentMonitorError("snapshot CUDA inválido")
  row={"contract_version":"dq-pilot19-cuda-snapshot-v1","sequence":len(self.cuda)+1,"stage":self.stage,"monotonic_ns":int(self.clock()*1e9),**dict(snapshot)};append_jsonl(self.root/"cuda-snapshots.jsonl",row);self.cuda.append(row)
 def _loop(self)->None:
  while not self._stop.is_set():
   try:self.sample_once()
   except Exception:self.failed_reason="MONITOR_INTEGRITY_FAILURE";self._stop.set();return
   self._stop.wait(self.policy.interval_seconds)
 def sample_once(self)->Mapping[str,Any]:
  with self._sample_lock:
   row=dict(self.provider.sample(target_pid=self.target_pid,stage=self.stage));self.sample_sequence+=1;row.update({"schema_version":"1.0","contract_version":"dq-pilot19-resource-sample-v1","sequence":self.sample_sequence,"monotonic_ns":int(self.clock()*1e9),"wall_time_s":self.wall_clock(),"stage":self.stage});append_jsonl(self.root/"resource-samples.jsonl",row);self.samples.append(row)
   required={"target_alive","process_rss_bytes","process_swap_bytes","host_available_bytes","swap_used_bytes","memory_psi_avg10","vmstat","stage"}
   if not required<=set(row) or not {"pswpin","pswpout","pgmajfault","pgscan_direct","pgsteal_direct","oom_kill"}<=set(row.get("vmstat",{})):
    self.failed_reason="MONITORING_NOT_VERIFIED";append_jsonl(self.root/"monitor-events.jsonl",{"contract_version":"dq-pilot19-monitor-event-v1","reason":self.failed_reason,"sample_sequence":self.sample_sequence,"stage":self.stage});self._stop.set();return row
   reasons=[]
   if row.get("host_available_bytes",0)<self.policy.minimum_available_bytes:reasons.append("MEMORY_FLOOR_BREACH")
   if row.get("memory_psi_avg10",999)>=self.policy.maximum_psi_avg10:reasons.append("MEMORY_PRESSURE")
   if row.get("process_rss_bytes",0)>self.policy.maximum_owned_rss_bytes:reasons.append("OWNED_RSS_CAP_BREACH")
   if len(self.samples)>1:
    prior=self.samples[-2].get("vmstat",{});current=row.get("vmstat",{});delta={key:current.get(key,0)-prior.get(key,0) for key in current}
    if self.policy.fail_on_swap_io and (delta.get("pswpin",0) or delta.get("pswpout",0)):reasons.append("ACTIVE_SWAP_IO")
    if self.policy.fail_on_direct_reclaim and (delta.get("pgscan_direct",0) or delta.get("pgsteal_direct",0)):reasons.append("DIRECT_RECLAIM")
    if self.policy.fail_on_oom and delta.get("oom_kill",0):reasons.append("OOM_ACTIVITY")
   if reasons and self.failed_reason is None:self.failed_reason=reasons[0];append_jsonl(self.root/"monitor-events.jsonl",{"contract_version":"dq-pilot19-monitor-event-v1","reason":self.failed_reason,"sample_sequence":self.sample_sequence,"stage":self.stage});self._stop.set()
   return row
 def finish(self)->Mapping[str,Any]:
  self._stop.set()
  if self._thread:self._thread.join(timeout=max(1,self.policy.interval_seconds*2))
  observed={event["stage"] for event in self.events};missing=[stage for stage in self.policy.required_stages if stage not in observed];status="MONITOR_PASS" if not self.failed and not missing and self.stage=="POSTFLIGHT" else "MONITOR_FAIL"
  summary={"schema_version":"1.0","contract_version":"dq-pilot19-monitor-summary-v1","status":status,"failure_reason":self.failed_reason,"observed_stages":[event["stage"] for event in self.events],"missing_stages":missing,"sample_count":len(self.samples),"cuda_snapshot_count":len(self.cuda),"torch_imported_by_monitor":False,"growth":classify_growth(self.samples)};atomic(self.root/"summary.json",summary);return summary
def classify_growth(samples:list[Mapping[str,Any]])->dict[str,Any]:
 if len(samples)<2:return {"classification":"INCONCLUSIVE"}
 preload=[row for row in samples if row.get("stage")=="PRELOAD"];active=[row for row in samples if row.get("stage") in {"PROCESSING","GENERATING"}];post=[row for row in samples if row.get("stage")=="POSTFLIGHT"]
 if not preload or not post:return {"classification":"INCONCLUSIVE"}
 baseline=preload[-1].get("process_rss_bytes",0);peak=max((row.get("process_rss_bytes",0) for row in active),default=baseline);residual=post[-1].get("process_rss_bytes",0);classification="RELEASED_TO_BASELINE" if not post[-1].get("target_alive",False) and residual==0 else "RESIDUAL_PROCESS" if post[-1].get("target_alive",False) else "RESIDUAL_STABLE"
 return {"classification":classification,"baseline_rss_bytes":baseline,"active_peak_rss_bytes":peak,"active_growth_bytes":peak-baseline,"postflight_rss_bytes":residual,"residual_growth_bytes":residual-baseline,"host_residual_loss_bytes":preload[-1].get("host_available_bytes",0)-post[-1].get("host_available_bytes",0)}

class RuntimeMonitorSink:
 """Publica etapas y snapshots CUDA desde el backend ya cargado; el monitor sigue CPU-only."""
 def __init__(self,monitor:ResidentMonitor,snapshot_provider=None):self.monitor=monitor;self.snapshot_provider=snapshot_provider
 def emit(self,stage:str,detail:Mapping[str,Any])->None:
  self.monitor.emit(stage,detail)
  if self.snapshot_provider is not None and stage in {"MODEL_READY","GENERATING","IDLE","RELEASING"}:
   snapshot=dict(self.snapshot_provider())
   self.monitor.cuda_snapshot({"allocated_bytes":snapshot.get("cuda_allocated_bytes"),"reserved_bytes":snapshot.get("cuda_reserved_bytes"),"max_allocated_bytes":snapshot.get("cuda_peak_allocated_bytes"),"max_reserved_bytes":snapshot.get("cuda_peak_reserved_bytes")})
