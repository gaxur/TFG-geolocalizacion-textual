#!/usr/bin/env python3
"""Registra revisión humana declarada y resuelve gate del panel H26."""
from __future__ import annotations
import argparse,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--context',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--reviewer',required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output review existe')
 fixture=json.loads(a.fixture.read_text());audit=json.loads(a.audit.read_text());context=json.loads(a.context.read_text());by_alias={x['image_alias']:x for x in fixture['records']};context_by={x['image_alias']:x for x in context['images']}
 if sha(a.fixture)!='c529008d1f18025949334dbc95de9bf12ffd076c984946e01ce8a3dc85cd7d5e' or sha(a.audit)!='c6ee4264dfede58601819ab260293c8f930744a5db5b69159fc41ea4ec93793c' or audit['summary']['exact_duplicates'] or audit['summary']['near_duplicate_diagnostic_pairs']:raise ValueError('fixture/audit divergente')
 records=[]
 for alias in ('I1','I2','I3','I4'):
  if by_alias[alias]['sha256']!=context_by[alias]['sha256']:raise ValueError('imagen review divergente')
  records.append({'image_alias':alias,'image_sha256':by_alias[alias]['sha256'],'quality':'acceptable','representativeness':'representative','observable_features':{'status':'not_evaluated','features':[]},'review_source':'explicit_user_statement','independent_system_visual_audit':False})
 review={'schema_version':'1.0','contract_version':'dq-dev64-h26-panel-human-review-v1','status':'REVIEWED','fixture_sha256':sha(a.fixture),'audit_sha256':sha(a.audit),'context_sha256':sha(a.context),'reviewer_pseudonym':a.reviewer,'reviewed_at_utc':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),'records':records,'scope':{'quality_reviewed':True,'representativeness_reviewed':True,'observable_features_reviewed':False,'semantic_grounding_reviewed':False,'in_situ_answerability_reviewed':False},'ground_truth_used':False,'candidate_ids_visible':False,'rankings_visible':False};a.output_root.mkdir(parents=True);finalize_public_json_atomic(output_path=a.output_root/'human-review.json',document=review)
 approved=all(x['quality']=='acceptable' and x['representativeness']=='representative' for x in records) and audit['summary']['automatic_quality_pass']==4
 gate={'schema_version':'1.0','contract_version':'dq-dev64-h26-visual-panel-gate-v1','status':'H26_VISUAL_PANEL_APPROVED' if approved else 'H26_VISUAL_PANEL_REVIEW_INCOMPLETE','human_review_sha256':sha(a.output_root/'human-review.json'),'fixture_sha256':sha(a.fixture),'audit_sha256':sha(a.audit),'context_sha256':sha(a.context),'criteria':{'image_count_4':len(records)==4,'all_quality_acceptable':all(x['quality']=='acceptable' for x in records),'all_representative':all(x['representativeness']=='representative' for x in records),'four_distinct_sequences':len({x['sequence_id'] for x in context['images']})==4,'all_spatially_unique':all(x['association']['ambiguity_status']=='spatially_unique' for x in context['images']),'automatic_quality_pass':audit['summary']['automatic_quality_pass']==4,'exact_duplicates_absent':audit['summary']['exact_duplicates']==0,'near_duplicate_diagnostic_absent':audit['summary']['near_duplicate_diagnostic_pairs']==0,'ground_truth_absent':review['ground_truth_used'] is False},'deferred_post_question_criteria':['visual_feature_grounding','osm_evidence_correspondence','in_situ_answerability','presupposition_safety','discriminative_utility'],'authorization_permitted':approved,'gpu_inferences':0};finalize_public_json_atomic(output_path=a.output_root/'panel-gate.json',document=gate);print(json.dumps({'status':gate['status'],'review_sha256':gate['human_review_sha256'],'gate_sha256':sha(a.output_root/'panel-gate.json')}));return 0 if approved else 2
if __name__=='__main__':raise SystemExit(main())
