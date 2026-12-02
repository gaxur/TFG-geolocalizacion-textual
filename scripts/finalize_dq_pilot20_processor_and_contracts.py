#!/usr/bin/env python3
"""Processor CPU H28 y contratos pending DQ-PILOT.20; no carga modelo/GPU."""
from __future__ import annotations
import argparse,hashlib,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import load_and_validate_request  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
EXPECTED_DRAFTS={"455f6443f4d2a106c620be13afbc55ab20316330a1d50a86ed7ad11442920690","4f17eeb301b56484da16c3e6dd4e34312564a17836d70e91c135cdb8343d12c8","d6b36a54c657a59547f7cdcfcfc041a70a5b7ea07573f868aa8ad540fee91756","c4b5f891f22664fd4e0ef76e0d2d310aff1943060ecfc0dd515a81ae79bd6763"};MODEL=Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce")
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,doc):
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
def main():
 p=argparse.ArgumentParser();p.add_argument("--package-root",type=Path,required=True);a=p.parse_args();r2=a.package_root/"request-2"
 draft_sha=sha(a.package_root/"draft-manifest.json")
 if draft_sha not in EXPECTED_DRAFTS or (r2/"request.json").exists():raise SystemExit("draft divergente/finalizado")
 if os.environ.get("CUDA_VISIBLE_DEVICES")!="":raise SystemExit("CUDA debe estar invisible")
 import torch
 from PIL import Image
 from transformers import AutoProcessor
 if torch.cuda.is_available():raise SystemExit("CUDA visible")
 request=json.loads((r2/"request.template.json").read_text());processor=AutoProcessor.from_pretrained(MODEL,local_files_only=True);images={}
 for row in request["images"]:
  with Image.open(r2/row["logical_path"]) as image:images[row["image_ref"]]=image.convert("RGB").copy()
 messages=[];order=[]
 for message in request["native_messages"]:
  if isinstance(message["content"],str):messages.append(message);continue
  content=[]
  for item in message["content"]:
   if item["type"]=="image":order.append(item["image_ref"]);content.append({"type":"image","image":images[item["image_ref"]]})
   else:content.append(item)
  messages.append({"role":message["role"],"content":content})
 started=time.perf_counter();inputs=processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors="pt");elapsed=(time.perf_counter()-started)*1000
 for image in images.values():image.close()
 expectation={"profile":"h28-v7-frozen-v1","preprocessing":"rgb-convert-no-exif-transpose","image_order":order,"input_tokens":int(inputs.input_ids.shape[1]),"pixel_values_shape":list(inputs.pixel_values.shape),"image_grid_thw":inputs.image_grid_thw.tolist()};request["processor_expectation"]=expectation;request.pop("request_id",None);request["request_id"]="dq-pilot13-round-request-sha256-"+hashlib.sha256(canonical(request)).hexdigest();write(r2/"request.json",request);load_and_validate_request(r2/"request.json")
 preflight={"schema_version":"1.0","contract_version":"dq-pilot20-h28-processor-cpu-preflight-v1","status":"PROCESSOR_CPU_PASS_MODEL_NOT_LOADED","request_sha256":sha(r2/"request.json"),"expectation":expectation,"processor_ms":elapsed,"cuda_visible":False,"model_loaded":False,"generate_calls":0,"images":4,"chat_template_sha256":sha(MODEL/"chat_template.jinja"),"processor_config_sha256":sha(MODEL/"preprocessor_config.json")};write(r2/"processor-preflight.json",preflight)
 # Request 1 already carries the frozen H27 expectation.
 r1=a.package_root/"request-1";request1=json.loads((r1/"request.json").read_text());load_and_validate_request(r1/"request.json")
 worker=ROOT/"scripts/run_dq_pilot20_resident_worker.py";supervisor=ROOT/"scripts/run_dq_pilot20_resident_supervisor.py";runtime_impl=ROOT/"research/dq_pilot_gb10_runtime_v1.py";checkpoint=a.package_root/"checkpoint-manifest.json";runtime=a.package_root/"runtime.json";policy=a.package_root/"monitor-policy.json";outroot=Path(json.loads((a.package_root/"draft-manifest.json").read_text())["future_output_root"])
 base={"runtime_sha256":sha(runtime),"runtime_implementation_sha256":sha(runtime_impl),"checkpoint_manifest_sha256":sha(checkpoint),"worker_sha256":sha(worker),"execution_supervisor_sha256":sha(supervisor),"configuration_sha256":sha(runtime),"preflight_sha256":sha(r2/"processor-preflight.json")}
 pending=[]
 for slot,(root,req) in enumerate(((r1,request1),(r2,request)),1):
  identities={**base,"panel_artifact_sha256":sha(root/"panel.json"),"ranking_artifact_sha256":sha(root/"ranking.json")};write(root/"identities.json",identities);auth={"schema_version":"1.0","contract_version":"dq-pilot20-resident-request-authorization-v1","status":"PENDING_OPERATOR_AUTHORIZATION","approved":False,"gpu_authorized":False,"session_id":"dq-pilot20-resident-h27-h28-v1","slot":slot,"request_id":req["request_id"],"request_sha256":sha(root/"request.json"),"panel_sha256":sha(root/"panel.json"),"ranking_sha256":sha(root/"ranking.json"),"lineage_sha256":sha(root/"lineage.json") if (root/"lineage.json").is_file() else None,"operation_root":str(outroot/f"request-{slot}"),"single_use":True,"reusable":False,"maximum_generate_calls":1,"automatic_retries":0,"fallbacks":0,"ground_truth_permitted":False,"synthetic_human_answers_permitted":False,"authorization_consumed":False,"lease_sha256":None};pending.append((root,auth))
 # Lease first binds provisional auth identities without lease field; then auths bind final lease.
 provisional=[hashlib.sha256(canonical(auth)+b"\n").hexdigest() for _,auth in pending];lease={"schema_version":"1.0","contract_version":"dq-pilot20-resident-lease-v1","status":"PENDING_OPERATOR_AUTHORIZATION","approved":False,"gpu_authorized":False,"session_id":"dq-pilot20-resident-h27-h28-v1","policy_sha256":sha(policy),"worker_sha256":sha(worker),"supervisor_sha256":sha(supervisor),"runtime_sha256":sha(runtime),"checkpoint_manifest_sha256":sha(checkpoint),"request_authorization_sha256":provisional,"output_root":str(outroot),"maximum_worker_launches":1,"maximum_model_loads":1,"maximum_generate_calls":2,"maximum_concurrent_generations":1,"automatic_retries":0,"fallbacks":0,"reusable":False,"authorization_consumed":False};write(a.package_root/"lease.pending.json",lease);lease_sha=sha(a.package_root/"lease.pending.json")
 for root,auth in pending:auth["lease_sha256"]=lease_sha;write(root/"authorization.pending.json",auth)
 # Lease v2 binds final authorization documents.
 lease2={**lease,"contract_version":"dq-pilot20-resident-lease-pending-v2","supersedes_lease_sha256":lease_sha,"request_authorization_sha256":[sha(root/"authorization.pending.json") for root,_ in pending]};write(a.package_root/"lease.pending-v2.json",lease2)
 plan={"schema_version":"1.0","contract_version":"dq-pilot20-real-resident-plan-v1","status":"REAL_MAPILLARY_PANELS_READY_PHASE_B_AUTHORIZATION_PENDING","session_id":"dq-pilot20-resident-h27-h28-v1","requests":[{"slot":1,"query_id":"H27","request_sha256":sha(r1/"request.json"),"panel_sha256":sha(r1/"panel.json"),"ranking_sha256":sha(r1/"ranking.json"),"panel_status":"D112_ACCEPTED_4_OF_4","previous_use":"DQ-PILOT.11/18"},{"slot":2,"query_id":"H28","request_sha256":sha(r2/"request.json"),"panel_sha256":sha(r2/"panel.json"),"ranking_sha256":sha(r2/"ranking.json"),"panel_status":"V7_FROZEN_PROXY_4_OF_4_NOT_D112_ACCEPTED_4_OF_4","previous_use":"V7/V8/V9a"}],"budget":{"worker_launches":1,"model_loads_max":1,"generate_calls_max":2,"concurrent_generations":1,"automatic_retries":0,"fallbacks":0},"monitor_policy_sha256":sha(policy),"lease_pending_v2_sha256":sha(a.package_root/"lease.pending-v2.json"),"future_output_root":str(outroot),"approved":False,"gpu_authorized":False,"gpu_used":False,"inferences":0,"h33_used":False,"h38_h61_opened":False};write(a.package_root/"plan.json",plan)
 manifest={"schema_version":"1.0","contract_version":"dq-pilot20-real-resident-package-v1","status":"REAL_MAPILLARY_PANELS_READY","draft_manifest_sha256":draft_sha,"plan_sha256":sha(a.package_root/"plan.json"),"lease_pending_v2_sha256":sha(a.package_root/"lease.pending-v2.json"),"requests":[{"slot":slot,"request_sha256":sha(root/"request.json"),"panel_sha256":sha(root/"panel.json"),"ranking_sha256":sha(root/"ranking.json"),"authorization_pending_sha256":sha(root/"authorization.pending.json"),"processor_preflight_sha256":sha(root/"processor-preflight.json") if (root/"processor-preflight.json").is_file() else None} for slot,(root,_) in enumerate(pending,1)],"code":{"worker_sha256":sha(worker),"supervisor_sha256":sha(supervisor),"monitor_sha256":sha(ROOT/"research/dq_pilot_resident_monitor_v1.py"),"ipc_sha256":sha(ROOT/"research/dq_pilot_resident_ipc_v1.py")},"approved":False,"gpu_authorized":False,"authorization_consumed":False,"gpu_used":False,"inferences":0};write(a.package_root/"package-manifest.json",manifest)
 final_manifest={**manifest,"contract_version":"dq-pilot20-real-resident-package-v2","status":"REAL_MAPILLARY_PANELS_READY","supersedes_manifest_sha256":sha(a.package_root/"package-manifest.json"),"lease_pending_sha256":lease_sha,"redundant_lease_v2_sha256":sha(a.package_root/"lease.pending-v2.json"),"lease_identity_policy":"lease binds authorization projection with lease_sha256=null; each final authorization binds lease.pending SHA"};write(a.package_root/"package-manifest-v2.json",final_manifest);print(json.dumps({"status":final_manifest["status"],"manifest_sha256":sha(a.package_root/"package-manifest-v2.json"),"h28_processor_expectation":expectation,"gpu_used":False,"inferences":0},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
