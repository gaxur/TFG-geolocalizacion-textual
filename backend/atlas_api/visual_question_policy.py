"""Proyección backend de la frontera común de políticas FreeText-v1."""
from __future__ import annotations
from typing import Any,Mapping
from src.tfg_phase0.question_policy import QuestionPolicyDecision,QuestionPolicyPort
def public_question_decision(document:Mapping[str,Any])->dict[str,Any]:
 status=document.get('status')
 if status not in {'ask','abstained','failed'}:raise ValueError('estado de policy inválido')
 origin=document.get('question_origin')
 if origin not in {'qwen3_vl_visual','vlm_model_abstention','technical_failure','deterministic_fallback'}:raise ValueError('origen de pregunta inválido')
 if status=='ask' and (not document.get('question') or origin not in {'qwen3_vl_visual','deterministic_fallback'}):raise ValueError('ASK sin origen/pregunta')
 return {'status':status,'question':document.get('question'),'question_sha256':document.get('question_sha256'),'question_origin':origin,'question_type':document.get('question_type'),'candidate_refs':list(document.get('candidate_refs',[])),'image_refs':list(document.get('image_refs',[])),'osm_refs':list(document.get('osm_refs',[])),'abstention_reason':document.get('abstention_reason'),'fallback':document.get('fallback'),'policy_id':document.get('policy_id','dialoguevpr_qwen3_vl_visual_questions_v1')}
