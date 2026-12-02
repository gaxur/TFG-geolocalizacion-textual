#!/usr/bin/env python3
"""Genera plan y solicitudes no aprobadas para Qwen, CT2L y evaluación."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.dialogue_development import AUTH_CONTRACT,sha256_file
def write(path,value):path.write_bytes(canonical_bytes(value)+b'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output-root ya existe')
 cohort=json.loads(a.cohort.read_text());a.output_root.mkdir(parents=True);runner=ROOT/'scripts/run_dialogue_development.py';plan={'schema_version':'1.0','contract_version':'dialogue-development-execution-plan-v1','plan_id':'','status':'prepared_not_authorized','cohort':{'cohort_id':cohort['cohort_id'],'sha256':sha256_file(a.cohort),'query_count':len(cohort['queries'])},'contracts':['dialogue-spanish-accumulation-v1','dialogue-en-cartographic-integration-v1'],'trajectory_modes':['paired_frozen','adaptive_en_ranking'],'gallery_id':'madrid-50m','maximum_questions':3,'budgets':{'qwen_model_loads':1,'qwen_calls':64,'ct2l_model_loads':1,'ct2l_calls':96,'automatic_retries':0},'gates':{'stable_swap_required':True,'hashes_required':True,'references_forbidden_until_rankings_frozen':True,'h38_h61_permitted':False,'vlm_permitted':False},'metrics':['Recall@1/5/10_if_exact','GeoRecall@1/5/10','top1_distance','minimum_distance_top_k','reference_rank','round_change','Jaccard@10'],'runner_sha256':sha256_file(runner)};plan['plan_id']='dialogue-development-plan-sha256-'+hashlib.sha256(canonical_bytes(plan)).hexdigest();write(a.output_root/'plan.json',plan)
 for stage in ('qwen3_8b','ct2l','post_freeze_evaluation'):
  output=(a.output_root/'run').resolve()
  try:output_value=output.relative_to(ROOT).as_posix()
  except ValueError:raise ValueError('output-root debe estar dentro del proyecto')
  auth={'schema_version':'1.0','contract_version':AUTH_CONTRACT,'authorization_id':f"{plan['plan_id']}-{stage}",'status':'PENDING_OPERATOR_AUTHORIZATION','stage':stage,'approved':False,'approved_by':None,'approved_at_utc':None,'plan_sha256':'PENDING_AFTER_PLAN_PUBLICATION','runner_sha256':plan['runner_sha256'],'output_root':output_value,'maximum_model_loads':1 if stage!='post_freeze_evaluation' else 0,'maximum_calls':plan['budgets']['qwen_calls' if stage=='qwen3_8b' else 'ct2l_calls'] if stage!='post_freeze_evaluation' else 1,'automatic_retries':0,'stable_swap_required':stage!='post_freeze_evaluation','network_permitted':False,'downloads_permitted':False,'ground_truth_permitted':stage=='post_freeze_evaluation','rankings_must_be_frozen_before_ground_truth':True,'h38_h61_permitted':False,'vlm_permitted':False}
  write(a.output_root/f'authorization-{stage}.request.json',auth)
 digest=sha256_file(a.output_root/'plan.json')
 for path in a.output_root.glob('authorization-*.request.json'):
  value=json.loads(path.read_text());value['plan_sha256']=digest;write(path,value)
 print(json.dumps({'plan_id':plan['plan_id'],'authorizations':3,'approved':0,'output':str(a.output_root)}));return 0
if __name__=='__main__':raise SystemExit(main())
