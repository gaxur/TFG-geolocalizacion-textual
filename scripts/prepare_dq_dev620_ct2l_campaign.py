#!/usr/bin/env python3
"""Prepara campaña CT2L H28-H37 con outputs nuevos y call IDs preservados."""
from __future__ import annotations
import argparse,hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
IDS=('H28','H29','H31','H33','H36','H37')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--readiness-root',type=Path,required=True);p.add_argument('--dq59-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('campaign output existente')
 plan_path=a.readiness_root/'ranking-plan.json'
 if sha(plan_path)!='a80a4302e0da97dcf2d3f42e8b6d98b9192ba63d0cb5dfde415123be7108cd2c':raise SystemExit('ranking plan divergente')
 plan=json.loads(plan_path.read_text());a.output_root.mkdir(parents=True);records=[]
 for index,query_id in enumerate(IDS,1):
  source_plan=a.dq59_root/f'pending/{query_id}/A0-R0/plan.json';source_auth=a.dq59_root/f'pending/{query_id}/A0-R0/authorization-ct2l.request.json';pdoc=json.loads(source_plan.read_text());adoc=json.loads(source_auth.read_text());planned=plan['records'][index-1]
  if planned['query_id']!=query_id or planned['call_id']!=adoc['call']['call_id'] or planned['plan_sha256']!=sha(source_plan) or planned['pending_authorization_sha256']!=sha(source_auth):raise SystemExit(f'identidad plan divergente {query_id}')
  output=Path(pdoc['output_root']);records.append({'query_id':query_id,'order':index,'call_id':adoc['call']['call_id'],'description_sha256':adoc['call']['input_sha256'],'plan_path':str(source_plan),'plan_sha256':sha(source_plan),'pending_authorization_path':str(source_auth),'pending_authorization_sha256':sha(source_auth),'transition_id':pdoc['transition_id'],'output_root':str(output),'output_absent':not output.exists()})
 if not all(row['output_absent'] for row in records):raise SystemExit('algún output predeclarado ya existe')
 manifest={'schema_version':'1.0','contract_version':'dq-dev620-ct2l-campaign-preparation-v2','status':'PREPARED_PENDING_AGGREGATE_AUTHORIZATION','ranking_plan_sha256':sha(plan_path),'ordered_query_ids':list(IDS),'records':records,'historical_plans_reused_byte_exact':True,'outputs_predeclared_and_absent':True,'implementation':{'adapter_sha256':sha(ROOT/'scripts/run_dq_dev53_ct2l_adapter.py'),'worker_sha256':sha(ROOT/'scripts/run_dq_dev57_exhaustive_ct2l_worker.py'),'supervisor_sha256':sha(ROOT/'research/ct2l_supervisor_v3.py'),'publication_helper_sha256':sha(ROOT/'src/tfg_phase0/public_json_artifact.py')},'runtime':{'image':'crosstext2loc-gb10:f511','image_id':'sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72','checkpoint_sha256':'d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d','clip_sha256':'3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02','candidate_id_set_sha256':'c7048b38bf6400e6123a73906967080000162f8dc032cc7094528872cc3eb356','candidate_count':253,'ranking_method':'exhaustive_cosine','tie_break':'candidate_id_ascending'},'budget':{'maximum_calls':6,'maximum_model_loads':6,'automatic_retries':0,'batching':False},'prohibitions':['GT','references','H26','H27','H38_H61','VLM','Qwen_textual','E1','DQ_Pilot']};write(a.output_root/'manifest.json',manifest);request={'schema_version':'1.0','contract_version':'dq-dev620-aggregate-ct2l-authorization-request-v1','status':'PENDING_OPERATOR_AUTHORIZATION','approved':False,'gpu_authorized':False,'manifest_sha256':sha(a.output_root/'manifest.json'),'ranking_plan_sha256':sha(plan_path),'ordered_query_ids':list(IDS),'maximum_calls':6,'maximum_model_loads':6,'automatic_retries':0,'batching':False,'visual_inference_permitted':False};write(a.output_root/'authorization.request.json',request);print(json.dumps({'status':manifest['status'],'manifest_sha256':sha(a.output_root/'manifest.json'),'calls':6},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
