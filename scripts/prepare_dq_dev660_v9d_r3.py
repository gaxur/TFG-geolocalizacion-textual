#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID,MODEL_REVISION,MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_v9d_r3 import POLICY_VERSION,PROMPT_VERSION,build_request
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--contrast-catalogue',type=Path,required=True);p.add_argument('--host',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output DQ-DEV.6.60 preexistente')
 catalogue=json.loads(a.contrast_catalogue.read_text());host=json.loads(a.host.read_text());request=build_request(catalogue=catalogue,original_description=host['description_original'],history=[]);request['model']={'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256};request['validation_context']={'description_original':host['description_original'],'history':[],'ground_truth_used':False};a.output_root.mkdir(parents=True);write(a.output_root/'contrast-catalogue.json',catalogue);write(a.output_root/'request.json',request)
 budget={'maximum_model_loads':1,'maximum_generation_inferences':1,'maximum_new_tokens':384,'automatic_retries':0,'fallback':False,'batching':False};manifest={'schema_version':'1.0','contract_version':'dq-dev660-h27-v9d-r3-preparation-v1','status':'PREPARED_NOT_AUTHORIZED','query_id':'H27','source_contrast_catalogue_sha256':sha(a.contrast_catalogue),'source_host_sha256':sha(a.host),'contrast_catalogue_sha256':sha(a.output_root/'contrast-catalogue.json'),'request_sha256':sha(a.output_root/'request.json'),'contrast_refs':['K1'],'policy_version':POLICY_VERSION,'prompt_version':PROMPT_VERSION,'model':request['model'],'perceptions_reused':3,'perception_inferences':0,'question_generation_owner':'Qwen3-VL-8B','templates_permitted':False,'budget':budget,'effective_budget':{'model_loads':0,'generation_inferences':0},'ground_truth_used':False};write(a.output_root/'manifest.json',manifest)
 auth={'schema_version':'1.0','contract_version':'dq-dev660-h27-v9d-r3-gpu-request-v1','status':'PENDING_EXPLICIT_AUTHORIZATION','approved':False,'gpu_authorized':False,'manifest_sha256':sha(a.output_root/'manifest.json'),'request_sha256':sha(a.output_root/'request.json'),'effective_budget':manifest['effective_budget'],'proposed_budget_not_authorized':budget,'constraints':{'ground_truth_permitted':False,'perception_inferences_permitted':False,'ct2l_permitted':False,'human_answers_permitted':False,'network_permitted':False,'downloads_permitted':False}};write(a.output_root/'authorization.request.json',auth);print(json.dumps({'status':manifest['status'],'sha256':sha(a.output_root/'manifest.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
