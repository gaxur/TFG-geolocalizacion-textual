"""Selector adaptativo V9a sobre evidencia D112 aceptada y caché existente."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Mapping,Sequence
from src.tfg_phase0.question_policy import canonical
WINDOWS=(10,20,50)
class VisualEvidenceV9aError(ValueError):pass
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def audit_coverage(*,ranking:Mapping[str,Any],inventory_by_candidate:Mapping[str,Sequence[Mapping[str,Any]]],accepted_by_candidate:Mapping[str,Mapping[str,Any]]):
 records=[]
 for row in ranking['results']:
  inv=list(inventory_by_candidate.get(row['candidate_id'],()));accepted=accepted_by_candidate.get(row['candidate_id']);records.append({'rank':row['rank'],'candidate_id':row['candidate_id'],'inventory_available':bool(inv),'inventory_count':len(inv),'cached_count':sum(x.get('cache_status')=='cached_verified' for x in inv),'verified_count':sum(x.get('human_reviewed') is True for x in inv),'accepted':accepted is not None,'rejected_count':sum(x.get('review_status')=='reject' for x in inv),'not_evaluated_count':sum(x.get('review_status') in {None,'not_reviewed'} for x in inv)})
 return {'schema_version':'1.0','contract_version':'visual-v9a-coverage-audit-v1','ranking_sha256':hashlib.sha256(canonical(ranking)).hexdigest(),'windows':{str(k):{'candidates':k,'with_inventory':sum(x['inventory_available'] for x in records[:k]),'with_cached':sum(x['cached_count']>0 for x in records[:k]),'with_verified':sum(x['verified_count']>0 for x in records[:k]),'accepted':sum(x['accepted'] for x in records[:k]),'rejected_views':sum(x['rejected_count'] for x in records[:k]),'not_evaluated_views':sum(x['not_evaluated_count'] for x in records[:k])} for k in WINDOWS},'records':records,'absence_semantics':'not_in_inventory_is_not_provider_absence'}
def select_adaptive_v9a(*,ranking:Mapping[str,Any],accepted_by_candidate:Mapping[str,Mapping[str,Any]],cache_root:Path,preferred:int=4,minimum:int=2):
 if len(ranking.get('results',[]))!=253:raise VisualEvidenceV9aError('ranking no exhaustivo')
 traces=[]
 for k in WINDOWS:
  selected=[];images=set();sequences=set();considered=[]
  for row in ranking['results'][:k]:
   evidence=accepted_by_candidate.get(row['candidate_id']);reasons=[]
   if evidence is None:reasons.append('no_accepted_evidence')
   else:
    path=cache_root/evidence['logical_path']
    if evidence is not None and (not path.is_file() or path.is_symlink() or sha(path)!=evidence['image_sha256']):reasons.append('cache_integrity_failure')
    if evidence is not None and evidence['image_sha256'] in images:reasons.append('duplicate_image')
    if evidence is not None and evidence.get('sequence_id') in sequences:reasons.append('duplicate_sequence')
    if evidence is not None and evidence.get('geometry_compatibility') not in {'supported','limited'}:reasons.append('geometry_not_accepted')
   use=not reasons and len(selected)<preferred
   if use:selected.append({'rank':row['rank'],'candidate_id':row['candidate_id'],**dict(evidence)});images.add(evidence['image_sha256']);sequences.add(evidence.get('sequence_id'))
   considered.append({'rank':row['rank'],'candidate_id':row['candidate_id'],'selected':use,'reason_codes':reasons or ([] if use else ['preferred_capacity_reached'])})
  traces.append({'top_k':k,'selected':len(selected),'considered':considered})
  if len(selected)>=preferred:return {'status':'READY_FOR_ASK_OR_MODEL_ABSTENTION','selected_window':k,'selected':selected,'trace':traces,'minimum_met':True,'preferred_met':True,'ranking_modified':False}
  if k==WINDOWS[-1]:
   status='READY_FOR_ASK_OR_MODEL_ABSTENTION' if len(selected)>=minimum else 'INSUFFICIENT_VISUAL_COVERAGE'
   return {'status':status,'selected_window':k,'selected':selected,'trace':traces,'minimum_met':len(selected)>=minimum,'preferred_met':False,'ranking_modified':False}
