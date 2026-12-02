#!/usr/bin/env python3
"""Supervisor prospectivo V9a; DQ-DEV.6.40 solo permite dry-run."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.dq_dev640_visual_runtime import command
from src.tfg_phase0.atomic_output_runtime import validate_owner_mode
from src.tfg_phase0.visual_authorization_v9a import validate_authorization_v9a
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('dry-run','execute'),required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--profile',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--xgrammar-site',type=Path,required=True);a=p.parse_args()
 if a.mode=='execute':raise SystemExit('DQ-DEV.6.40 no autoriza inferencias')
 manifest=json.loads(a.manifest.read_text());auth=json.loads(a.authorization.read_text());validate_owner_mode(a.output_root,uid=1000,gid=1000,mode=0o750)
 if list(a.output_root.iterdir()):raise SystemExit('output recovery no vacío')
 validated=validate_authorization_v9a(auth,profile_path=a.profile,request_path=a.request,output_root=Path('/run-output/worker'),output_guard_root=a.output_root/'worker',runtime_manifest_sha256=__import__('hashlib').sha256(a.manifest.read_bytes()).hexdigest(),expected_supervisor_sha256=__import__('hashlib').sha256(Path(__file__).read_bytes()).hexdigest())
 cmd=command(mode='execute',package=a.package,authorization=a.authorization,output_root=a.output_root,cache=a.cache,model=a.model,xgrammar_site=a.xgrammar_site,runtime_manifest_sha256=__import__('hashlib').sha256(a.manifest.read_bytes()).hexdigest(),execution_supervisor_sha256=__import__('hashlib').sha256(Path(__file__).read_bytes()).hexdigest());print(json.dumps({'status':'DQ_DEV640_RECOVERY_DRY_RUN_PASS','authorization_validation':validated,'command':cmd,'authorization_consumed':False,'subprocess_started':False,'models_loaded':0,'physical_inferences':0},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
