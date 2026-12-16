import hashlib,json,threading,time
from pathlib import Path
import pytest
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntime,DQPilotRuntimeError,GENERATION,RuntimePolicy
from research.dq_pilot_iterative_controller_v1 import canonical
from research.dq_pilot_resident_monitor_v1 import MonitorPolicy,ResidentMonitor,ResidentMonitorError,RuntimeMonitorSink,classify_growth
from importlib import import_module

dq_pilot_resident_session_v1 = import_module("fases.05_experimentos.DialogueVPR.research.dq_pilot_resident_session_v1")
ResidentSession = dq_pilot_resident_session_v1.ResidentSession
ResidentSessionError = dq_pilot_resident_session_v1.ResidentSessionError
from research.dq_pilot_zero_shot_v1 import build_native_messages

ROOT=Path(__file__).resolve().parents[1];SCHEMA=json.loads((ROOT/"schemas/dq_pilot_host_outcome_v1.schema.json").read_text())
def request(root,*,session_id,round_index,prefix):
 root.mkdir();media=root/"media";media.mkdir();images=[]
 for index in range(1,5):
  path=media/f"I{index}.jpg";path.write_bytes(f"{prefix}-image-{index}".encode());images.append({"candidate_ref":f"C{index}","image_ref":f"I{index}","logical_path":f"media/I{index}.jpg","sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"size_bytes":path.stat().st_size})
 native=build_native_messages(image_refs=["I1","I2","I3","I4"],dialogue_history=f"Witness: Technical panel {prefix}.",seed=42);history=f"Witness: Technical panel {prefix}.";doc={"schema_version":"1.0","contract_version":"dq-pilot13-native-round-request-v1","session_id":session_id,"query_id":f"TECH-{prefix}","round_index":round_index,"source_ranking_sha256":hashlib.sha256(f"ranking-{prefix}".encode()).hexdigest(),"source_panel_sha256":hashlib.sha256(f"panel-{prefix}".encode()).hexdigest(),"history":{"native_text":history,"sha256":hashlib.sha256(history.encode()).hexdigest(),"turn_count":0,"prior_questions":[]},"images":images,"native_messages":native["messages"],"native_prompt_identity":{key:native[key] for key in ("instruction_index","instruction_sha256","system_prompt_sha256","seed")},"generation":GENERATION,"constraints":{"ground_truth_used":False,"coordinates_sent":False,"ranks_sent":False,"scores_sent":False,"answerer_used":False,"cmpl_used":False,"question_templates_used":False,"translation_performed":False}};doc["request_id"]="dq-pilot13-round-request-sha256-"+hashlib.sha256(canonical(doc)).hexdigest();path=root/"request.json";path.write_bytes(canonical(doc)+b"\n");return path,doc
def identities(doc,tag):return {"runtime_sha256":"1"*64,"runtime_implementation_sha256":"2"*64,"checkpoint_manifest_sha256":"3"*64,"worker_sha256":"4"*64,"execution_supervisor_sha256":"5"*64,"panel_artifact_sha256":doc["source_panel_sha256"],"ranking_artifact_sha256":doc["source_ranking_sha256"],"configuration_sha256":"6"*64,"preflight_sha256":"7"*64}
def authorization(path,doc,operation):return {"schema_version":"1.0","contract_version":"dq-pilot14-generation-authorization-v1","status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True,"request_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),**identities(doc,doc["query_id"]),"source_panel_sha256":doc["source_panel_sha256"],"source_ranking_sha256":doc["source_ranking_sha256"],"output_root":str(operation),"mode":"resident","maximum_model_loads":1,"maximum_generate_calls":1,"queries":1,"images":4,"generation":GENERATION,"network_permitted":False,"downloads_permitted":False,"training_permitted":False,"ground_truth_permitted":False,"retain_private_output":True,"automatic_retries":0,"fallbacks":0,"authorization_consumed":False,"one_shot":True,"reusable":False}
class Provider:
 def __init__(self,rows=None):self.rows=list(rows or []);self.calls=0
 def sample(self,*,target_pid,stage):
  self.calls+=1
  base={"target_alive":stage not in {None,"POSTFLIGHT"},"process_rss_bytes":100+self.calls*10,"process_swap_bytes":0,"host_available_bytes":80*1024**3,"swap_used_bytes":17_000_000_000,"memory_psi_avg10":0.0,"vmstat":{"pswpin":0,"pswpout":0,"pgmajfault":self.calls,"pgscan_direct":0,"pgsteal_direct":0,"oom_kill":0},"stage":stage}
  return {**base,**(self.rows.pop(0) if self.rows else {})}
class Probe:
 def snapshot(self):return {"host_available_bytes":80*1024**3,"host_available_spread_bytes":0,"memory_psi_avg10":0.0,"swap_used_bytes":17_000_000_000,"foreign_cuda_processes":[],"ollama_models":[],"blocking_vmstat_deltas":{},"diagnostic_pgmajfault_delta":0,"disk_free_bytes":6*1024**3}
class Backend:
 identity={"backend":"fake-resident"}
 def __init__(self,*,block=None,residual=0):self.loads=0;self.generates=0;self.releases=0;self.block=block;self.residual=residual
 def load(self):self.loads+=1;return {"load_ms":1,"cache_hit":False}
 def generate(self,*,request,request_root):
  self.generates+=1
  if self.block:self.block.wait(timeout=2)
  return {"raw_output":f"<think>private-{request['query_id']}</think><question>Is feature {self.generates} visible?</question>","generated_tokens":8,"generation_ms":2,"image_preparation_ms":1,"time_to_first_token_ms":.5,"tokens_per_second":4}
 def release(self,*,reason):self.releases+=1;return {"status":"IN_PROCESS_RELEASE_COMPLETE" if not self.residual else "IN_PROCESS_RESIDUAL_ALLOCATIONS","release_ms":1,"cuda_allocated_after_release_bytes":self.residual,"cuda_reserved_after_release_bytes":self.residual*4}
 def resource_snapshot(self):return {"model_resident":self.loads>self.releases,"cuda_allocated_bytes":1000 if self.loads>self.releases else 0,"cuda_reserved_bytes":2000 if self.loads>self.releases else 0,"cuda_peak_allocated_bytes":1200,"cuda_peak_reserved_bytes":2200}
def setup(tmp_path,*,backend=None,provider=None):
 monitor=ResidentMonitor(tmp_path/"monitor",run_id="phase-b-fixture",provider=provider or Provider(),policy=MonitorPolicy(interval_seconds=60));monitor.start();backend=backend or Backend();sink=RuntimeMonitorSink(monitor,backend.resource_snapshot);runtime=DQPilotRuntime(backend=backend,probe=Probe(),policy=RuntimePolicy(mode="resident",idle_unload_seconds=300,maximum_requests_per_session=2,maximum_model_loads_per_session=1),outcome_schema=SCHEMA,stage_sink=sink);lease={"contract_version":"dq-pilot19-resident-lease-v1","status":"PENDING_OPERATOR_AUTHORIZATION","approved":False,"gpu_authorized":False,"session_id":"phase-b-session","maximum_model_loads":1,"maximum_generate_calls":2,"concurrent_generations":1,"automatic_retries":0,"fallbacks":0,"reusable":False};session=ResidentSession.prepare(tmp_path/"session",runtime=runtime,monitor=monitor,session_id="phase-b-session",lease=lease);return session,runtime,backend,monitor
def test_two_requests_one_load_serial_and_private(tmp_path):
 session,runtime,backend,monitor=setup(tmp_path);r1,d1=request(tmp_path/"r1",session_id="phase-b-session",round_index=0,prefix="R1");r2,d2=request(tmp_path/"r2",session_id="phase-b-session",round_index=1,prefix="R2")
 a1=authorization(r1,d1,tmp_path/"session/request-1/operation");a2=authorization(r2,d2,tmp_path/"session/request-2/operation");o1=session.execute(request_path=r1,authorization=a1,identities=identities(d1,"1"),slot=1);o2=session.execute(request_path=r2,authorization=a2,identities=identities(d2,"2"),slot=2)
 assert backend.loads==1 and backend.generates==2 and backend.releases==0 and o1["question"]!=o2["question"]
 assert "private-R1" not in json.dumps(o1) and "private-R2" not in json.dumps(o2)
 result=session.close();assert backend.releases==1 and result["state"]["status"]=="COMPLETED" and result["monitor"]["status"]=="MONITOR_PASS"
 assert result["monitor"]["observed_stages"]==["PRELOAD","MODEL_LOADING","MODEL_READY","PROCESSING","GENERATING","IDLE","PROCESSING","GENERATING","IDLE","RELEASING","POSTFLIGHT"]
 assert result["monitor"]["cuda_snapshot_count"]==6
def test_concurrency_duplicate_cross_session_and_third_rejected(tmp_path):
 gate=threading.Event();session,runtime,backend,monitor=setup(tmp_path,backend=Backend(block=gate));r1,d1=request(tmp_path/"r1",session_id="phase-b-session",round_index=0,prefix="R1");a1=authorization(r1,d1,tmp_path/"session/request-1/operation");errors=[]
 thread=threading.Thread(target=lambda:session.execute(request_path=r1,authorization=a1,identities=identities(d1,"1"),slot=1));thread.start()
 for _ in range(100):
  if runtime.state=="GENERATING":break
  time.sleep(.005)
 with pytest.raises((DQPilotRuntimeError,ResidentSessionError)):session.execute(request_path=r1,authorization=a1,identities=identities(d1,"1"),slot=1)
 gate.set();thread.join(timeout=2);assert backend.generates==1
 r2,d2=request(tmp_path/"r2",session_id="phase-b-session",round_index=1,prefix="R2");session.execute(request_path=r2,authorization=authorization(r2,d2,tmp_path/"session/request-2/operation"),identities=identities(d2,"2"),slot=2)
 r3,d3=request(tmp_path/"r3",session_id="other-session",round_index=2,prefix="R3")
 with pytest.raises(ResidentSessionError):session.execute(request_path=r3,authorization=authorization(r3,d3,tmp_path/"x"),identities=identities(d3,"3"),slot=3)
def test_monitor_pressure_fail_closed(tmp_path):
 provider=Provider(rows=[{}, {"memory_psi_avg10":.2}]);monitor=ResidentMonitor(tmp_path/"monitor",run_id="pressure",provider=provider,policy=MonitorPolicy(interval_seconds=60));monitor.root.mkdir();monitor.emit("PRELOAD")
 with pytest.raises(ResidentMonitorError):monitor.emit("MODEL_LOADING")
 assert monitor.failed and monitor.failed_reason=="MEMORY_PRESSURE"
def test_monitor_missing_metric_fails_closed(tmp_path):
 provider=Provider(rows=[{"vmstat":{}}]);monitor=ResidentMonitor(tmp_path/"monitor",run_id="missing",provider=provider,policy=MonitorPolicy(interval_seconds=60));monitor.root.mkdir()
 with pytest.raises(ResidentMonitorError,match="MONITORING_NOT_VERIFIED"):monitor.emit("PRELOAD")
def test_unload_before_second_request_cannot_reload(tmp_path):
 session,runtime,backend,monitor=setup(tmp_path);r1,d1=request(tmp_path/"r1",session_id="phase-b-session",round_index=0,prefix="R1");session.execute(request_path=r1,authorization=authorization(r1,d1,tmp_path/"session/request-1/operation"),identities=identities(d1,"1"),slot=1);assert runtime.reap_if_needed(memory_pressure=True)
 r2,d2=request(tmp_path/"r2",session_id="phase-b-session",round_index=1,prefix="R2")
 with pytest.raises((DQPilotRuntimeError,ResidentSessionError)):session.execute(request_path=r2,authorization=authorization(r2,d2,tmp_path/"session/request-2/operation"),identities=identities(d2,"2"),slot=2)
 assert backend.loads==1 and backend.generates==1
def test_residual_after_unload_poison_runtime(tmp_path):
 session,runtime,backend,monitor=setup(tmp_path,backend=Backend(residual=9568256));r1,d1=request(tmp_path/"r1",session_id="phase-b-session",round_index=0,prefix="R1");session.execute(request_path=r1,authorization=authorization(r1,d1,tmp_path/"session/request-1/operation"),identities=identities(d1,"1"),slot=1);runtime.reap_if_needed(memory_pressure=True);assert runtime.state=="FAILED"
def test_resume_reuses_commit_but_never_repeats_uncertain(tmp_path):
 session,runtime,backend,monitor=setup(tmp_path);r1,d1=request(tmp_path/"r1",session_id="phase-b-session",round_index=0,prefix="R1");auth=authorization(r1,d1,tmp_path/"session/request-1/operation");first=session.execute(request_path=r1,authorization=auth,identities=identities(d1,"1"),slot=1);again=session.execute(request_path=r1,authorization=auth,identities=identities(d1,"1"),slot=1);assert first==again and backend.generates==1
 reopened=ResidentSession.open(tmp_path/"session",runtime=DQPilotRuntime(backend=Backend(),probe=Probe(),policy=RuntimePolicy(mode="resident",maximum_requests_per_session=2,maximum_model_loads_per_session=1),outcome_schema=SCHEMA),monitor=monitor);assert reopened.execute(request_path=r1,authorization=auth,identities=identities(d1,"1"),slot=1)==first
 r2,d2=request(tmp_path/"r2",session_id="phase-b-session",round_index=1,prefix="R2")
 with pytest.raises(ResidentSessionError,match="no recuperable"):reopened.execute(request_path=r2,authorization=authorization(r2,d2,tmp_path/"session/request-2/operation"),identities=identities(d2,"2"),slot=2)
def test_growth_classification():
 samples=[{"stage":"PRELOAD","process_rss_bytes":100,"host_available_bytes":1000,"target_alive":True},{"stage":"GENERATING","process_rss_bytes":180,"host_available_bytes":900,"target_alive":True},{"stage":"POSTFLIGHT","process_rss_bytes":0,"host_available_bytes":980,"target_alive":False}];result=classify_growth(samples);assert result["classification"]=="RELEASED_TO_BASELINE" and result["active_growth_bytes"]==80 and result["host_residual_loss_bytes"]==20
