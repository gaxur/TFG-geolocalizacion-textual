#!/usr/bin/env python3
"""Supervisor prospectivo one-shot V9a; DQ-DEV.6.38 solo permite dry-run."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.dq_dev638_visual_runtime import command
from src.tfg_phase0.atomic_output_runtime import validate_owner_mode
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('dry-run','execute'),required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--authorization-request',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--xgrammar-site',type=Path,required=True);a=p.parse_args();auth=json.loads(a.authorization_request.read_text())
 if a.mode=='execute':raise SystemExit('DQ-DEV.6.38 no autoriza inferencias')
 if auth.get('approved') is not False or auth.get('gpu_authorized') is not False or auth.get('maximum_calls')!=0 or auth.get('maximum_model_loads')!=0:raise SystemExit('solicitud V9a no permanece pending')
 validate_owner_mode(a.output_root,uid=1000,gid=1000,mode=0o750)
 if list(a.output_root.iterdir()):raise SystemExit('output V9a prospectivo no vacío')
 cmd=command(mode='execute',package=a.package,authorization=a.authorization_request,output_root=a.output_root,cache=a.cache,model=a.model,xgrammar_site=a.xgrammar_site);print(json.dumps({'status':'DQ_DEV638_V9A_DRY_RUN_PASS','command':cmd,'authorization_consumed':False,'subprocess_started':False,'models_loaded':0,'physical_inferences':0},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
