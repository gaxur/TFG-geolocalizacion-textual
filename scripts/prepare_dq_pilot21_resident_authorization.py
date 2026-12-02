#!/usr/bin/env python3
"""Preflight inmediato y autorizaciones Fase B DQ-PILOT.21, sin Torch/CUDA."""
from __future__ import annotations
import argparse,hashlib,json,os,platform,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_deep_preflight_v1 import sha,validate_checkpoint  # noqa:E402
from research.dq_pilot_gb10_runtime_v1 import LinuxGB10ResourceProbe,RuntimePolicy,evaluate_resource_guard  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest  # noqa:E402
PACKAGE=Path("/tmp/opencode/dq-pilot20-real-phase-b-v4");MODEL=Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce");MANIFEST_SHA="cbd5d5e24e9e3adc5ebb572c0cbf5435edfcf77979212e8b966c77829b58a6ed";PLAN_SHA="e46a4cf3e7ebf741d29c2ac6e979c3c5b3d7edc6fac35dff91d68e14550c901e"
def write(path,doc):
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
def main():
 p=argparse.ArgumentParser();p.add_argument("--output-root",type=Path,required=True);a=p.parse_args();preflight_path=PACKAGE/"preflight-dq-pilot21.json";lease_approved=PACKAGE/"lease.approved.json"
 if preflight_path.exists() or lease_approved.exists() or a.output_root.exists() or (PACKAGE/"lease.reserved.json").exists():raise SystemExit("preflight/lease/output/reserva preexistente")
 if sha(PACKAGE/"package-manifest-v2.json")!=MANIFEST_SHA or sha(PACKAGE/"plan.json")!=PLAN_SHA:raise SystemExit("package/plan divergente")
 pending_lease=json.loads((PACKAGE/"lease.pending.json").read_text());policy=PACKAGE/"monitor-policy.json";runtime=PACKAGE/"runtime.json";spec=load_runtime_manifest(runtime);checkpoint=validate_checkpoint(MODEL,spec);resource=dict(LinuxGB10ResourceProbe(disk_path=PACKAGE,samples=5,interval_seconds=2.0).snapshot());reasons=evaluate_resource_guard(resource,RuntimePolicy(mode="one_shot"));gpu=subprocess.run(["nvidia-smi","--query-gpu=name,uuid,driver_version,pci.device_id","--format=csv,noheader"],capture_output=True,text=True,check=False);gpu_rows=[x.strip() for x in gpu.stdout.splitlines() if x.strip()];gpu_pass=gpu.returncode==0 and len(gpu_rows)==1 and gpu_rows[0].startswith("NVIDIA GB10,")
 code={"worker_sha256":sha(ROOT/"scripts/run_dq_pilot20_resident_worker.py"),"supervisor_sha256":sha(ROOT/"scripts/run_dq_pilot20_resident_supervisor.py"),"runtime_implementation_sha256":sha(ROOT/"research/dq_pilot_gb10_runtime_v1.py"),"monitor_sha256":sha(ROOT/"research/dq_pilot_resident_monitor_v1.py"),"ipc_sha256":sha(ROOT/"research/dq_pilot_resident_ipc_v1.py")};manifest=json.loads((PACKAGE/"package-manifest-v2.json").read_text());divergent=[key for key in ("worker_sha256","supervisor_sha256","monitor_sha256","ipc_sha256") if manifest["code"].get(key)!=code[key]]
 requests=[]
 for slot in (1,2):
  root=PACKAGE/f"request-{slot}";request=json.loads((root/"request.json").read_text());auth=json.loads((root/"authorization.pending.json").read_text());images_ok=all(sha(root/row["logical_path"])==row["sha256"] and (root/row["logical_path"]).stat().st_size==row["size_bytes"] for row in request["images"]);requests.append({"slot":slot,"request_sha256":sha(root/"request.json"),"panel_sha256":sha(root/"panel.json"),"ranking_sha256":sha(root/"ranking.json"),"authorization_pending_sha256":sha(root/"authorization.pending.json"),"images_ok":images_ok,"pending":auth["approved"] is False and auth["gpu_authorized"] is False and auth["authorization_consumed"] is False})
 passed=not divergent and all(row["images_ok"] and row["pending"] for row in requests) and checkpoint["manifest_sha256"]==pending_lease["checkpoint_manifest_sha256"] and sha(policy)==pending_lease["policy_sha256"] and sha(runtime)==pending_lease["runtime_sha256"] and not reasons and gpu_pass and platform.machine()=="aarch64"
 preflight={"schema_version":"1.0","contract_version":"dq-pilot21-immediate-resident-preflight-v1","status":"IMMEDIATE_RESIDENT_PREFLIGHT_PASS_CUDA_NOT_INITIALIZED" if passed else "IMMEDIATE_RESIDENT_PREFLIGHT_BLOCKED","recorded_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"package_manifest_sha256":MANIFEST_SHA,"plan_sha256":PLAN_SHA,"identity_divergences":divergent,"code":code,"requests":requests,"checkpoint":checkpoint,"host":{"architecture":platform.machine(),"gpu_rows":gpu_rows,"gpu_identity_passed":gpu_pass},"resource_guard":{"snapshot":resource,"blocking_reasons":reasons,"passed":not reasons},"execution":{"torch_imported":False,"cuda_context_created":False,"model_loads":0,"generate_calls":0,"inferences":0,"gpu_used":False},"output_root_absent":not a.output_root.exists()};write(preflight_path,preflight)
 if not passed:print(json.dumps({"status":preflight["status"],"authorization_created":False,"preflight_sha256":sha(preflight_path),"gpu_used":False},sort_keys=True));return 2
 approved_auths=[]
 # Approved lease keeps the projected authorization identities frozen in pending lease.
 lease={**pending_lease,"status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True,"output_root":str(a.output_root),"authorization_consumed":False,"reusable":False};write(lease_approved,lease);lease_sha=sha(lease_approved)
 for slot in (1,2):
  root=PACKAGE/f"request-{slot}";pending=json.loads((root/"authorization.pending.json").read_text());approved={**pending,"status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True,"lease_sha256":lease_sha,"authorization_consumed":False,"reusable":False};write(root/"authorization.approved.json",approved);approved_auths.append(sha(root/"authorization.approved.json"))
 # Supervisor validates projected identities from approved documents against pending lease.
 schema=json.loads((ROOT/"schemas/dq_pilot20_resident_lease.schema.json").read_text());errors=list(Draft202012Validator(schema).iter_errors(lease))
 if errors:raise SystemExit("lease approved schema: "+errors[0].message)
 approval={"schema_version":"1.0","contract_version":"dq-pilot21-resident-approval-v1","approved_by":"user_explicit_DQ-PILOT.21","approved_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"authorization_source":"explicit_user_instruction_DQ-PILOT.21","package_manifest_sha256":MANIFEST_SHA,"plan_sha256":PLAN_SHA,"immediate_preflight_sha256":sha(preflight_path),"lease_approved_sha256":lease_sha,"request_authorization_approved_sha256":approved_auths,"one_shot_session":True,"reusable":False};write(PACKAGE/"approval-manifest.json",approval)
 print(json.dumps({"status":"DQ_PILOT21_RESIDENT_AUTHORIZATIONS_APPROVED_NOT_CONSUMED","preflight_sha256":sha(preflight_path),"lease_sha256":lease_sha,"authorization_sha256":approved_auths,"model_loads":0,"generate_calls":0,"gpu_used":False},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
