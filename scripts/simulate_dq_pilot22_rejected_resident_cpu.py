#!/usr/bin/env python3
"""Simula dos requests residentes; el segundo es rechazado y queda auditable."""
from __future__ import annotations
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntime,GENERATION,RuntimePolicy  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
from tests.test_dq_pilot14_gb10_runtime import Probe,SCHEMA,write_request,authorization,IDENTITIES  # noqa:E402
class Backend:
 def __init__(self):self.loads=0;self.generates=0;self.releases=0
 def load(self):self.loads+=1;return {"load_ms":1,"cache_hit":False}
 def generate(self,*,request,request_root):
  self.generates+=1;raw="<think>private accepted fixture</think><question>Is the entrance arched?</question>" if self.generates==1 else "<think>private rejected fixture</think><question>Which candidate image has an arch?</question>";return {"raw_output":raw,"generated_tokens":8,"generation_ms":2,"image_preparation_ms":1,"time_to_first_token_ms":.5,"tokens_per_second":4}
 def release(self,*,reason):self.releases+=1;return {"status":"IN_PROCESS_RELEASE_COMPLETE","release_ms":1,"cuda_allocated_after_release_bytes":0,"cuda_reserved_after_release_bytes":0}
 def resource_snapshot(self):return {"model_resident":self.loads>self.releases,"cuda_allocated_bytes":0,"cuda_reserved_bytes":0,"cuda_peak_allocated_bytes":0,"cuda_peak_reserved_bytes":0}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,doc):path.write_bytes(canonical(doc)+b"\n");os.chmod(path,0o600)
def main():
 p=argparse.ArgumentParser();p.add_argument("--output-root",type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit("output preexistente")
 a.output_root.mkdir(parents=True,mode=0o700);backend=Backend();runtime=DQPilotRuntime(backend=backend,probe=Probe(),policy=RuntimePolicy(mode="resident",maximum_requests_per_session=2,maximum_model_loads_per_session=1),outcome_schema=SCHEMA);results=[]
 for index in range(2):
  root=a.output_root/f"input-{index+1}";request=write_request(root,round_index=index);operation=a.output_root/f"request-{index+1}";auth=authorization(request,output_root=operation)
  try:results.append({"slot":index+1,"status":"ACCEPTED","result":runtime.execute(request_path=request,authorization=auth,operation_root=operation,identities=IDENTITIES)})
  except Exception as error:results.append({"slot":index+1,"status":"HOST_REJECTED","error_type":type(error).__name__,"message":str(error)})
 release=runtime.close() if runtime.state=="READY" else {"status":"already_failed_or_released","runtime_state":runtime.state};report={"schema_version":"1.0","contract_version":"dq-pilot22-rejected-resident-cpu-v1","status":"REJECTED_GENERATION_AUDITABLE" if backend.loads==1 and backend.generates==2 and (a.output_root/"request-2/private/raw-commit.json").is_file() and (a.output_root/"request-2/host-decision.json").is_file() and not (a.output_root/"request-2/generation-projection.json").exists() else "SIMULATION_FAIL","model_loads":backend.loads,"generate_calls":backend.generates,"releases":backend.releases,"results":results,"release":release,"gpu_used":False,"real_model_inference":False,"scientific_evidence":False};write(a.output_root/"report.json",report);print(json.dumps({"status":report["status"],"report_sha256":sha(a.output_root/"report.json"),"model_loads":backend.loads,"generate_calls":backend.generates,"gpu_used":False},sort_keys=True));return 0 if report["status"]=="REJECTED_GENERATION_AUDITABLE" else 2
if __name__=="__main__":raise SystemExit(main())
