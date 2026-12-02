#!/usr/bin/env python3
"""Worker GPU residente DQ-Pilot: una carga, dos requests, sin retry."""
from __future__ import annotations
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntime,GENERATION,LinuxGB10ResourceProbe,RuntimePolicy,TransformersGB10Backend  # noqa:E402
from research.dq_pilot_resident_ipc_v1 import StatusPublisher  # noqa:E402
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest  # noqa:E402
from research.dq_pilot_zero_shot_v1 import validate_native_question  # noqa:E402
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def runtime_authorization(auth,identities,request,operation):
 return {"schema_version":"1.0","contract_version":"dq-pilot14-generation-authorization-v1","status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True,"request_sha256":auth["request_sha256"],**identities,"source_panel_sha256":request["source_panel_sha256"],"source_ranking_sha256":request["source_ranking_sha256"],"output_root":str(operation),"mode":"resident","maximum_model_loads":1,"maximum_generate_calls":1,"queries":1,"images":4,"generation":GENERATION,"network_permitted":False,"downloads_permitted":False,"training_permitted":False,"ground_truth_permitted":False,"retain_private_output":True,"automatic_retries":0,"fallbacks":0,"authorization_consumed":False,"one_shot":True,"reusable":False}
def main():
 p=argparse.ArgumentParser();p.add_argument("--session-root",type=Path,required=True);p.add_argument("--checkpoint-root",type=Path,required=True);p.add_argument("--runtime",type=Path,required=True);p.add_argument("--outcome-schema",type=Path,required=True);a=p.parse_args();lease=json.loads((a.session_root/"lease.approved.json").read_text());fd=int(os.environ["DQ_PILOT_STATUS_FD"]);publisher=StatusPublisher(fd,session_id=lease["session_id"]);spec=load_runtime_manifest(a.runtime);backend=TransformersGB10Backend(model_root=a.checkpoint_root,runtime_manifest=spec)
 class Sink:
  def emit(self,stage,detail):
   slot=detail.get("request_sequence");publisher.publish("STAGE",stage=stage,slot=slot,request_id=detail.get("request_id"),detail=detail)
   if stage in {"MODEL_READY","GENERATING","IDLE","RELEASING"}:publisher.publish("CUDA_SNAPSHOT",stage=stage,slot=slot,request_id=detail.get("request_id"),detail=dict(backend.resource_snapshot()))
 runtime=DQPilotRuntime(backend=backend,probe=LinuxGB10ResourceProbe(disk_path=a.session_root),policy=RuntimePolicy(mode="resident",idle_unload_seconds=300,maximum_requests_per_session=2,maximum_model_loads_per_session=1),outcome_schema=json.loads(a.outcome_schema.read_text()),stage_sink=Sink())
 try:
  lease_sha=sha(a.session_root/"lease.approved.json")
  for slot in (1,2):
   root=a.session_root/f"request-{slot}";request_path=root/"request.json";request=json.loads(request_path.read_text());auth=json.loads((root/"authorization.approved.json").read_text());identities=json.loads((root/"identities.json").read_text());operation=a.session_root/f"outputs/request-{slot}"
   if auth.get("contract_version")!="dq-pilot20-resident-request-authorization-v1" or auth.get("status")!="OPERATOR_AUTHORIZED" or auth.get("approved") is not True or auth.get("gpu_authorized") is not True or auth.get("authorization_consumed") is not False or auth.get("single_use") is not True or auth.get("reusable") is not False or auth.get("slot")!=slot or auth.get("session_id")!=lease["session_id"] or auth.get("lease_sha256")!=lease_sha or auth.get("request_sha256")!=sha(request_path) or auth.get("panel_sha256")!=sha(root/"panel.json") or auth.get("ranking_sha256")!=sha(root/"ranking.json"):raise RuntimeError(f"autorización request-{slot} incompatible")
   projected=runtime_authorization(auth,identities,request,operation);runtime.execute(request_path=request_path,authorization=projected,operation_root=operation,identities=identities)
  release=runtime.close();publisher.publish("RELEASED",stage="RELEASING",detail=release);publisher.publish("WORKER_EXITING",stage="RELEASING",detail={"model_loads":runtime.load_count,"generate_calls":runtime.generate_count});return 0
 except Exception as error:
  try:runtime.close()
  except Exception:pass
  publisher.publish("WORKER_EXITING",stage="RELEASING",detail={"error_type":type(error).__name__,"model_loads":runtime.load_count,"generate_calls":runtime.generate_count});raise
if __name__=="__main__":raise SystemExit(main())
