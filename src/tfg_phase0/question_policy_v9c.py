"""Adaptador opcional V9c al puerto iterativo FreeText-v1."""
from __future__ import annotations
import hashlib
from typing import Any,Callable,Mapping,Sequence
from research.dialoguevpr_visual_v9c import formulate_question,select_comparison
from src.tfg_phase0.question_policy import QuestionPolicyDecision,canonical
class VisualV9cQuestionPolicyAdapter:
 def __init__(self,*,identity:Mapping[str,Any],context_builder:Callable[...,Mapping[str,Any]],perception_provider:Callable[[Mapping[str,Any]],Mapping[str,Mapping[str,Any]]]):self._identity=dict(identity);self.context_builder=context_builder;self.perception_provider=perception_provider
 @property
 def identity(self):return dict(self._identity)
 def decide(self,*,original_description:str,literal_history:Sequence[Mapping[str,Any]],ranking:Mapping[str,Any],stage:str,remaining_questions:int)->QuestionPolicyDecision:
  context=self.context_builder(original_description=original_description,literal_history=literal_history,ranking=ranking,stage=stage,remaining_questions=remaining_questions);perceptions=self.perception_provider(context);comparison=select_comparison(observations=context['associate'](perceptions),original_description=original_description,history=[{'answer_literal':row['answer']['literal']} for row in literal_history]);result=formulate_question(comparison);lineage={'adapter':'visual_v9c_independent_perception','context':context['public_context'],'comparison':comparison,'request_sha256':hashlib.sha256(canonical({'stage':stage,'ranking_sha256':context['ranking_sha256'],'perception_ids':[row['perception_id'] for row in perceptions.values()]})).hexdigest()}
  if result['action']=='STOP':return QuestionPolicyDecision(action='STOP',policy_id=self._identity.get('policy_id','dialoguevpr_visual_v9c'),reason=result['reason'],question_origin='deterministic_v9c_stop',lineage=lineage).validate()
  return QuestionPolicyDecision(action='ASK',policy_id=self._identity.get('policy_id','dialoguevpr_visual_v9c'),question=result['question'],question_origin=result['question_origin'],question_type='deterministic_visual_contrast',evidence=tuple(result['evidence']),lineage={**lineage,'alternatives':result['alternatives'],'candidate_groups':result['groups'],'family':result['family'],'potentially_discriminative':True,'perceptual_review_required':True}).validate()
