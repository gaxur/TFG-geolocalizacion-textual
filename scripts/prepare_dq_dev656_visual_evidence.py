#!/usr/bin/env python3
"""Catálogo CPU de cobertura V9d y campaña mínima H27 ranks 1/2."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID,MODEL_REVISION,MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_v9d import POLICY_ID,POLICY_VERSION,perception_prompt_v9d,perception_schema_v9d
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def verify_asset(cache_root,row):
 path=(cache_root/row['logical_path']).resolve()
 if cache_root.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=row['sha256'] or path.stat().st_size!=row['size_bytes']:raise SystemExit(f"asset divergente: {row['image_id']}")
 return path
def main():
 p=argparse.ArgumentParser();p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output DQ-DEV.6.56 preexistente')
 rankings={'H26':('/tmp/opencode/dq-dev55-a0-recovery-v1/run/ranking.json','592a9d4ba32ca0421d33f73a3b95b9aa725c2ffa0a1cd691e76846beeecff6a7'),'H27':('/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H27/A0-R0/run/ranking.json','ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f'),'H33':('/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H33/A0-R0/run/ranking.json','a27e00b896afcfcdcb25b0c0700a3eb161b5eee6f79d516f1d1d57a401318c90'),'H37':('/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H37/A0-R0/run/ranking.json','8a1f05eaf7683c7de4169f8cddb602cd6dc1a5276cb7c8b94864727eac95647b')}
 ranking_docs={}
 for query_id,(name,expected) in rankings.items():
  path=Path(name)
  if sha(path)!=expected:raise SystemExit(f'ranking {query_id} divergente')
  doc=json.loads(path.read_text());rows=doc.get('results',[])
  if len(rows)!=253 or len({x['candidate_id'] for x in rows})!=253 or [x['rank'] for x in rows]!=list(range(1,254)):raise SystemExit(f'ranking {query_id} no exhaustivo')
  ranking_docs[query_id]=doc
 metadata={}
 for image_id in ('1077819482712344','633353605560805','164032475645528','325716336550397','378139828304502','312040927026540','1103156960095151'):
  row=json.loads((a.cache_root/'metadata'/f'{image_id}.json').read_text());verify_asset(a.cache_root,row);metadata[image_id]=row
 valid_perception_path=Path('/tmp/opencode/dq-dev655-h27-v9d-run-v1/worker/perception/I2/perception.json');valid_perception=json.loads(valid_perception_path.read_text())
 cases=[
  {'query_id':'H26','ranking_status':'exhaustive_253','accepted_candidates':2,'compatible_positive_candidates':0,'status':'REQUIRES_NEW_PERCEPTION','images':['325716336550397','378139828304502'],'limitations':['no_v9d_family_value_perceptions']},
  {'query_id':'H27','ranking_status':'exhaustive_253','accepted_candidates':4,'compatible_positive_candidates':1,'status':'SELECTED_INCREMENTAL_PERCEPTION','images':['1077819482712344','633353605560805','1073198773173279','164032475645528'],'limitations':['rank3_valid_zero_observations','rank12_valid_positive','ranks1_2_not_yet_perceived']},
  {'query_id':'H30','ranking_status':'top100_only','accepted_candidates':0,'compatible_positive_candidates':0,'status':'INELIGIBLE','images':[],'limitations':['no_exhaustive_253','no_d111_d112_panel']},
  {'query_id':'H32','ranking_status':'top100_only','accepted_candidates':0,'compatible_positive_candidates':0,'status':'INELIGIBLE','images':[],'limitations':['no_exhaustive_253','no_d111_d112_panel']},
  {'query_id':'H33','ranking_status':'exhaustive_253','accepted_candidates':1,'compatible_positive_candidates':0,'status':'INSUFFICIENT_ACCEPTED_COVERAGE','images':['312040927026540'],'limitations':['one_accepted_candidate_only']},
  {'query_id':'H34','ranking_status':'top100_only','accepted_candidates':0,'compatible_positive_candidates':0,'status':'INELIGIBLE','images':[],'limitations':['no_exhaustive_253','no_d111_d112_panel']},
  {'query_id':'H35','ranking_status':'top100_only','accepted_candidates':0,'compatible_positive_candidates':0,'status':'INELIGIBLE','images':[],'limitations':['no_exhaustive_253','no_d111_d112_panel']},
  {'query_id':'H37','ranking_status':'exhaustive_253','accepted_candidates':2,'compatible_positive_candidates':0,'status':'REQUIRES_NEW_PERCEPTION','images':['164032475645528','1103156960095151'],'limitations':['no_v9d_family_value_perceptions']},
 ]
 h27=ranking_docs['H27'];by_id={x['candidate_id']:x for x in h27['results']};selected_specs=[('C1','MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0011_C0011','1077819482712344'),('C2','MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0009_C0010','633353605560805')]
 associations={};requests=[]
 a.output_root.mkdir(parents=True)
 for alias,candidate_id,image_id in selected_specs:
  candidate=by_id[candidate_id];asset=metadata[image_id];prompt=perception_prompt_v9d(alias.replace('C','I'));request={'schema_version':'1.0','contract_version':'dialoguevpr-v9d-perception-request-v2','image_alias':alias.replace('C','I'),'image_sha256':asset['sha256'],'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'schema':perception_schema_v9d(),'model':{'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256},'generation':{'do_sample':False,'max_new_tokens':384,'automatic_retries':0}};path=a.output_root/f'{request["image_alias"]}.request.json';write(path,request);requests.append({'image_alias':request['image_alias'],'request_sha256':sha(path),'candidate_alias':alias});associations[request['image_alias']]={'candidate_alias':alias,'candidate_id':candidate_id,'candidate_rank':candidate['rank'],'candidate_score':candidate['cosine_similarity'],'image_id':image_id,'image_sha256':asset['sha256'],'logical_path':asset['logical_path'],'size_bytes':asset['size_bytes'],'d112_final_accept':True,'reuse_status':'requires_perception'}
 reused={'candidate_alias':'C3','candidate_id':'MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0016_C0014','candidate_rank':12,'candidate_score':by_id['MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0016_C0014']['cosine_similarity'],'image_id':'164032475645528','image_sha256':metadata['164032475645528']['sha256'],'perception_path':str(valid_perception_path),'perception_sha256':sha(valid_perception_path),'perception_id':valid_perception['perception_id'],'observations':valid_perception['observations'],'reuse_status':'schema_exact_valid_reuse'}
 catalogue={'schema_version':'1.0','contract_version':'dq-dev656-visual-evidence-catalogue-v1','status':'NO_CONFIRMED_TWO_CANDIDATE_CONTRAST_YET','protocol':{'ground_truth_used':False,'rankings_modified':False,'missing_coverage_is_neutral':True,'incomplete_raw_reused':False,'historical_claims_auto_promoted':False},'cases':cases,'selected_case':'H27','selection_reason':'ranks_1_2_D112_accept_unperceived_plus_rank12_valid_reuse','host_associations':associations,'reused_perceptions':[reused],'confirmed_positive_candidates':1,'contrast_ready':False};write(a.output_root/'catalogue.json',catalogue)
 campaign={'schema_version':'1.0','contract_version':'dq-dev656-h27-v9d-incremental-campaign-v1','status':'PREPARED_NOT_AUTHORIZED','query_id':'H27','perception_requests':requests,'reused_perception_sha256':reused['perception_sha256'],'execution_order':['perception:I1_rank1','perception:I2_rank2','host:combine_with_reused_C3','generation:conditional_if_contrast'],'budget':{'maximum_model_loads':1,'maximum_new_perception_inferences':2,'maximum_generation_inferences':1,'maximum_physical_inferences':3,'maximum_perception_tokens_each':384,'maximum_generation_tokens':384,'maximum_total_new_tokens':1152,'automatic_retries':0,'fallback':False,'batching':False},'effective_authorized_budget':{'model_loads':0,'physical_inferences':0},'generation_request_status':'BLOCKED_PENDING_REAL_CONTRAST','question_generation_owner':'Qwen3-VL-8B','templates_permitted':False,'ground_truth_used':False,'h28_h29_h31_h36_used':False,'h38_h61_opened':False,'i01_i20_used':False};write(a.output_root/'manifest.json',campaign)
 auth={'schema_version':'1.0','contract_version':'dq-dev656-h27-v9d-gpu-request-v1','status':'PENDING_FUTURE_EXPLICIT_AUTHORIZATION','approved':False,'gpu_authorized':False,'manifest_sha256':sha(a.output_root/'manifest.json'),'catalogue_sha256':sha(a.output_root/'catalogue.json'),'effective_budget':{'model_loads':0,'physical_inferences':0},'proposed_budget_not_authorized':campaign['budget'],'constraints':{'ground_truth_permitted':False,'network_permitted':False,'downloads_permitted':False,'other_cases_permitted':False,'ct2l_permitted':False,'human_answers_permitted':False}};write(a.output_root/'authorization.request.json',auth);print(json.dumps({'status':campaign['status'],'manifest_sha256':sha(a.output_root/'manifest.json'),'contrast_ready':False},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
