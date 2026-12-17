#!/usr/bin/env python3
"""Materializa un package V9b pendiente desde material NDEV nuevo; cero modelos."""
from __future__ import annotations
from importlib import import_module
import argparse,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID,MODEL_REVISION,MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_v9b import POLICY_ID,POLICY_VERSION,PROMPT_VERSION
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
from src.tfg_phase0.question_policy import canonical

VisualContextBuilderV9b = import_module("fases.05_experimentos.DialogueVPR.visual_question_runtime_v9b").VisualContextBuilderV9b
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--query-id',required=True);p.add_argument('--description',required=True);p.add_argument('--ranking',type=Path,required=True);p.add_argument('--accepted-evidence',type=Path,required=True);p.add_argument('--f3-features',type=Path,required=True);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if not re.fullmatch(r'NDEV-[A-Z0-9_-]+',a.query_id):raise SystemExit('V9b requiere query_id NDEV nuevo; H-series prohibida')
 if a.output_root.exists():raise SystemExit('output V9b ya existe')
 ranking=json.loads(a.ranking.read_text());ranking['query_id']=a.query_id;accepted=json.loads(a.accepted_evidence.read_text());features=json.loads(a.f3_features.read_text());builder=VisualContextBuilderV9b(accepted_by_candidate=accepted,cache_root=a.cache_root,f3_features=features);bundle=builder(original_description=a.description,literal_history=[],ranking=ranking,stage='E0',remaining_questions=3)
 package=a.output_root/'package';package.mkdir(parents=True)
 for name,doc in (('context.json',bundle['context']),('aliases.json',bundle['aliases']),('decision-schema.json',bundle['schema']),('cache-manifest.json',bundle['cache_manifest']),('selection-audit.json',bundle['selection_audit'])):write(package/name,doc)
 request={'schema_version':'1.0','contract_version':'dialoguevpr-qwen3-vl-question-request-v9b','request_id':'','policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'context_id':bundle['context']['context_id'],'ranking_sha256':bundle['context']['ranking']['ranking_sha256'],'prompt_version':PROMPT_VERSION,'prompt':bundle['prompt'],'prompt_sha256':bundle['prompt_sha256'],'generation':{'do_sample':False,'max_new_tokens':512,'automatic_retries':0},'model':{'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256},'images':[{'image_alias':row['image_alias'],'sha256':row['sha256'],'size_bytes':row['size_bytes']} for row in bundle['context']['images']],'constraints':{'ground_truth_used':False,'h38_h61_opened':False,'ranking_modified':False,'human_answers':0,'qwen_text_calls':0,'ct2l_calls':0}}
 request['request_id']='dialoguevpr-v9b-request-sha256-'+hashlib.sha256(canonical({k:v for k,v in request.items() if k!='request_id'})).hexdigest();write(package/'request.json',request)
 files={'request_sha256':package/'request.json','context_sha256':package/'context.json','aliases_sha256':package/'aliases.json','schema_sha256':package/'decision-schema.json','cache_manifest_sha256':package/'cache-manifest.json','worker_sha256':ROOT/'scripts/qwen3_vl_visual_question_worker_v12.py','worker_support_sha256':ROOT/'research/dialoguevpr_visual_worker_v12.py','grounding_policy_sha256':ROOT/'research/dialoguevpr_visual_v9b.py','outcome_policy_sha256':ROOT/'src/tfg_phase0/question_policy_outcome_v2.py'}
 profile={'schema_version':'1.0','contract_version':'dialoguevpr-qwen3-vl-visual-profile-v12','profile_id':f'dq-dev643-{a.query_id.casefold()}','status':'PENDING_NEW_EXPLICIT_AUTHORIZATION','approved':False,'gpu_inference_permitted':False,'policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'model':request['model'],'generation':{'do_sample':False,'max_new_tokens':512,'automatic_retries':0,'attention':'sdpa','dtype':'bfloat16'},**{key:sha(path) for key,path in files.items()}};write(package/'profile.json',profile)
 pending={'schema_version':'1.0','contract_version':'dq-dev643-v9b-pilot-authorization-request-v1','status':'PENDING_NEW_EXPLICIT_AUTHORIZATION','approved':False,'gpu_authorized':False,'profile_sha256':sha(package/'profile.json'),'request_sha256':sha(package/'request.json'),'maximum_calls':0,'maximum_model_loads':0,'maximum_physical_inferences':0,'automatic_retries':0,'fallback_permitted':False,'proposed_future_limits_not_authorized':{'maximum_calls':1,'maximum_model_loads':1,'maximum_new_tokens':512}};write(a.output_root/'authorization.request.json',pending)
 manifest={'schema_version':'1.0','contract_version':'dq-dev643-v9b-pilot-preparation-v1','status':'PREPARED_NOT_AUTHORIZED' if bundle.get('pre_model_decision') is None else 'PRE_MODEL_ABSTENTION','query_id':a.query_id,'ranking_sha256':sha(a.ranking),'package':{path.name:sha(path) for path in sorted(package.iterdir())},'authorization_request_sha256':sha(a.output_root/'authorization.request.json'),'selection_status':bundle['selection_audit']['status'],'pre_model_decision':bundle.get('pre_model_decision'),'models_loaded':0,'physical_inferences':0,'cuda_initialized':False,'ground_truth_used':False,'h38_h61_opened':False};write(a.output_root/'manifest.json',manifest);print(json.dumps({'status':manifest['status'],'manifest_sha256':sha(a.output_root/'manifest.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
