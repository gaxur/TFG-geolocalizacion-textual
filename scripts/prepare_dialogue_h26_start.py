#!/usr/bin/env python3
"""Prepara solicitudes estrictas, no aprobadas, para un start development."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.dialogue_development import AUTH_CONTRACT,sha256_file
QWEN_REVISION='b968826d9c46dd6066d109eabc6255188de91218'
QWEN_MANIFEST='d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570'
CT2L_REVISION='6910d2747a94fbe985309bde60cd4732bcbbf50f'
CT2L_CHECKPOINT='d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d'
IMAGE='crosstext2loc-gb10:f511';IMAGE_ID='sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72'
def write(path,value):path.write_bytes(canonical_bytes(value)+b'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--base-plan',type=Path,required=True);p.add_argument('--cohort',type=Path,required=True);p.add_argument('--query-id',default='H26');p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output-root ya existe')
 base=json.loads(a.base_plan.read_text());cohort=json.loads(a.cohort.read_text());query=next((row for row in cohort['queries'] if row['query_id']==a.query_id),None)
 if query is None:raise ValueError('query-id fuera de cohorte')
 runner=ROOT/'scripts/run_dialogue_development.py';qwen_worker=ROOT/'scripts/run_dialogue_development_qwen_worker.py';ct2l_worker=ROOT/'scripts/run_dialogue_development_ct2l_worker.py';boundary=ROOT/'src/tfg_phase0/dialogue_development_runtime.py';run_root=a.output_root/'run';a.output_root.mkdir(parents=True)
 plan={'schema_version':'1.0','contract_version':'dialogue-development-execution-plan-v1','plan_id':'','status':'prepared_not_authorized','parent_plan_id':base['plan_id'],'parent_plan_sha256':sha256_file(a.base_plan),'cohort':{'cohort_id':cohort['cohort_id'],'sha256':sha256_file(a.cohort)},'query_id':a.query_id,'action':'start','description_sha256':query['description_sha256'],'reference_image_sha256':query['reference_image']['sha256'],'reference_image_for_inference':False,'trajectory_kind':'adaptive_en_ranking','contracts':['dialogue-spanish-accumulation-v1','dialogue-en-cartographic-integration-v1'],'gallery_id':'madrid-50m','maximum_questions':3,'budgets':{'qwen_model_loads':1,'qwen_calls':1,'ct2l_model_loads':1,'ct2l_calls':1,'automatic_retries':0},'gates':{'stable_swap_required':True,'memory_policy':'stable-swap-v2','major_fault_role':'diagnostic_nonblocking','hashes_required':True,'references_permitted':False,'ground_truth_permitted':False,'coordinates_permitted':False,'h38_h61_permitted':False,'vlm_permitted':False},'runtime':{'backend':'f511-ephemeral-sequential-v1','container_image':IMAGE,'container_image_id':IMAGE_ID,'network':'none','read_only_root':True,'project_mount':'read_only','model_mount':'read_only','clip_mount':'read_only','simultaneous_model_residency':False,'qwen_timeout_seconds':300,'ct2l_timeout_seconds':240,'qwen_worker_sha256':sha256_file(qwen_worker),'ct2l_worker_sha256':sha256_file(ct2l_worker),'boundary_sha256':sha256_file(boundary)},'expected_stop':'awaiting_answer_after_question_1','runner_sha256':sha256_file(runner)};plan['plan_id']=f'dialogue-{a.query_id.lower()}-start-plan-sha256-'+hashlib.sha256(canonical_bytes(plan)).hexdigest();write(a.output_root/'plan.json',plan);plan_sha=sha256_file(a.output_root/'plan.json');output_value=run_root.resolve().relative_to(ROOT).as_posix()
 models={'qwen3_8b':('Qwen/Qwen3-8B',QWEN_REVISION,QWEN_MANIFEST),'ct2l':('CrossText2Loc/NewYork-mixed-OSM',CT2L_REVISION,CT2L_CHECKPOINT)}
 for stage,(model_id,revision,artifact) in models.items():
  worker_key='qwen_worker_sha256' if stage=='qwen3_8b' else 'ct2l_worker_sha256';auth={'schema_version':'1.0','contract_version':AUTH_CONTRACT,'authorization_id':f"{plan['plan_id']}-{stage}",'status':'PENDING_OPERATOR_AUTHORIZATION','stage':stage,'approved':False,'approved_by':None,'approved_at_utc':None,'query_id':a.query_id,'action':'start','plan_sha256':plan_sha,'runner_sha256':plan['runner_sha256'],'worker_sha256':plan['runtime'][worker_key],'boundary_sha256':plan['runtime']['boundary_sha256'],'container_image_id':IMAGE_ID,'output_root':output_value,'model_id':model_id,'model_revision':revision,'model_artifact_sha256':artifact,'maximum_model_loads':1,'maximum_calls':1,'automatic_retries':0,'stable_swap_required':True,'memory_policy':'stable-swap-v2','network_permitted':False,'downloads_permitted':False,'ground_truth_permitted':False,'references_permitted':False,'coordinates_permitted':False,'rankings_must_be_frozen_before_ground_truth':True,'h38_h61_permitted':False,'vlm_permitted':False}
  write(a.output_root/f'authorization-{stage}.request.json',auth)
 print(json.dumps({'plan_id':plan['plan_id'],'query_id':a.query_id,'action':'start','authorizations':2,'approved':0,'output':str(a.output_root)}));return 0
if __name__=='__main__':raise SystemExit(main())
