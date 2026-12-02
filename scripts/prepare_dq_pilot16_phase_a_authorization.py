#!/usr/bin/env python3
"""Preflight inmediato y autorización one-shot DQ-PILOT.16, sin crear CUDA."""
from __future__ import annotations
import argparse,ast,hashlib,json,os,platform,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import LinuxGB10ResourceProbe,RuntimePolicy,evaluate_resource_guard,validate_authorization  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
PACKAGE=Path("/tmp/opencode/dq-pilot15-h27-phase-a-v1");MODEL=Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce")
PENDING_SHA="9f8afc460141401fc3459a7dbefeb45f7487c0030b522dccec568f48ab0188bf"
def sha(path):
 h=hashlib.sha256()
 with Path(path).open("rb") as stream:
  for block in iter(lambda:stream.read(1024*1024),b""):h.update(block)
 return h.hexdigest()
def write(path,doc):
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
def literal(path):
 output={}
 for node in ast.parse(path.read_text()).body:
  if isinstance(node,(ast.Assign,ast.AnnAssign)):
   target=node.targets[0] if isinstance(node,ast.Assign) else node.target
   if isinstance(target,ast.Name):
    try:output[target.id]=ast.literal_eval(node.value)
    except (ValueError,TypeError):pass
 return output
def main():
 p=argparse.ArgumentParser();p.add_argument("--output-root",type=Path,required=True);a=p.parse_args()
 approved=PACKAGE/"authorization.approved.json";preflight_path=PACKAGE/"preflight-dq-pilot16.json"
 if approved.exists() or preflight_path.exists() or a.output_root.exists():raise SystemExit("autorización/preflight/output preexistente")
 if sha(PACKAGE/"authorization.pending-v4.json")!=PENDING_SHA:raise SystemExit("pending v4 divergente")
 if "torch" in sys.modules:raise SystemExit("torch importado")
 pending=json.loads((PACKAGE/"authorization.pending-v4.json").read_text());request=json.loads((PACKAGE/"request.json").read_text())
 if request["query_id"]!="H27" or request["round_index"]!=0 or pending["approved"] or pending["gpu_authorized"] or pending["authorization_consumed"]:raise SystemExit("estado H27/pending incompatible")
 paths={"request_sha256":PACKAGE/"request.json","panel_artifact_sha256":PACKAGE/"source-panel.json","ranking_artifact_sha256":PACKAGE/"source-ranking.json","runtime_sha256":ROOT/"config/dq_pilot14_gb10_runtime.json","configuration_sha256":ROOT/"config/dq_pilot14_gb10_runtime.json","runtime_implementation_sha256":ROOT/"research/dq_pilot_gb10_runtime_v1.py","worker_sha256":ROOT/"scripts/run_dq_pilot14_generic_worker.py","execution_supervisor_sha256":ROOT/"scripts/run_dq_pilot15_phase_a_supervisor.py","checkpoint_manifest_sha256":MODEL/"atlas-checkpoint-manifest.json"}
 divergent=[key for key,path in paths.items() if sha(path)!=pending[key]]
 manifest=json.loads((MODEL/"atlas-checkpoint-manifest.json").read_text());shards=[]
 for row in manifest["shards"]:
  path=MODEL/row["filename"];observed={"filename":row["filename"],"size_bytes":path.stat().st_size,"sha256":sha(path)};observed["passed"]=observed["size_bytes"]==row["size_bytes"] and observed["sha256"]==row["sha256"];shards.append(observed)
 resource=dict(LinuxGB10ResourceProbe(disk_path=PACKAGE,samples=5,interval_seconds=2.0).snapshot());reasons=evaluate_resource_guard(resource,RuntimePolicy(mode="one_shot"))
 gpu=subprocess.run(["nvidia-smi","--query-gpu=name,uuid,driver_version,pci.device_id","--format=csv,noheader"],capture_output=True,text=True,check=False);gpu_rows=[line.strip() for line in gpu.stdout.splitlines() if line.strip()];gpu_pass=gpu.returncode==0 and len(gpu_rows)==1 and gpu_rows[0].startswith("NVIDIA GB10,")
 site=Path(json.loads((ROOT/"config/dq_pilot9_arm64_runtime.json").read_text())["python"]["reused_site_packages"]);torch=literal(site/"torch/version.py");versions={"torch":torch.get("__version__"),"cuda_build":torch.get("cuda")}
 passed=not divergent and all(row["passed"] for row in shards) and not reasons and gpu_pass and platform.machine()=="aarch64" and versions=={"torch":"2.11.0+cu130","cuda_build":"13.0"} and "torch" not in sys.modules
 preflight={"schema_version":"1.0","contract_version":"dq-pilot16-immediate-preflight-v1","status":"IMMEDIATE_PREFLIGHT_PASS_CUDA_NOT_INITIALIZED" if passed else "IMMEDIATE_PREFLIGHT_BLOCKED","recorded_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"pending_authorization_sha256":PENDING_SHA,"request_sha256":sha(PACKAGE/"request.json"),"identity_divergences":divergent,"host":{"architecture":platform.machine(),"gpu_rows":gpu_rows,"gpu_identity_passed":gpu_pass,"versions_static":versions},"checkpoint":{"manifest_sha256":sha(MODEL/"atlas-checkpoint-manifest.json"),"shards":shards,"passed":all(row["passed"] for row in shards)},"resource_guard":{"snapshot":resource,"blocking_reasons":reasons,"passed":not reasons},"execution":{"torch_imported":False,"cuda_context_created":False,"model_loads":0,"generate_calls":0,"inferences":0,"gpu_used":False},"output_root_absent":not a.output_root.exists()}
 write(preflight_path,preflight)
 if not passed:
  print(json.dumps({"status":preflight["status"],"preflight_sha256":sha(preflight_path),"authorization_created":False,"gpu_used":False},sort_keys=True));return 2
 auth={**pending,"status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True,"approved_by":"user_explicit_DQ-PILOT.16","approved_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"authorization_source":"explicit_user_instruction_DQ-PILOT.16","preflight_sha256":sha(preflight_path),"supersedes_authorization_sha256":PENDING_SHA,"output_root":str(a.output_root),"authorization_consumed":False,"one_shot":True,"reusable":False}
 write(approved,auth)
 validate_authorization(auth,request_sha256=auth["request_sha256"],runtime_sha256=auth["runtime_sha256"],runtime_implementation_sha256=auth["runtime_implementation_sha256"],checkpoint_manifest_sha256=auth["checkpoint_manifest_sha256"],worker_sha256=auth["worker_sha256"],execution_supervisor_sha256=auth["execution_supervisor_sha256"],panel_artifact_sha256=auth["panel_artifact_sha256"],ranking_artifact_sha256=auth["ranking_artifact_sha256"],configuration_sha256=auth["configuration_sha256"],preflight_sha256=auth["preflight_sha256"],source_panel_sha256=auth["source_panel_sha256"],source_ranking_sha256=auth["source_ranking_sha256"],output_root=auth["output_root"],mode="one_shot",require_approved=True)
 print(json.dumps({"status":"DQ_PILOT16_AUTHORIZATION_APPROVED_NOT_CONSUMED","preflight_sha256":sha(preflight_path),"authorization_sha256":sha(approved),"gpu_used":False,"model_loads":0,"generate_calls":0},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
