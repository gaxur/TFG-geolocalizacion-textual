#!/usr/bin/env python3
"""Fija supervisor, worker y runtime actuales en la autorización pending final."""
from __future__ import annotations
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import validate_authorization  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
EXPECTED={"preflight-v2.json":"e35426c5b3c5b58d0224e3779f01583a90636dadccb6137dd8e10f5b29815fa9","authorization.pending-v3.json":"667694d0e94ad84a07b64f509cb02b96ac3ae7c8c043de3517b7d787f39452b5","package-manifest-v3.json":"b75603a7f9eab3dc231ba454eb204dc70bfcd3b230d251f4fc3d10e2feb4d47f"}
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
  if sha(a.package_root/name)!=value:raise SystemExit(f"v3 divergente: {name}")
 previous=json.loads((a.package_root/"authorization.pending-v3.json").read_text());auth={**previous,"worker_sha256":sha(WORKER),"runtime_implementation_sha256":sha(IMPLEMENTATION),"execution_supervisor_sha256":sha(SUPERVISOR),"supersedes_authorization_sha256":EXPECTED["authorization.pending-v3.json"],"approved":False,"gpu_authorized":False,"authorization_consumed":False}
 write(a.package_root/"authorization.pending-v4.json",auth)
 validate_authorization(auth,request_sha256=auth["request_sha256"],runtime_sha256=auth["runtime_sha256"],runtime_implementation_sha256=auth["runtime_implementation_sha256"],checkpoint_manifest_sha256=auth["checkpoint_manifest_sha256"],worker_sha256=auth["worker_sha256"],execution_supervisor_sha256=auth["execution_supervisor_sha256"],panel_artifact_sha256=auth["panel_artifact_sha256"],ranking_artifact_sha256=auth["ranking_artifact_sha256"],configuration_sha256=auth["configuration_sha256"],preflight_sha256=auth["preflight_sha256"],source_panel_sha256=auth["source_panel_sha256"],source_ranking_sha256=auth["source_ranking_sha256"],output_root=auth["output_root"],mode="one_shot",require_approved=False)
 old=json.loads((a.package_root/"package-manifest-v3.json").read_text());manifest={**old,"contract_version":"dq-pilot15-phase-a-package-v4","status":"DQ_PILOT15_GPU_PHASE_A_REQUEST_READY","supersedes_manifest_sha256":EXPECTED["package-manifest-v3.json"],"artifacts":{**old["artifacts"],"authorization.pending-v4.json":sha(a.package_root/"authorization.pending-v4.json"),"runtime_implementation_sha256":sha(IMPLEMENTATION),"worker_sha256":sha(WORKER),"execution_supervisor_sha256":sha(SUPERVISOR)},"authorization_approved":False,"gpu_authorized":False,"gpu_used":False,"inferences":0}
 write(a.package_root/"package-manifest-v4.json",manifest)
 print(json.dumps({"status":manifest["status"],"authorization_sha256":sha(a.package_root/"authorization.pending-v4.json"),"manifest_sha256":sha(a.package_root/"package-manifest-v4.json"),"supervisor_sha256":sha(SUPERVISOR),"worker_sha256":sha(WORKER),"runtime_implementation_sha256":sha(IMPLEMENTATION),"gpu_used":False,"inferences":0},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
