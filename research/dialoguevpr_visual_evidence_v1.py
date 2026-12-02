"""Selección reproducible de evidencia H26 para preguntas visuales, sin GT."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Mapping,Sequence
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import CONTEXT_CONTRACT,POLICY_ID,VisualQuestionPolicyError,digest,reject_forbidden

ALLOWED_GEOMETRY={'camera_inside_candidate','camera_outside_view_compatible'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def build_from_frozen_panel(*,panel:Mapping[str,Any],ranking:Mapping[str,Any],history:Sequence[Mapping[str,Any]],cache_root:Path,f3_features:Mapping[str,Sequence[Mapping[str,Any]]],round_index:int)->tuple[dict[str,Any],dict[str,Any],list[Path]]:
 reject_forbidden(panel);reject_forbidden(history)
 if panel.get('query_id')!='H26' or len(ranking.get('results',[]))!=253 or round_index not in range(3):raise VisualQuestionPolicyError('panel/ranking piloto incompatible')
 ranks={x['candidate_id']:x['rank'] for x in ranking['results']};images_by_candidate={x['candidate_ref']:x for x in panel['images']};eligible=[];excluded=[];used_sequences=set();used_sha=set()
 for candidate in panel['candidates']:
  image=images_by_candidate.get(candidate['candidate_ref']);reasons=[]
  if image is None:reasons.append('missing_image')
  else:
   association=image['association'];metadata=cache_root/'metadata'/f"{image['image_id']}.json";image_path=cache_root/'images'/f"{image['image_id']}.jpg"
   if association.get('classification') not in ALLOWED_GEOMETRY:reasons.append('geometry_not_eligible')
   if association.get('ambiguity_status')!='spatially_unique':reasons.append('spatially_ambiguous')
   if not isinstance(image.get('quality_score'),(int,float)) or image['quality_score']<.5:reasons.append('metadata_quality_below_threshold')
   if not metadata.is_file() or not image_path.is_file() or sha(image_path)!=image['sha256']:reasons.append('cache_integrity_failed')
   if not image.get('sequence_id') or image['sequence_id'] in used_sequences:reasons.append('duplicate_sequence')
   if image['sha256'] in used_sha:reasons.append('duplicate_image_bytes')
  if reasons:excluded.append({'candidate_ref':candidate['candidate_ref'],'candidate_id':candidate['candidate_id'],'reason_codes':reasons});continue
  used_sequences.add(image['sequence_id']);used_sha.add(image['sha256']);eligible.append((candidate,image,image_path))
 if len(eligible)<2:raise VisualQuestionPolicyError('INSUFFICIENT_VISUAL_COVERAGE')
 candidates=[];images=[];candidate_map={};image_map={};candidate_images={};osm_map={};osm_descriptions={};paths=[]
 for index,(candidate,image,image_path) in enumerate(eligible,1):
  ca=f'C{index}';ia=f'I{index}';candidate_map[ca]=candidate['candidate_id'];image_map[ia]=image['image_id'];candidate_images[ca]=[ia];paths.append(image_path);features=[]
  for feature in f3_features.get(candidate['candidate_id'],[]):
   if feature.get('ambiguous'):continue
   for ref in feature.get('source_refs',[]):
    if ref not in osm_map.values():
     oa=f'O{len(osm_map)+1}';osm_map[oa]=ref;osm_descriptions[oa]={'feature':feature['feature'],'candidate_alias':ca,'visibility_claimed':False}
    features.append(feature['feature'])
  candidates.append({'candidate_alias':ca,'candidate_id':candidate['candidate_id'],'ranking_position':ranks[candidate['candidate_id']],'image_aliases':[ia],'osm_feature_families':sorted(set(features))})
  images.append({'image_alias':ia,'image_id':image['image_id'],'sha256':image['sha256'],'size_bytes':image['size_bytes'],'sequence_id':image['sequence_id'],'quality_score':image['quality_score'],'association':{'classification':image['association']['classification'],'ambiguity_status':image['association']['ambiguity_status'],'limitations':image['association']['limitations']},'license':image['license'],'attribution':image['attribution']})
 aliases={'candidates':candidate_map,'images':image_map,'candidate_images':candidate_images,'osm':osm_map,'osm_descriptions':osm_descriptions};context={'schema_version':'1.0','contract_version':CONTEXT_CONTRACT,'context_id':'','policy_id':POLICY_ID,'query_id':'H26','round_index':round_index,'description_original':panel['description_es'],'description_effective':panel['description_es']+' '+' '.join(x.get('answer_literal','') for x in history),'history':[dict(x) for x in history],'question_budget':{'maximum':3,'used':len(history),'remaining':3-len(history)},'ranking':{'ranking_sha256':hashlib.sha256(json.dumps(ranking,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'candidate_count':253,'gallery_id':'madrid-50m','ground_truth_used':False},'candidates':candidates,'images':images,'image_by_alias':{x['image_alias']:x for x in images},'osm_evidence':osm_descriptions,'selection':{'contract_version':'dialoguevpr-visual-evidence-selection-v1','source_panel_id':panel['panel_id'],'policy':'frozen_panel_geometry_unique_quality_0.5_sequence_unique_v1','pixels_used_for_selection':False,'ground_truth_used':False,'rank_scores_sent_to_vlm':False,'excluded':excluded},'provenance':{'reference_images_used':False,'h38_h61_opened':False,'vlm_outputs_used_for_selection':False}};context['context_id']='dialoguevpr-visual-context-sha256-'+digest({k:v for k,v in context.items() if k!='context_id'});return context,aliases,paths
