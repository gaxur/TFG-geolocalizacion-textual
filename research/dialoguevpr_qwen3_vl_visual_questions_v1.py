"""Política visual DialogueVPR: Qwen3-VL selecciona y formula ASK/STOP."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib,json,re
from pathlib import Path
from typing import Any,Mapping,Protocol,Sequence
from jsonschema import Draft202012Validator
from research.dialogue_visual_uncertainty_d106 import UNCERTAINTY_SUFFIX,question_tokens

POLICY_ID='dialoguevpr_qwen3_vl_visual_questions_v1';POLICY_VERSION='1.0.0';MODEL_ID='Qwen/Qwen3-VL-8B-Instruct';MODEL_REVISION='0c351dd01ed87e9c1b53cbc748cba10e6187ff3b';MODEL_SNAPSHOT_SHA256='c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe';PROMPT_VERSION='dialoguevpr-qwen3-vl-visual-question-v1';CONTEXT_CONTRACT='dialoguevpr-visual-question-context-v1';DECISION_CONTRACT='dialoguevpr-visual-question-decision-v1'
STOP_REASONS=('INSUFFICIENT_VISUAL_COVERAGE','IMAGE_QUALITY_INSUFFICIENT','NO_SAFE_DISCRIMINATIVE_FEATURE','AMBIGUOUS_PROXY_EVIDENCE','BUDGET_EXHAUSTED')
QUESTION_TYPES=('object_presence','visual_attribute','text_or_signage','qualitative_proximity','spatial_relation','other_visual')
FORBIDDEN_KEYS={'ground_truth','reference','correct_candidate','target_candidate','evaluation_metrics','distance_to_target','geo_recall','recall'}
class VisualQuestionPolicyError(ValueError):pass
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()
def reject_forbidden(v,path='input'):
 if isinstance(v,Mapping):
  for k,x in v.items():
   if str(k).casefold() in FORBIDDEN_KEYS or re.fullmatch(r'h(?:3[8-9]|[4-5][0-9]|6[0-1])',str(k),re.I):raise VisualQuestionPolicyError(f'campo prohibido: {path}.{k}')
   reject_forbidden(x,f'{path}.{k}')
 elif isinstance(v,Sequence) and not isinstance(v,(str,bytes,bytearray)):
  for i,x in enumerate(v):reject_forbidden(x,f'{path}[{i}]')
 elif isinstance(v,str) and re.search(r'\bH(?:3[8-9]|[4-5][0-9]|6[0-1])\b',v,re.I):raise VisualQuestionPolicyError('conjunto sellado')
class VisualQuestionerPort(Protocol):
 @property
 def metadata(self)->Mapping[str,Any]:...
 def decide(self,*,context:Mapping[str,Any],request:Mapping[str,Any],image_paths:Sequence[Path])->Mapping[str,Any]:...
class ScriptedVisualQuestioner:
 def __init__(self,decision:Mapping[str,Any]|Exception|Sequence[Mapping[str,Any]|Exception]):self.decisions=list(decision) if isinstance(decision,Sequence) and not isinstance(decision,(str,bytes,bytearray,Mapping)) else [decision];self.calls=[]
 @property
 def metadata(self):return {'adapter':'scripted-visual-questioner-v1','model_id':'fixture/Qwen3-VL','revision':'test','real_model_inference':False}
 def decide(self,*,context,request,image_paths):
  self.calls.append({'context_id':context['context_id'],'request_id':request['request_id'],'images':[str(x) for x in image_paths]})
  decision=self.decisions[min(len(self.calls)-1,len(self.decisions)-1)]
  if isinstance(decision,Exception):raise decision
  return dict(decision)
def decision_schema(*,candidate_aliases, image_aliases, osm_aliases):
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[{'type':'object','additionalProperties':False,'required':['action','question','question_type','candidates','images','osm_evidence','justification'],'properties':{'action':{'const':'ASK'},'question':{'type':'string','minLength':12,'maxLength':140},'question_type':{'enum':list(QUESTION_TYPES)},'candidates':{'type':'array','minItems':2,'maxItems':2,'uniqueItems':True,'items':{'enum':list(candidate_aliases)}},'images':{'type':'array','minItems':2,'maxItems':4,'uniqueItems':True,'items':{'enum':list(image_aliases)}},'osm_evidence':{'type':'array','maxItems':8,'uniqueItems':True,'items':{'enum':list(osm_aliases)}},'justification':{'type':'string','minLength':8,'maxLength':240}}},{'type':'object','additionalProperties':False,'required':['action','reason','justification'],'properties':{'action':{'const':'STOP'},'reason':{'enum':list(STOP_REASONS)},'justification':{'type':'string','minLength':8,'maxLength':240}}}]}
def build_prompt(context,aliases):
 history=' | '.join(f"P{i}:{x['question']} R{i}:{x['answer_literal']}" for i,x in enumerate(context.get('history',[]),1)) or 'ninguno';panel='; '.join(f"{c}={','.join(aliases['candidate_images'][c]) or 'sin evidencia'}" for c in aliases['candidates']);osm=', '.join(f"{o}:{aliases['osm_descriptions'][o]['feature']}@{aliases['osm_descriptions'][o]['candidate_alias']}" for o in aliases['osm']) or 'ninguna'
 return f'''Genera una decisión visual JSON. ASK requiere action, question, question_type, candidates, images, osm_evidence y justification. STOP requiere action, reason y justification.
Eres el generador de preguntas de DialogueVPR. Las imágenes Mapillary son proxies aproximados de candidatos, no la vista del usuario y no prueban ausencia. Compara la evidencia y decide qué incertidumbre visual resolver. Si ASK, elige exactamente dos candidatos, imágenes asociadas y una única pregunta breve en español que una persona en el lugar pueda observar o recordar. No menciones imágenes, fotos, cámaras, paneles, candidatos, aliases, IDs, coordenadas, orden interno ni puntuaciones. No presupongas que un elemento existe o debe verse. No incluyas la cláusula de incertidumbre: el host la añadirá. Evita repetir el historial. Si la evidencia es insuficiente, ambigua, de baja calidad o solo unilateral, emite STOP. Sin markdown ni explicación fuera del JSON.
Descripción original: {context['description_original']}
Transcript/respuestas: {context['description_effective']}
Historial: {history}
Panel visual: {panel}
Evidencia OSM disponible: {osm}'''
def validate_context(context):
 reject_forbidden(context)
 if context.get('contract_version')!=CONTEXT_CONTRACT or context.get('policy_id')!=POLICY_ID or context.get('question_budget',{}).get('maximum')!=3 or context.get('ranking',{}).get('candidate_count')!=253 or context.get('ranking',{}).get('ground_truth_used') is not False:raise VisualQuestionPolicyError('contexto visual incompatible')
 if not 2<=len(context.get('candidates',[]))<=4 or len(context.get('images',[]))<2:raise VisualQuestionPolicyError('panel insuficiente')
 if len({x['candidate_alias'] for x in context['candidates']})!=len(context['candidates']) or len({x['image_alias'] for x in context['images']})!=len(context['images']):raise VisualQuestionPolicyError('aliases duplicados')
def _question_safe(text,aliases,history):
 core=' '.join(text.strip().split())
 if not core.endswith('?') or core.count('?')!=1:raise VisualQuestionPolicyError('pregunta no simple')
 forbidden=('imagen','foto','fotografía','cámara','panel','candidato','slot','alias','rank','score','coordenada')
 if any(x in core.casefold() for x in forbidden) or any(a.casefold() in core.casefold() for a in [*aliases['candidates'],*aliases['images'],*aliases['osm']]):raise VisualQuestionPolicyError('pregunta filtra contexto interno')
 current=question_tokens(core)
 if any(len(current&question_tokens(x.get('question','')))/max(1,len(current|question_tokens(x.get('question',''))))>=.72 for x in history if x.get('question')):raise VisualQuestionPolicyError('pregunta repetida')
 return core
def materialize_decision(raw,context,aliases,metadata):
 errors=list(Draft202012Validator(decision_schema(candidate_aliases=aliases['candidates'],image_aliases=aliases['images'],osm_aliases=aliases['osm'])).iter_errors(raw))
 if errors:raise VisualQuestionPolicyError('schema: '+errors[0].message)
 if raw['action']=='STOP':return {'schema_version':'1.0','contract_version':DECISION_CONTRACT,'status':'abstained','question':None,'question_origin':'vlm_model_abstention','question_type':None,'candidate_refs':[],'image_refs':[],'osm_refs':[],'justification':raw['justification'],'abstention_reason':raw['reason'],'fallback':None,'model':dict(metadata)}
 allowed={i for c in raw['candidates'] for i in aliases['candidate_images'][c]}
 if not set(raw['images'])<=allowed or any(not set(aliases['candidate_images'][c])&set(raw['images']) for c in raw['candidates']):raise VisualQuestionPolicyError('grounding candidato-imagen inválido')
 core=_question_safe(raw['question'],aliases,context.get('history',[]));question=f'{core} {UNCERTAINTY_SUFFIX}';document={'schema_version':'1.0','contract_version':DECISION_CONTRACT,'status':'ask','question':question,'question_core':core,'question_sha256':hashlib.sha256(question.encode()).hexdigest(),'question_origin':'qwen3_vl_visual','question_type':raw['question_type'],'candidate_refs':list(raw['candidates']),'image_refs':list(raw['images']),'osm_refs':list(raw['osm_evidence']),'resolved_candidate_ids':[aliases['candidates'][x] for x in raw['candidates']],'resolved_image_ids':[aliases['images'][x] for x in raw['images']],'resolved_osm_refs':[aliases['osm'][x] for x in raw['osm_evidence']],'justification':raw['justification'],'abstention_reason':None,'fallback':None,'model':dict(metadata),'host_materialization':{'uncertainty_suffix':UNCERTAINTY_SUFFIX,'semantic_rewrite':False}};document['decision_id']='dialoguevpr-visual-question-sha256-'+digest(document);return document
def run_policy(*,context,aliases,questioner:VisualQuestionerPort,image_paths,deterministic_fallback=None):
 validate_context(context);prompt=build_prompt(context,aliases);request={'schema_version':'1.0','contract_version':'dialoguevpr-qwen3-vl-question-request-v1','request_id':'','policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'context_id':context['context_id'],'ranking_sha256':context['ranking']['ranking_sha256'],'prompt_version':PROMPT_VERSION,'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'schema':decision_schema(candidate_aliases=aliases['candidates'],image_aliases=aliases['images'],osm_aliases=aliases['osm']),'model':{'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256},'generation':{'do_sample':False,'max_new_tokens':160,'automatic_retries':0},'images':[{'alias':a,'sha256':context['image_by_alias'][a]['sha256']} for a in aliases['images']],'protocol':{'ground_truth_used':False,'network_used':False,'rankings_modified':False,'deterministic_fallback_enabled':deterministic_fallback is not None}};request['request_id']='dialoguevpr-visual-question-request-sha256-'+digest({k:v for k,v in request.items() if k!='request_id'})
 try:raw=questioner.decide(context=context,request=request,image_paths=image_paths);decision=materialize_decision(raw,context,aliases,questioner.metadata);failure=None
 except Exception as error:
  failure={'type':type(error).__name__,'message':str(error)[:500]}
  if deterministic_fallback is None:decision={'schema_version':'1.0','contract_version':DECISION_CONTRACT,'status':'failed','question':None,'question_origin':'technical_failure','question_type':None,'candidate_refs':[],'image_refs':[],'osm_refs':[],'justification':None,'abstention_reason':None,'fallback':None,'model':dict(questioner.metadata)}
  else:decision={**deterministic_fallback,'question_origin':'deterministic_fallback','fallback':{'reason':'vlm_technical_failure','error_type':type(error).__name__}}
 return {'schema_version':'1.0','contract_version':'dialoguevpr-visual-question-run-v1','run_id':'dialoguevpr-visual-run-sha256-'+digest({'request':request,'decision':decision,'failure':failure}),'request':request,'raw_decision':raw if failure is None else None,'decision':decision,'failure':failure,'call_count':1,'automatic_retries':0,'ranking_unchanged':True}
