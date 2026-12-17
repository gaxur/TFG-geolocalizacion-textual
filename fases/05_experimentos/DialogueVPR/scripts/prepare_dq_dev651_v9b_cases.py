#!/usr/bin/env python3
"""Convierte H29/H36 V7 a V9b filtrando grounding incompatible, sin GT."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID,MODEL_REVISION,MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_v9b import FEATURE_OSM_FAMILIES,POLICY_ID,POLICY_VERSION,PROMPT_VERSION,build_prompt_v9b,schema_v9b
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
from src.tfg_phase0.question_policy import canonical
ROOT=Path(__file__).resolve().parents[4]
CASES={'H29':'8fd71a60a3dbd23ab8a9d799e52d3cb3cb86949eddf9f7d42496e67d0ec45fa7','H36':'66cfc3bbc97547ee4a27156c7845a12c5b98ffa8110614c5c342e568573fa30b'}
ALLOWED=set().union(*FEATURE_OSM_FAMILIES.values())-{'commercial','fixed_signage'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def filtered_aliases(old):
 descriptions={key:value for key,value in old['osm_descriptions'].items() if value['feature'] in ALLOWED and value['candidate_alias'] in old['candidates']}
 osm={key:old['osm'][key] for key in descriptions}
 return {**old,'osm':osm,'osm_descriptions':descriptions}
def prepare_case(query_id,v7_root,ranking_path,cache_root,output_root):
 expected=CASES[query_id]
 if sha(ranking_path)!=expected:raise SystemExit(f'ranking {query_id} divergente')
 ranking=json.loads(ranking_path.read_text());rows=ranking.get('results',[])
 if len(rows)!=253 or [x.get('rank') for x in rows]!=list(range(1,254)):raise SystemExit(f'ranking {query_id} no exhaustivo')
 old=json.loads((v7_root/'context.json').read_text());source_aliases=json.loads((v7_root/'aliases.json').read_text());aliases=filtered_aliases(source_aliases);cache=json.loads((v7_root/'cache-manifest.json').read_text())
 if old.get('query_id')!=query_id or len(old['candidates'])<2 or max(x['ranking_position'] for x in old['candidates'])>20:raise SystemExit(f'panel {query_id} no plausible')
 if len(set(aliases['candidates'].values()))!=len(aliases['candidates']) or len(set(aliases['images'].values()))!=len(aliases['images']):raise SystemExit(f'aliases {query_id} duplicados')
 for alias,asset in cache['assets'].items():
  path=(cache_root/asset['logical_path']).resolve()
  if cache_root.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=asset['sha256'] or path.stat().st_size!=asset['size_bytes']:raise SystemExit(f'asset {query_id}/{alias} divergente')
 candidates=[]
 for row in old['candidates']:
  families=sorted({value['feature'] for value in aliases['osm_descriptions'].values() if value['candidate_alias']==row['candidate_alias']})
  candidates.append({**row,'osm_feature_families':families})
 images=[]
 for row in old['images']:
  association=row['association'];images.append({'image_alias':row['image_alias'],'image_id':row['image_id'],'sha256':row['sha256'],'size_bytes':row['size_bytes'],'sequence_id':None,'geometry_compatibility':'supported' if association.get('classification')=='camera_inside_candidate' else 'limited','evidence_role':'historical_d112_final_accept','limitations':['proxy_perspective_not_user_perspective','absence_is_not_evidence_of_absence','historical_development_evidence']})
 context={'schema_version':'1.0','contract_version':'dialoguevpr-visual-question-context-v9b','context_id':'','policy_id':POLICY_ID,'query_id':query_id,'stage':'E0','round_index':0,'description_original':old['description_original'],'history':[],'question_budget':{'maximum':3,'used':0,'remaining':3},'ranking':{'ranking_sha256':expected,'candidate_count':253,'gallery_id':'madrid-50m','ground_truth_used':False,'ranking_modified':False,'full_ranking_stored_separately':True},'candidates':candidates,'images':images,'selection':{'contract_version':'historical-v7-to-v9b-selection-v2','policy':'frozen_top20_score_derived_D112_accepted','selected_window':20,'minimum_met':True,'preferred_met':len(candidates)>=4,'ranking_modified':False,'scores_sent_to_model':False,'pixels_used_for_selection':False,'additional_images_selected_after_generation':False,'trace':[{'source':'dq-dev622-v7-campaign-v4','d112_final_accept':True,'plausibility':'ct2l_rank_le_20'}]},'constraints':{'hard_candidate_exclusion':False,'absence_is_not_evidence_of_absence':True,'proxy_perspective_equals_user_perspective':False,'ground_truth_used':False,'h28_used':False,'h38_h61_opened':False,'i01_i20_used':False,'historical_development_only':True,'commercial_osm_removed':True}}
 context['context_id']='dialoguevpr-visual-context-v9b-sha256-'+hashlib.sha256(canonical({k:v for k,v in context.items() if k!='context_id'})).hexdigest();schema=schema_v9b(aliases);prompt=build_prompt_v9b(context,aliases);package=output_root/'package';package.mkdir(parents=True)
 selection={'status':'SUFFICIENT_VISUAL_COVERAGE','selected_window':20,'minimum_met':True,'preferred_met':len(candidates)>=4,'selected':[{'candidate_id':aliases['candidates'][c['candidate_alias']],'rank':c['ranking_position'],'image_id':aliases['images'][c['image_aliases'][0]]} for c in candidates],'trace':[{'historical_source':'DQ-DEV.6.22/D112','ranking_modified':False,'ground_truth_used':False,'scores_sent_to_model':False}]}
 for name,doc in [('context.json',context),('aliases.json',aliases),('decision-schema.json',schema),('cache-manifest.json',{'contract_version':'freetext-v1-visual-cache-manifest-v9b','assets':cache['assets']}),('selection-audit.json',selection)]:write(package/name,doc)
 request={'schema_version':'1.0','contract_version':'dialoguevpr-qwen3-vl-question-request-v9b','request_id':'','policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'context_id':context['context_id'],'ranking_sha256':expected,'prompt_version':PROMPT_VERSION,'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'generation':{'do_sample':False,'max_new_tokens':512,'automatic_retries':0},'model':{'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256},'images':[{'image_alias':x['image_alias'],'sha256':x['sha256'],'size_bytes':x['size_bytes']} for x in images],'constraints':{'ground_truth_used':False,'h28_used':False,'h38_h61_opened':False,'i01_i20_used':False,'ranking_modified':False,'human_answers':0,'qwen_text_calls':0,'ct2l_calls':0}}
 request['request_id']='dialoguevpr-v9b-request-sha256-'+hashlib.sha256(canonical({k:v for k,v in request.items() if k!='request_id'})).hexdigest();write(package/'request.json',request)
 files={'request_sha256':package/'request.json','context_sha256':package/'context.json','aliases_sha256':package/'aliases.json','schema_sha256':package/'decision-schema.json','cache_manifest_sha256':package/'cache-manifest.json','worker_sha256':ROOT/'scripts/qwen3_vl_visual_question_worker_v12.py','worker_support_sha256':ROOT/'research/dialoguevpr_visual_worker_v12.py','grounding_policy_sha256':ROOT/'research/dialoguevpr_visual_v9b.py','outcome_policy_sha256':ROOT/'src/tfg_phase0/question_policy_outcome_v2.py'}
 profile={'schema_version':'1.0','contract_version':'dialoguevpr-qwen3-vl-visual-profile-v12','profile_id':f'dq-dev651-{query_id.casefold()}-v9b','status':'PENDING_EXPLICIT_DQ_DEV651_AUTHORIZATION','approved':False,'gpu_inference_permitted':False,'policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'model':request['model'],'generation':{'do_sample':False,'max_new_tokens':512,'automatic_retries':0,'attention':'sdpa','dtype':'bfloat16'},**{key:sha(path) for key,path in files.items()}};write(package/'profile.json',profile)
 manifest={'schema_version':'1.0','contract_version':'dq-dev651-v9b-case-preparation-v1','status':'PREPARED_NOT_AUTHORIZED','query_id':query_id,'scientific_classification':'historical_development_exploratory','ranking_sha256':expected,'source_context_sha256':sha(v7_root/'context.json'),'source_aliases_sha256':sha(v7_root/'aliases.json'),'filtered_aliases_sha256':sha(package/'aliases.json'),'source_cache_manifest_sha256':sha(v7_root/'cache-manifest.json'),'package':{x.name:sha(x) for x in sorted(package.iterdir())},'candidate_count':len(candidates),'image_count':len(images),'maximum_rank':max(x['ranking_position'] for x in candidates),'commercial_osm_removed':True,'osm_alias_count_before':len(source_aliases['osm']),'osm_alias_count_after':len(aliases['osm']),'approved':False,'gpu_authorized':False,'effective_budget':{'model_loads':0,'inferences':0},'ground_truth_used':False,'h28_used':False};write(output_root/'manifest.json',manifest)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-root',type=Path,required=True);p.add_argument('--ranking-root',type=Path,required=True);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output DQ-DEV.6.51 preexistente')
 a.output_root.mkdir(parents=True)
 for query_id in ('H29','H36'):
  prepare_case(query_id,a.source_root/query_id,a.ranking_root/query_id/'A0-R0/run/ranking.json',a.cache_root,a.output_root/query_id)
 campaign={'schema_version':'1.0','contract_version':'dq-dev651-v9b-campaign-preparation-v1','status':'PREPARED_NOT_AUTHORIZED','ordered_query_ids':['H29','H36'],'records':[{'query_id':q,'manifest_sha256':sha(a.output_root/q/'manifest.json'),'profile_sha256':sha(a.output_root/q/'package/profile.json'),'request_sha256':sha(a.output_root/q/'package/request.json')} for q in ('H29','H36')],'budget':{'maximum_model_loads':1,'maximum_inferences':2,'maximum_calls_per_query':1,'maximum_new_tokens':512,'automatic_retries':0,'fallback':False,'batching':False},'effective_budget':{'model_loads':0,'inferences':0},'ground_truth_used':False,'h28_used':False,'h38_h61_opened':False,'i01_i20_used':False};write(a.output_root/'manifest.json',campaign);print(json.dumps({'status':campaign['status'],'sha256':sha(a.output_root/'manifest.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
