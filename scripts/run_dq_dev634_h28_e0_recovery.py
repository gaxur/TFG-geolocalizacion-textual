#!/usr/bin/env python3
"""Supervisor prospectivo CT2L→V10; DQ-DEV.6.34 no autoriza execute."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.dq_dev634_docker_runtime import ct2l_command,visual_command
from src.tfg_phase0.atomic_output_runtime import validate_owner_mode
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('dry-run','execute'),required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--authorization-request',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--resources',type=Path,required=True);p.add_argument('--clip',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--xgrammar-site',type=Path,required=True);a=p.parse_args();plan=json.loads(a.plan.read_text());auth=json.loads(a.authorization_request.read_text())
 if a.mode=='execute':raise SystemExit('DQ-DEV.6.34 no autoriza inferencias')
 if auth.get('approved') is not False or auth.get('gpu_authorized') is not False or auth.get('maximum_calls')!=0 or auth.get('maximum_model_loads')!=0:raise SystemExit('solicitud DQ-DEV.6.34 no permanece pending')
 if a.output_root.exists():raise SystemExit('output prospectivo ya existe')
 request=Path(plan['ct2l']['request_path']);ct=ct2l_command(mode='execute',request=request,output=a.output_root/'ct2l/ranking.json',resources=a.resources,clip=a.clip);vl=['materialized_after_new_ranking',*visual_command(mode='execute',package=a.output_root/'visual/package',authorization=a.output_root/'visual/authorization.approved.json',output_root=a.output_root/'visual',cache=a.cache,model=a.model,xgrammar_site=a.xgrammar_site)]
 print(json.dumps({'status':'DQ_DEV634_RECOVERY_DRY_RUN_PASS','reuse_qwen_sha256':plan['qwen_reuse']['sha256'],'commands':{'ct2l':ct,'visual':vl},'authorization_consumed':False,'subprocess_started':False,'models_loaded':0,'physical_inferences':0},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
