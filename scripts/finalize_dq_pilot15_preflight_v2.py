#!/usr/bin/env python3
"""Corrige metadata Torch del preflight DQ-PILOT.15 sin repetir sondas."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from research.dq_pilot_gb10_runtime_v1 import validate_authorization  # noqa: E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa: E402

EXPECTED_V1={
 "preflight.json":"1f816358d8adc8bd738f07284a46962b149d533814de11d4e0301f53a3b17603",
 "authorization.pending.json":"1fd4280f962d8ede6ffbe8953bc944bce619e21a81f7c6781355414d351a1381",
 "package-manifest.json":"1d335fc6a9576c3a997d00421910301cd322068d95fe586336a08cbbcb39ae2c",
}
RUNTIME=ROOT/"config/dq_pilot14_gb10_runtime.json"


def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def atomic(path:Path,doc:dict)->None:
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp")
 if path.exists():raise RuntimeError(f"output preexistente: {path.name}")
 fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)


def literal_assignments(path:Path)->dict:
 tree=ast.parse(path.read_text());output={}
 for node in tree.body:
  if isinstance(node,(ast.Assign,ast.AnnAssign)):
   target=node.targets[0] if isinstance(node,ast.Assign) else node.target
   if isinstance(target,ast.Name):
    try:output[target.id]=ast.literal_eval(node.value)
    except (ValueError,TypeError):pass
 return output


def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--package-root",type=Path,required=True);args=parser.parse_args()
 for name,expected in EXPECTED_V1.items():
  if sha(args.package_root/name)!=expected:raise SystemExit(f"artefacto v1 divergente: {name}")
 if "torch" in sys.modules:raise SystemExit("torch importado")
 old=json.loads((args.package_root/"preflight.json").read_text());runtime=json.loads(RUNTIME.read_text())
 if old["status"]!="CPU_STATIC_PREFLIGHT_BLOCKED" or old["resource_guard"]["blocking_reasons"] or not old["checkpoint"]["passed"] or not old["host"]["gpu"]["verified_gb10"]:raise SystemExit("v1 no es corregible solo por metadata")
 site=Path(json.loads((ROOT/"config/dq_pilot9_arm64_runtime.json").read_text())["python"]["reused_site_packages"])
 torch=literal_assignments(site/"torch/version.py");vision=literal_assignments(site/"torchvision/version.py")
 effective={"torch":torch.get("__version__"),"torchvision":vision.get("__version__"),"cuda_build":torch.get("cuda"),"transformers":old["packages"]["versions"]["transformers"]}
 expected={"torch":runtime["software"]["torch"],"transformers":runtime["software"]["transformers_effective"],"cuda_build":runtime["software"]["cuda_build"]}
 passed=effective["torch"]==expected["torch"] and effective["transformers"]==expected["transformers"] and effective["cuda_build"]==expected["cuda_build"]
 preflight={**old,"contract_version":"dq-pilot15-cpu-preflight-v2","status":"CPU_STATIC_PREFLIGHT_PASS_CUDA_COMPATIBILITY_NOT_PROVEN" if passed else "CPU_STATIC_PREFLIGHT_BLOCKED","supersedes_sha256":EXPECTED_V1["preflight.json"],"packages":{**old["packages"],"passed":passed,"effective_static_version_files":effective,"expected_runtime":expected,"torch_version_file_sha256":sha(site/"torch/version.py"),"torchvision_version_file_sha256":sha(site/"torchvision/version.py"),"correction":"importlib.metadata omits local +cu130 suffix; version.py parsed as AST literals without importing torch"}}
 atomic(args.package_root/"preflight-v2.json",preflight)
 old_auth=json.loads((args.package_root/"authorization.pending.json").read_text());authorization={**old_auth,"status":"PENDING_OPERATOR_AUTHORIZATION","preflight_sha256":sha(args.package_root/"preflight-v2.json"),"supersedes_authorization_sha256":EXPECTED_V1["authorization.pending.json"],"approved":False,"gpu_authorized":False}
 atomic(args.package_root/"authorization.pending-v2.json",authorization)
 validate_authorization(authorization,request_sha256=authorization["request_sha256"],runtime_sha256=authorization["runtime_sha256"],runtime_implementation_sha256=authorization["runtime_implementation_sha256"],checkpoint_manifest_sha256=authorization["checkpoint_manifest_sha256"],worker_sha256=authorization["worker_sha256"],execution_supervisor_sha256=authorization["execution_supervisor_sha256"],panel_artifact_sha256=authorization["panel_artifact_sha256"],ranking_artifact_sha256=authorization["ranking_artifact_sha256"],configuration_sha256=authorization["configuration_sha256"],preflight_sha256=authorization["preflight_sha256"],source_panel_sha256=authorization["source_panel_sha256"],source_ranking_sha256=authorization["source_ranking_sha256"],output_root=authorization["output_root"],mode="one_shot",require_approved=False)
 previous=json.loads((args.package_root/"package-manifest.json").read_text());manifest={**previous,"contract_version":"dq-pilot15-phase-a-package-v2","status":"DQ_PILOT15_GPU_PHASE_A_REQUEST_READY" if passed else "DQ_PILOT15_PREFLIGHT_BLOCKED","supersedes_manifest_sha256":EXPECTED_V1["package-manifest.json"],"artifacts":{**previous["artifacts"],"preflight-v2.json":sha(args.package_root/"preflight-v2.json"),"authorization.pending-v2.json":sha(args.package_root/"authorization.pending-v2.json")},"authorization_approved":False,"gpu_authorized":False,"gpu_used":False,"inferences":0}
 atomic(args.package_root/"package-manifest-v2.json",manifest)
 print(json.dumps({"status":manifest["status"],"preflight_sha256":sha(args.package_root/"preflight-v2.json"),"authorization_sha256":sha(args.package_root/"authorization.pending-v2.json"),"manifest_sha256":sha(args.package_root/"package-manifest-v2.json"),"torch_imported":False,"gpu_used":False,"inferences":0},sort_keys=True));return 0 if passed else 2

if __name__=="__main__":raise SystemExit(main())
