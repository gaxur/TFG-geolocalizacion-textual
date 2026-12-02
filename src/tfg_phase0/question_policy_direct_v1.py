from __future__ import annotations
from typing import Any,Callable,Mapping,Sequence
from research.dialoguevpr_visual_direct_v1 import build_request,validate
from src.tfg_phase0.question_policy import QuestionPolicyDecision
class DirectVisualQuestionPolicyAdapter:
 def __init__(self,*,identity:Mapping[str,Any],context_builder:Callable,generator:Callable):self._identity=dict(identity);self.context_builder=context_builder;self.generator=generator
 @property
 def identity(self):return dict(self._identity)
 def decide(self,*,original_description:str,literal_history:Sequence[Mapping[str,Any]],ranking:Mapping[str,Any],stage:str,remaining_questions:int):
  context=self.context_builder(original_description=original_description,literal_history=literal_history,ranking=ranking,stage=stage,remaining_questions=remaining_questions);history=[{'question':x['question']['literal'],'answer_literal':x['answer']['literal']} for x in literal_history];request=build_request(description_original=original_description,history=history);request['images']=context['images'];payload=self.generator(request);checked=validate(payload,request=request,description_original=original_description,history=history);lineage={'context':context['public_context'],'alternatives':checked.get('alternatives'),'image_groups':checked.get('image_groups'),'same_referent':checked.get('same_referent'),'perceptual_review_required':checked.get('perceptual_review_required',False)}
  if checked['action']!='ASK':return QuestionPolicyDecision(action=checked['action'],policy_id=self._identity.get('policy_id','dialoguevpr_visual_direct_v1'),reason=checked['reason'],question_origin='qwen3_vl_direct_abstention',raw=payload,lineage=lineage).validate()
  evidence=({'candidate_ref':checked['candidate_groups']['A'][0],'image_ref':checked['image_groups']['A'][0],'feature':checked['evidence']['A'],'group':'A'},{'candidate_ref':checked['candidate_groups']['B'][0],'image_ref':checked['image_groups']['B'][0],'feature':checked['evidence']['B'],'group':'B'})
  return QuestionPolicyDecision(action='ASK',policy_id=self._identity.get('policy_id','dialoguevpr_visual_direct_v1'),question=checked['question'],question_origin='qwen3_vl_visual_direct_v1',question_type='direct_model_generated_visual_contrast',evidence=evidence,raw=payload,lineage=lineage).validate()
