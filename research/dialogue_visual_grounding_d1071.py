"""Criterios humanos D107.1 para grounding y discriminación visual."""
from __future__ import annotations
from typing import Any,Mapping

class GroundingReviewError(ValueError):pass
EVIDENCE_STATES={"visible","verified_absent","unverifiable","occluded","contradictory"}
RELIABILITY={"sufficient","limited","insufficient"}
DISCRIMINATION_BASES={"presence_vs_verified_absence","different_spatial_relation","different_visual_attribute","reliable_contradiction","shared_evidence_not_discriminative","none","unverifiable"}

def _validate_image_rows(rows:list[Mapping[str,Any]])->None:
 if len(rows)!=2 or {row.get('image_ref') for row in rows}!={'I1','I2'}:raise GroundingReviewError('se requieren I1 e I2')
 for row in rows:
  if row.get('evidence_state') not in EVIDENCE_STATES or row.get('reliability') not in RELIABILITY or row.get('spatial_answerability') not in {'supported','unsupported','unverifiable'}:raise GroundingReviewError('estado visual incompleto')
  if row['evidence_state']=='verified_absent' and row['reliability']!='sufficient':raise GroundingReviewError('ausencia no verificable no puede declararse ausencia')
  if row['evidence_state'] in {'unverifiable','occluded'} and row.get('absence_claimed') is not False:raise GroundingReviewError('no verificable convertido en ausencia')
  if row['evidence_state']=='contradictory' and (row['reliability']!='sufficient' or not row.get('contradiction_description')):raise GroundingReviewError('contradicción sin fiabilidad suficiente')

def validate_review(review:Mapping[str,Any],package:Mapping[str,Any])->dict[str,Any]:
 parent_id=(package.get('parent') or {}).get('package_id',package.get('parent_package_id'))
 if review.get('package_id')!=package.get('package_id') or review.get('parent_package_id')!=parent_id:raise GroundingReviewError('review no pertenece al package D107.1')
 if review.get('ground_truth_used') is not False or review.get('blindness')!={'ground_truth_visible':False,'ranking_scores_visible':False,'candidate_real_ids_visible':False,'other_review_visible':False}:raise GroundingReviewError('review contaminada')
 if review.get('status')=='pending':
  if review.get('decision')!='pending' or review.get('reviewer_pseudonym') is not None or review.get('reviewed_at_utc') is not None:raise GroundingReviewError('pending contiene decisión humana')
  return dict(review)
 if review.get('status')!='reviewed' or not review.get('reviewer_pseudonym') or not review.get('reviewed_at_utc') or not review.get('justification_es'):raise GroundingReviewError('review terminal incompleta')
 rows=list(review.get('image_reviews',[]));_validate_image_rows(rows)
 question_type=review.get('question_type');basis=review.get('discrimination_basis');discrimination=review.get('candidate_discrimination');answerability=review.get('user_answerable_in_situ');presupposition=review.get('presupposition_safe');sufficiency=review.get('evidence_sufficiency');decision=review.get('decision')
 if question_type not in {'spatial_location','presence_absence','visual_attribute','spatial_relation','other'} or basis not in DISCRIMINATION_BASES or discrimination not in {'supported','unsupported','unverifiable'} or answerability not in {'yes','no','uncertain'} or presupposition not in {'pass','fail','uncertain'} or sufficiency not in {'sufficient','insufficient','unverifiable'}:raise GroundingReviewError('checks globales incompletos')
 visible=[row for row in rows if row['evidence_state']=='visible'];absent=[row for row in rows if row['evidence_state']=='verified_absent'];shared=len(visible)==2 and all(row.get('feature_signature') for row in visible) and len({row['feature_signature'] for row in visible})==1
 if basis=='presence_vs_verified_absence' and not (len(visible)==1 and len(absent)==1):raise GroundingReviewError('base presencia/ausencia no acreditada')
 if basis=='different_spatial_relation' and not (len(visible)>=1 and any(row['spatial_answerability']=='supported' and row.get('observed_relation') for row in visible)):raise GroundingReviewError('relación espacial no acreditada')
 if basis=='reliable_contradiction' and not any(row['evidence_state']=='contradictory' and row['reliability']=='sufficient' for row in rows):raise GroundingReviewError('contradicción fiable ausente')
 if shared and discrimination=='supported' and basis not in {'different_spatial_relation','different_visual_attribute'}:raise GroundingReviewError('objeto compartido no demuestra discriminación')
 if any(row['evidence_state'] in {'unverifiable','occluded'} for row in rows) and basis=='presence_vs_verified_absence':raise GroundingReviewError('no verificable usado como ausencia')
 if decision in {'accept','accept_transformed'}:
  if discrimination!='supported' or answerability!='yes' or presupposition!='pass' or sufficiency!='sufficient':raise GroundingReviewError('aceptación sin criterios globales')
  if basis in {'none','unverifiable','shared_evidence_not_discriminative'}:raise GroundingReviewError('aceptación sin base discriminativa')
  if question_type=='spatial_location' and not any(row['spatial_answerability']=='supported' and row.get('observed_relation') for row in rows):raise GroundingReviewError('pregunta espacial no respondible con evidencia')
 elif decision not in {'reject','unresolved'}:raise GroundingReviewError('decisión terminal inválida')
 return dict(review)
