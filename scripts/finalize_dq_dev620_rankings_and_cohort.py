#!/usr/bin/env python3
"""Valida seis rankings y congela cohorte V7 con criterios objetivos."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
import sys;sys.path.insert(0,str(ROOT))
from research.ct2l_supervisor_v3 import validate_ranking
from research.dialogue_visual_generative_v1 import build_cached_visual_context
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
ALLOWED={'camera_inside_candidate','camera_outside_view_compatible'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--catalog',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('finalization output existente')
 manifest=json.loads((a.campaign_root/'manifest.json').read_text());run=json.loads((a.campaign_root/'campaign-run.json').read_text());catalog=json.loads(a.catalog.read_text());inventory=json.loads(a.inventory.read_text());inv={str(x['image_id']):x for x in inventory['images']};a.output_root.mkdir(parents=True);ranking_records=[];cohort_records=[]
 run_by={x['query_id']:x for x in run['records']}
 for row in manifest['records']:
  query_id=row['query_id'];plan_path=Path(row['plan_path']);plan=json.loads(plan_path.read_text());auth_path=a.campaign_root/'authorizations'/query_id/'authorization.approved.json';ranking_path=Path(plan['output_root'])/'ranking.json';supervisor_path=Path(plan['output_root'])/'supervisor.json';status='INVALID';validation=None;reasons=[]
  if not ranking_path.is_file():reasons.append('ranking_missing')
  else:
   try:validation=validate_ranking(json.loads(ranking_path.read_text()),call_id=row['call_id'],expected_candidate_set_sha256=plan['candidate_universe']['candidate_id_set_sha256']);status='VALID'
   except Exception as error:reasons.append(f'{type(error).__name__}:{error}')
  ranking_records.append({'query_id':query_id,'call_id':row['call_id'],'description_sha256':row['description_sha256'],'status':status,'ranking_path':str(ranking_path),'ranking_sha256':sha(ranking_path) if ranking_path.is_file() else None,'supervisor_sha256':sha(supervisor_path) if supervisor_path.is_file() else None,'authorization_sha256':sha(auth_path),'latency_ms':run_by.get(query_id,{}).get('duration_ms'),'validation':validation,'reasons':reasons})
  if status!='VALID':cohort_records.append({'query_id':query_id,'status':'EXCLUDED','reason_codes':['ranking_invalid'], 'eligible_evidence':[]});continue
  source=plan['retrieval_input']['text'];ranking=json.loads(ranking_path.read_text());context=build_cached_visual_context(session_id=f'dq-dev620-{query_id}-selection',iteration=0,description_original=source,description_effective=source,history=[],ranking=ranking,catalog=catalog,inventory=inventory,cache_root=a.cache_root,reserve_size=20,panel_candidates=4,protected_count=3,maximum_images=4,maximum_images_per_candidate=1,maximum_radius_m=100.0);associations={x['image_id']:x for x in context['associations']};candidate_by_image={image:c for c in context['candidates'] for image in c['selected_image_ids']};eligible=[];excluded=[];sequences=set();hashes=set()
  for image in context['images']:
   image_id=image['image_id'];association=associations[image_id];metadata=inv[image_id];reason=[]
   if association['ambiguity_status']!='spatially_unique':reason.append('spatially_ambiguous')
   if association['classification'] not in ALLOWED:reason.append('ineligible_geometry')
   if not isinstance(metadata.get('quality_score'),(int,float)) or metadata['quality_score']<.5:reason.append('quality_metadata_below_threshold')
   if metadata.get('sequence_id') in sequences:reason.append('duplicate_sequence')
   if image['sha256'] in hashes:reason.append('duplicate_image_bytes')
   image_path=a.cache_root/image['logical_path']
   if not image_path.is_file() or sha(image_path)!=image['sha256']:reason.append('cache_integrity_failure')
   if reason:excluded.append({'candidate_id':association['candidate_id'],'image_id':image_id,'reason_codes':reason});continue
   sequences.add(metadata['sequence_id']);hashes.add(image['sha256']);candidate=candidate_by_image[image_id];eligible.append({'candidate_id':candidate['candidate_id'],'ct2l_rank':candidate['ct2l_rank'],'image_id':image_id,'image_sha256':image['sha256'],'sequence_id':metadata['sequence_id'],'quality_score':metadata['quality_score'],'association':association['classification']})
  selected=len(eligible)>=2;cohort_records.append({'query_id':query_id,'status':'ELIGIBLE' if selected else 'EXCLUDED','reason_codes':[] if selected else ['insufficient_visual_coverage'],'ranking_sha256':sha(ranking_path),'eligible_evidence':eligible,'excluded_evidence':excluded,'selection_protocol':context['protocol']})
 rankings={'schema_version':'1.0','contract_version':'dq-dev620-frozen-rankings-manifest-v1','status':'ALL_VALID' if all(x['status']=='VALID' for x in ranking_records) else 'PARTIAL_OR_INVALID','candidate_count':253,'ranking_method':'exhaustive_cosine','model':{'model_id':'CrossText2Loc/NewYork-mixed-OSM','revision':'6910d2747a94fbe985309bde60cd4732bcbbf50f','checkpoint_sha256':'d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d'},'catalog':{'gallery_id':'madrid-50m','candidate_id_set_sha256':'c7048b38bf6400e6123a73906967080000162f8dc032cc7094528872cc3eb356','catalog_sha256':sha(a.catalog)},'records':ranking_records,'ground_truth_used':False,'scores_modified':False};write(a.output_root/'rankings-manifest.json',rankings)
 eligible_ids=[x['query_id'] for x in cohort_records if x['status']=='ELIGIBLE'];cohort={'schema_version':'1.0','contract_version':'dq-dev620-v7-frozen-cohort-v1','status':'READY' if eligible_ids else 'EMPTY','denominator_query_ids':[x['query_id'] for x in cohort_records],'eligible_query_ids':eligible_ids,'records':cohort_records,'selection_criteria':['ranking_complete_253_and_hash_valid','at_least_two_cached_images','at_least_two_spatially_unique_associations','allowed_geometry','distinct_image_sha256','distinct_sequence_id','quality_metadata_at_least_0_5','cache_integrity'],'selection_by_question_difficulty':False,'ground_truth_used':False,'h38_h61_opened':False};write(a.output_root/'cohort.json',cohort)
 protocol={'schema_version':'1.0','contract_version':'dq-dev620-v7-visual-protocol-v1','status':'PREPARED_PENDING_SEPARATE_VISUAL_AUTHORIZATION' if eligible_ids else 'BLOCKED_EMPTY_COHORT','rankings_manifest_sha256':sha(a.output_root/'rankings-manifest.json'),'cohort_sha256':sha(a.output_root/'cohort.json'),'ordered_query_ids':eligible_ids,'denominator_query_ids':cohort['denominator_query_ids'],'gpu_budget':{'maximum_calls':len(eligible_ids),'maximum_model_loads':len(eligible_ids),'calls_per_query':1,'automatic_retries':0,'fallback':False,'maximum_new_tokens':512},'review':'independent_perceptual_without_gt','metrics':['ask','stop','abstain','technical_failure','structurally_valid_ask','semantically_safe_ask','answerable_ask','potentially_discriminative_ask','temporary_only_ask','correct_grounding'],'prohibitions':['H26','H27','H38_H61','GT','responses_human','E1','DQ_Pilot','automatic_retry']};write(a.output_root/'visual-protocol.json',protocol);summary={'schema_version':'1.0','contract_version':'dq-dev620-finalization-manifest-v1','decision':'V7_COHORT_READY_FOR_VISUAL_AUTHORIZATION' if rankings['status']=='ALL_VALID' and eligible_ids else 'V7_COHORT_PARTIALLY_READY' if eligible_ids else 'V7_COHORT_FAILED_VALIDATION','rankings_manifest_sha256':sha(a.output_root/'rankings-manifest.json'),'cohort_sha256':sha(a.output_root/'cohort.json'),'visual_protocol_sha256':sha(a.output_root/'visual-protocol.json'),'denominator':len(cohort_records),'valid_rankings':sum(x['status']=='VALID' for x in ranking_records),'eligible_queries':len(eligible_ids),'visual_inferences':0};write(a.output_root/'manifest.json',summary);print(json.dumps(summary,sort_keys=True));return 0 if rankings['status']=='ALL_VALID' else 2
if __name__=='__main__':raise SystemExit(main())
