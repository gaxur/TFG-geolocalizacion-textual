#!/usr/bin/env python3
"""Prepara EN1/E1 de la continuación corregida H26 sin ejecutar modelos."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.dialogue_development import AUTH_CONTRACT,sha256_file
IMAGE_ID='sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72'
def write(path,value):path.write_bytes(canonical_bytes(value)+b'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--replay',type=Path,required=True);p.add_argument('--session',type=Path,required=True);p.add_argument('--turn-package',type=Path,required=True);p.add_argument('--response',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output-root ya existe')
 replay=json.loads(a.replay.read_text());integration=ROOT/'src/tfg_phase0/dialogue_development_runtime.py'
 target_round=replay.get('spanish_round',{}).get('round')
 if replay.get('status')!=f'AWAITING_EN{target_round}_AUTHORIZATION' or target_round not in {1,2}:raise ValueError('replay corregido incompatible')
 a.output_root.mkdir(parents=True);qworker=ROOT/'scripts/run_dialogue_development_qwen_worker.py';cworker=ROOT/'scripts/run_dialogue_development_ct2l_worker.py';gate=ROOT/'scripts/run_dialogue_v3_visual_worker_smoke.py';plan={'schema_version':'1.0','contract_version':'dialogue-development-corrected-continuation-plan-v1','plan_id':'','status':'prepared_not_authorized','query_id':'H26','action':'answer','source_round':target_round-1,'target_round':target_round,'historical':{'session_sha256':sha256_file(a.session),'turn_package_sha256':sha256_file(a.turn_package),'response_sha256':sha256_file(a.response),'replay_sha256':sha256_file(a.replay)},'spanish_round_sha256':replay['spanish_round']['spanish_text_sha256'],'runtime':{'container_image_id':IMAGE_ID,'qwen_worker_sha256':sha256_file(qworker),'ct2l_worker_sha256':sha256_file(cworker),'integration_boundary_sha256':sha256_file(integration),'gate_sha256':sha256_file(gate),'memory_policy':'stable-swap-v2','sequential':True},'budgets':{'qwen_loads':1,'qwen_calls':1,'ct2l_loads':1,'ct2l_calls':1,'automatic_retries':0},'restrictions':{'network':False,'ground_truth':False,'references':False,'vlm':False,'h38_h61':False},'expected_stop':f'awaiting_answer_or_completed_after_round_{target_round}'};plan['plan_id']='dialogue-h26-corrected-continuation-sha256-'+hashlib.sha256(canonical_bytes(plan)).hexdigest();write(a.output_root/'plan.json',plan);plan_sha=sha256_file(a.output_root/'plan.json')
 models={'qwen3_8b':('Qwen/Qwen3-8B','b968826d9c46dd6066d109eabc6255188de91218','d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570',plan['runtime']['qwen_worker_sha256']),'ct2l':('CrossText2Loc/NewYork-mixed-OSM','6910d2747a94fbe985309bde60cd4732bcbbf50f','d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d',plan['runtime']['ct2l_worker_sha256'])}
 for stage,(mid,rev,artifact,worker) in models.items():
   auth={'schema_version':'1.0','contract_version':AUTH_CONTRACT,'authorization_id':f"{plan['plan_id']}-{stage}",'status':'PENDING_OPERATOR_AUTHORIZATION','stage':stage,'approved':False,'approved_by':None,'approved_at_utc':None,'query_id':'H26','action':'answer','target_round':target_round,'plan_sha256':plan_sha,'worker_sha256':worker,'integration_boundary_sha256':plan['runtime']['integration_boundary_sha256'],'container_image_id':IMAGE_ID,'model_id':mid,'model_revision':rev,'model_artifact_sha256':artifact,'maximum_model_loads':1,'maximum_calls':1,'automatic_retries':0,'memory_policy':'stable-swap-v2','network_permitted':False,'downloads_permitted':False,'ground_truth_permitted':False,'references_permitted':False,'coordinates_permitted':False,'h38_h61_permitted':False,'vlm_permitted':False,'output_root':str((a.output_root/'run').resolve().relative_to(ROOT))};write(a.output_root/f'authorization-{stage}.request.json',auth)
 print(json.dumps({'plan_id':plan['plan_id'],'status':plan['status'],'approved':0},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
