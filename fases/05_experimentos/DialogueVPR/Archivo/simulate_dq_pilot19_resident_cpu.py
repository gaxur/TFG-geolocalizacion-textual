#!/usr/bin/env python3
"""Simulación durable CPU de una sesión DQ-Pilot residente de dos requests."""
from __future__ import annotations
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntime,GENERATION,RuntimePolicy  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
from research.dq_pilot_resident_monitor_v1 import MonitorPolicy,ResidentMonitor,RuntimeMonitorSink  # noqa:E402
from research.dq_pilot_resident_session_v1 import ResidentSession  # noqa:E402
SCHEMA=json.loads((ROOT/"schemas/dq_pilot_host_outcome_v1.schema.json").read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,doc):
 payload=canonical(doc)+b"\n";path.write_bytes(payload);os.chmod(path,0o600)
class Provider:
 def __init__(self):self.index=0
 def sample(self,*,target_pid,stage):
  self.index+=1;alive=stage not in {None,"POSTFLIGHT"};return {"target_alive":alive,"process_rss_bytes":100_000_000+self.index*10_000_000 if alive else 0,"process_swap_bytes":0,"host_available_bytes":80*1024**3-self.index*1024**2,"swap_used_bytes":17_000_000_000,"memory_psi_avg10":0.0,"vmstat":{"pswpin":0,"pswpout":0,"pgmajfault":self.index,"pgscan_direct":0,"pgsteal_direct":0,"oom_kill":0},"stage":stage}
class Probe:
 def snapshot(self):return {"host_available_bytes":80*1024**3,"host_available_spread_bytes":0,"memory_psi_avg10":0.0,"swap_used_bytes":17_000_000_000,"foreign_cuda_processes":[],"ollama_models":[],"blocking_vmstat_deltas":{},"diagnostic_pgmajfault_delta":0,"disk_free_bytes":6*1024**3}
class Backend:
 identity={"backend":"dq-pilot19-cpu-fixture","real_model":False}
 def __init__(self):self.loads=0;self.generates=0;self.releases=0
 def load(self):self.loads+=1;return {"load_ms":1,"cache_hit":False}
 def generate(self,*,request,request_root):self.generates+=1;return {"raw_output":f"<think>private fixture {self.generates}</think><question>Is technical feature {self.generates} visible?</question>","generated_tokens":8,"generation_ms":2,"image_preparation_ms":1,"time_to_first_token_ms":.5,"tokens_per_second":4}
 def release(self,*,reason):self.releases+=1;return {"status":"IN_PROCESS_RELEASE_COMPLETE","release_ms":1,"cuda_allocated_after_release_bytes":0,"cuda_reserved_after_release_bytes":0}
 def resource_snapshot(self):return {"model_resident":self.loads>self.releases,"cuda_allocated_bytes":1000 if self.loads>self.releases else 0,"cuda_reserved_bytes":2000 if self.loads>self.releases else 0,"cuda_peak_allocated_bytes":1200,"cuda_peak_reserved_bytes":2200}
def full_auth(path,request,operation,slot):
 identities={"runtime_sha256":"1"*64,"runtime_implementation_sha256":"2"*64,"checkpoint_manifest_sha256":"3"*64,"worker_sha256":"4"*64,"execution_supervisor_sha256":"5"*64,"panel_artifact_sha256":request["source_panel_sha256"],"ranking_artifact_sha256":request["source_ranking_sha256"],"configuration_sha256":"6"*64,"preflight_sha256":"7"*64}
 auth={"schema_version":"1.0","contract_version":"dq-pilot14-generation-authorization-v1","status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True,"request_sha256":sha(path),**identities,"source_panel_sha256":request["source_panel_sha256"],"source_ranking_sha256":request["source_ranking_sha256"],"output_root":str(operation),"mode":"resident","maximum_model_loads":1,"maximum_generate_calls":1,"queries":1,"images":4,"generation":GENERATION,"network_permitted":False,"downloads_permitted":False,"training_permitted":False,"ground_truth_permitted":False,"retain_private_output":True,"automatic_retries":0,"fallbacks":0,"authorization_consumed":False,"one_shot":True,"reusable":False};return auth,identities
def main():
 p=argparse.ArgumentParser();p.add_argument("--package-root",type=Path,required=True);p.add_argument("--output-root",type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit("output preexistente")
 a.output_root.mkdir(parents=True,mode=0o700);os.chmod(a.output_root,0o700);backend=Backend();monitor=ResidentMonitor(a.output_root/"monitor",run_id="dq-pilot19-cpu-simulation",provider=Provider(),policy=MonitorPolicy(interval_seconds=60));monitor.start();sink=RuntimeMonitorSink(monitor,backend.resource_snapshot);runtime=DQPilotRuntime(backend=backend,probe=Probe(),policy=RuntimePolicy(mode="resident",idle_unload_seconds=300,maximum_requests_per_session=2,maximum_model_loads_per_session=1),outcome_schema=SCHEMA,stage_sink=sink);lease=json.loads((a.package_root/"lease.pending.json").read_text());session=ResidentSession.prepare(a.output_root/"session",runtime=runtime,monitor=monitor,session_id=lease["session_id"],lease=lease);results=[]
 for slot in (1,2):
  path=a.package_root/f"request-{slot}/request.json";request=json.loads(path.read_text());operation=a.output_root/f"session/request-{slot}/operation";auth,identities=full_auth(path,request,operation,slot);results.append(session.execute(request_path=path,authorization=auth,identities=identities,slot=slot))
 closed=session.close();report={"schema_version":"1.0","contract_version":"dq-pilot19-resident-cpu-simulation-v1","status":"TWO_REQUEST_CPU_SIMULATION_PASS" if backend.loads==1 and backend.generates==2 and backend.releases==1 and closed["state"]["status"]=="COMPLETED" else "CPU_SIMULATION_FAIL","package_manifest_sha256":sha(a.package_root/"package-manifest.json"),"model_loads":backend.loads,"generate_calls":backend.generates,"releases":backend.releases,"questions":[row["question"] for row in results],"request_ids":[row["request_id"] for row in results],"monitor_summary":closed["monitor"],"session_state":closed["state"],"gpu_used":False,"real_model_inference":False,"scientific_evidence":False,"synthetic_human_answers":False};write(a.output_root/"report.json",report);print(json.dumps({"status":report["status"],"report_sha256":sha(a.output_root/"report.json"),"model_loads":backend.loads,"generate_calls":backend.generates,"gpu_used":False},sort_keys=True));return 0 if report["status"]=="TWO_REQUEST_CPU_SIMULATION_PASS" else 2
if __name__=="__main__":raise SystemExit(main())
