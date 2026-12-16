"""Orquestador CPU-inyectable para transcript libre y preguntas visuales."""
from __future__ import annotations
import hashlib,json
from typing import Any,Mapping,Protocol
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import run_policy
class VisualIterativeError(ValueError):pass
class TextRetrievalPort(Protocol):
 def update(self,*,query_id:str,round_index:int,description:str,turns:list[Mapping[str,Any]])->Mapping[str,Any]:...
class VisualContextPort(Protocol):
 def build(self,*,query_id:str,round_index:int,description:str,turns:list[Mapping[str,Any]],ranking:Mapping[str,Any])->tuple[Mapping[str,Any],Mapping[str,Any],list[Any]]:...
def sha(text):return hashlib.sha256(text.encode()).hexdigest()
class VisualDialogueOrchestrator:
 def __init__(self,*,text_retrieval,visual_context,questioner,max_questions=3,deterministic_fallback=None):self.text_retrieval=text_retrieval;self.visual_context=visual_context;self.questioner=questioner;self.max_questions=max_questions;self.fallback=deterministic_fallback
 def _advance(self,state,round_index,*,select_question=True):
  stage=self.text_retrieval.update(query_id=state['query_id'],round_index=round_index,description=state['description']['literal'],turns=state['turns']);ranking=stage['ranking']
  if not select_question:state['stages'].append({'round':round_index,'text':stage['text'],'ranking':ranking,'ranking_sha256':stage['ranking_sha256'],'visual_context_id':None,'question_run':None});state['status']='completed';state['stop_reason']='max_questions_reached_after_final_ranking';state['final_stage']=round_index;return
  context,aliases,paths=self.visual_context.build(query_id=state['query_id'],round_index=round_index,description=state['description']['literal'],description_effective=stage['text'],turns=state['turns'],ranking=ranking);run=run_policy(context=context,aliases=aliases,questioner=self.questioner,image_paths=paths,deterministic_fallback=self.fallback);state['stages'].append({'round':round_index,'text':stage['text'],'ranking':ranking,'ranking_sha256':stage['ranking_sha256'],'visual_context_id':context['context_id'],'question_run':run});decision=run['decision']
  if decision['status']=='ask':state['turns'].append({'index':len(state['turns'])+1,'question':{'literal':decision['question'],'sha256':decision['question_sha256'],'origin':decision['question_origin'],'type':decision['question_type'],'decision_id':decision['decision_id'],'candidate_refs':decision['candidate_refs'],'image_refs':decision['image_refs'],'osm_refs':decision['osm_refs']},'answer':None});state['status']='awaiting_answer'
  elif decision['status']=='abstained':state['status']='completed';state['stop_reason']='visual_questioner_abstained';state['final_stage']=round_index
  else:state['status']='failed';state['stop_reason']='visual_questioner_technical_failure';state['final_stage']=round_index
 def start(self,*,query_id,description):
  state={'schema_version':'1.0','contract_version':'dialoguevpr-visual-iterative-state-v1','policy_id':'dialoguevpr_qwen3_vl_visual_questions_v1','query_id':query_id,'description':{'literal':description,'sha256':sha(description)},'turns':[],'stages':[],'status':'running','stop_reason':None,'final_stage':None,'maximum_questions':self.max_questions,'ground_truth_used':False};self._advance(state,0);return state
 def answer(self,state,answer_literal):
  value=json.loads(json.dumps(state));
  if value['status']!='awaiting_answer' or not value['turns'] or value['turns'][-1]['answer'] is not None or not answer_literal.strip() or len(answer_literal)>1200:raise VisualIterativeError('respuesta/estado inválido')
  turn=value['turns'][-1];turn['answer']={'literal':answer_literal,'sha256':sha(answer_literal),'human_attested':True,'external_context_used':False};round_index=turn['index']
  self._advance(value,round_index,select_question=round_index<self.max_questions);return value
