#!/usr/bin/env python3
"""Añade identidad transitiva runtime/worker a la autorización pending DQ-PILOT.15."""
from __future__ import annotations
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import validate_authorization  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
EXPECTED={"preflight-v2.json":"e35426c5b3c5b58d0224e3779f01583a90636dadccb6137dd8e10f5b29815fa9","authorization.pending-v2.json":"8dd48b7b8329b7c50682bea08468798f7e10f619b2f3d596be52047e89cf10ee","package-manifest-v2.json":"8b5a613b3e1ac7f816043882b9f37f3f75d8c57a7e1d8779b2ef6e157239d7fe"}
WORKER=ROOT/"scripts/run_dq_pilot14_generic_worker.py";IMPLEMENTATION=ROOT/"research/dq_pilot_gb10_runtime_v1.py";SUPERVISOR=ROOT/"scripts/run_dq_pilot15_phase_a_supervisor.py"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,doc):
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
def main():
 p=argparse.ArgumentParser();p.add_argument("--package-root",type=Path,required=True);a=p.parse_args()
 for name,value in EXPECTED.items():
  if sha(a.package_root/name)!=value:raise SystemExit(f"v2 divergente: {name}")
 preflight=json.loads((a.package_root/"preflight-v2.json").read_text())
 if preflight["status"]!="CPU_STATIC_PREFLIGHT_PASS_CUDA_COMPATIBILITY_NOT_PROVEN" or preflight["resource_guard"]["blocking_reasons"]:raise SystemExit("preflight v2 no apto")
 previous=json.loads((a.package_root/"authorization.pending-v2.json").read_text());auth={**previous,"worker_sha256":sha(WORKER),"runtime_implementation_sha256":sha(IMPLEMENTATION),"execution_supervisor_sha256":sha(SUPERVISOR),"supersedes_authorization_sha256":EXPECTED["authorization.pending-v2.json"],"approved":False,"gpu_authorized":False,"authorization_consumed":False}
 write(a.package_root/"authorization.pending-v3.json",auth)
 validate_authorization(auth,request_sha256=auth["request_sha256"],runtime_sha256=auth["runtime_sha256"],runtime_implementation_sha256=auth["runtime_implementation_sha256"],checkpoint_manifest_sha256=auth["checkpoint_manifest_sha256"],worker_sha256=auth["worker_sha256"],execution_supervisor_sha256=auth["execution_supervisor_sha256"],panel_artifact_sha256=auth["panel_artifact_sha256"],ranking_artifact_sha256=auth["ranking_artifact_sha256"],configuration_sha256=auth["configuration_sha256"],preflight_sha256=auth["preflight_sha256"],source_panel_sha256=auth["source_panel_sha256"],source_ranking_sha256=auth["source_ranking_sha256"],output_root=auth["output_root"],mode="one_shot",require_approved=False)
 old=json.loads((a.package_root/"package-manifest-v2.json").read_text());manifest={**old,"contract_version":"dq-pilot15-phase-a-package-v3","status":"DQ_PILOT15_GPU_PHASE_A_REQUEST_READY","supersedes_manifest_sha256":EXPECTED["package-manifest-v2.json"],"artifacts":{**old["artifacts"],"authorization.pending-v3.json":sha(a.package_root/"authorization.pending-v3.json"),"runtime_implementation_sha256":sha(IMPLEMENTATION),"worker_sha256":sha(WORKER),"execution_supervisor_sha256":sha(SUPERVISOR)},"authorization_approved":False,"gpu_authorized":False,"gpu_used":False,"inferences":0}
 write(a.package_root/"package-manifest-v3.json",manifest)
 print(json.dumps({"status":manifest["status"],"authorization_sha256":sha(a.package_root/"authorization.pending-v3.json"),"manifest_sha256":sha(a.package_root/"package-manifest-v3.json"),"worker_sha256":sha(WORKER),"runtime_implementation_sha256":sha(IMPLEMENTATION),"gpu_used":False,"inferences":0},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
