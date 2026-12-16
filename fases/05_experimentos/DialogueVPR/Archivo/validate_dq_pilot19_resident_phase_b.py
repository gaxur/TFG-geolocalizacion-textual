#!/usr/bin/env python3
"""Validate-only del package residente DQ-PILOT.19; no existe modo execute."""
from __future__ import annotations
import argparse,ast,hashlib,json,sys
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[4]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--package-root",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--validate-only",action="store_true");a=p.parse_args()
 if not a.validate_only:raise SystemExit("DQ-PILOT.19 no implementa ejecución GPU")
 before=set(sys.modules);policy=json.loads(a.policy.read_text());schema=json.loads((ROOT/"schemas/dq_pilot19_resident_policy.schema.json").read_text());errors=list(Draft202012Validator(schema).iter_errors(policy))
 if errors:raise SystemExit("policy schema: "+errors[0].message)
 manifest=json.loads((a.package_root/"package-manifest.json").read_text());plan=json.loads((a.package_root/"plan.json").read_text());lease=json.loads((a.package_root/"lease.pending.json").read_text())
 if manifest.get("status")!="RESIDENT_RUNTIME_PREPARED" or manifest.get("policy_sha256")!=sha(a.policy) or manifest.get("plan_sha256")!=sha(a.package_root/"plan.json") or manifest.get("lease_sha256")!=sha(a.package_root/"lease.pending.json"):raise SystemExit("manifest/package divergente")
 if lease.get("approved") is not False or lease.get("gpu_authorized") is not False or plan.get("gpu_used") is not False or plan.get("inferences")!=0:raise SystemExit("package autoriza ejecución")
 requests=[]
 for slot in (1,2):
  root=a.package_root/f"request-{slot}";request=json.loads((root/"request.json").read_text());auth=json.loads((root/"authorization.pending.json").read_text())
  if auth.get("approved") is not False or auth.get("gpu_authorized") is not False or auth.get("authorization_consumed") is not False or auth.get("request_sha256")!=sha(root/"request.json") or auth.get("panel_sha256")!=sha(root/"panel.json") or auth.get("ranking_sha256")!=sha(root/"ranking.json"):raise SystemExit(f"request-{slot} divergente/autorizado")
  requests.append(request)
 if requests[0]["request_id"]==requests[1]["request_id"] or requests[0]["source_panel_sha256"]==requests[1]["source_panel_sha256"] or requests[0]["source_ranking_sha256"]==requests[1]["source_ranking_sha256"]:raise SystemExit("requests no son distintos")
 forbidden={"torch","transformers","PIL","clip","cupy"};added=set(sys.modules)-before
 if any(name.split(".",1)[0] in forbidden for name in added):raise SystemExit("validate-only importó modelo")
 print(json.dumps({"status":"DQ_PILOT19_RESIDENT_VALIDATE_ONLY_PASS","request_count":2,"model_loads":0,"generate_calls":0,"gpu_used":False,"lease_approved":False,"request_authorizations_approved":0},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
