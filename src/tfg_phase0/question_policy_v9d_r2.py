"""Adaptador contrast_ref V9d-r2 al puerto FreeText."""
from __future__ import annotations
from typing import Any,Callable,Mapping,Sequence
from research.dialoguevpr_visual_v9d import build_evidence_catalogue
from research.dialoguevpr_visual_v9d_r2 import build_contrast_catalogue,build_request,materialize,validate
from src.tfg_phase0.question_policy import QuestionPolicyDecision
class VisualV9dR2QuestionPolicyAdapter:
 def __init__(self,*,identity:Mapping[str,Any],context_builder:Callable[...,Mapping[str,Any]],perception_provider:Callable,generator:Callable):self._identity=dict(identity);self.context_builder=context_builder;self.perception_provider=perception_provider;self.generator=generator
 @property
 def identity(self):return dict(self._identity)
 def decide(self,*,original_description:str,literal_history:Sequence[Mapping[str,Any]],ranking:Mapping[str,Any],stage:str,remaining_questions:int):
  context=self.context_builder(original_description=original_description,literal_history=literal_history,ranking=ranking,stage=stage,remaining_questions=remaining_questions);perceptions=self.perception_provider(context);observations=context['associate'](perceptions);history=[{'question':x['question']['literal'],'answer_literal':x['answer']['literal']} for x in literal_history];evidence=build_evidence_catalogue(observations=observations,original_description=original_description,history=history);contrasts=build_contrast_catalogue(evidence_catalogue=evidence,original_description=original_description,history=history)
  if not contrasts['contrasts']:return QuestionPolicyDecision(action='STOP',policy_id=self._identity.get('policy_id','dialoguevpr_visual_v9d_r2'),reason='NO_RELIABLE_NOVEL_VISUAL_CONTRAST',question_origin='v9d_r2_host_stop',lineage={'contrast_catalogue':contrasts}).validate()
  request=build_request(catalogue=contrasts,original_description=original_description,history=history);payload=self.generator(request);checked=validate(payload,request=request,original_description=original_description,history=history);decision=materialize(payload,checked,self._identity.get('model',{}));lineage={'contrast_catalogue_id':contrasts['catalogue_id'],'contrast_ref':decision.get('contrast_ref'),'alternatives':decision.get('alternatives'),'candidate_groups':decision.get('candidate_groups'),'perceptual_review_required':decision.get('perceptual_review_required',False)}
  if decision['status']=='abstained':return QuestionPolicyDecision(action=decision['action'],policy_id=self._identity.get('policy_id','dialoguevpr_visual_v9d_r2'),reason=decision['reason'],question_origin='qwen3_vl_visual_v9d_r2_abstention',raw=payload,lineage=lineage).validate()
  return QuestionPolicyDecision(action='ASK',policy_id=self._identity.get('policy_id','dialoguevpr_visual_v9d_r2'),question=decision['question'],question_origin=decision['question_origin'],question_type=decision['question_type'],evidence=tuple(decision['selected_evidence']),raw=payload,lineage=lineage).validate()
