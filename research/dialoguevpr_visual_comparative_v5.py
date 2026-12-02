"""Policy V5: scope explícito para observación, comparación y relación local."""
from __future__ import annotations
import re
from typing import Any,Mapping
from research.dialoguevpr_visual_grounding_v3 import VisualGroundingValidationError,candidate_branch,validate_and_adapt_v3
from research.dialoguevpr_visual_materialization_v4 import JUSTIFICATION_MAX,QUESTION_MAX,NaturalLanguageIntegrityError,materialize_direct_v3,validate_text_integrity
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import QUESTION_TYPES,STOP_REASONS
from research.dialoguevpr_visual_semantic_v2 import VisualSemanticValidationError

POLICY_ID='dialoguevpr_qwen3_vl_visual_questions_v5';POLICY_VERSION='5.0.0';PROMPT_VERSION='dialoguevpr-qwen3-vl-visual-question-v5';SCOPES=('single_candidate_observation','alternative_comparison','within_candidate_spatial_relation')
SPATIAL=re.compile(r'\b(frente a|enfrente de|detrás de|delante de|al lado de|junto a|entre|al otro lado de)\b',re.I)
NEUTRAL=('ambas','ninguna','ninguno','no puedes','no puedo','no lo sabes','no puedo comprobarlo')
class ComparativeSemanticError(ValueError):
 def __init__(self,reasons):self.reasons=tuple(reasons);super().__init__('comparative_semantics: '+','.join(reasons))
def decision_schema_v5(aliases):
 ask={'type':'object','additionalProperties':False,'required':['action','question','question_type','question_scope','relation_candidate','selected_evidence','justification'],'properties':{'action':{'const':'ASK'},'question':{'type':'string','minLength':12,'maxLength':QUESTION_MAX},'question_type':{'enum':list(QUESTION_TYPES)},'question_scope':{'enum':list(SCOPES)},'relation_candidate':{'oneOf':[{'type':'null'},{'enum':list(aliases['candidates'])}]},'selected_evidence':{'type':'array','minItems':2,'maxItems':2,'uniqueItems':True,'items':{'oneOf':[candidate_branch(c,aliases) for c in aliases['candidates']]}},'justification':{'type':'string','minLength':8,'maxLength':JUSTIFICATION_MAX}}}
 stop={'type':'object','additionalProperties':False,'required':['action','reason','justification'],'properties':{'action':{'const':'STOP'},'reason':{'enum':list(STOP_REASONS)},'justification':{'type':'string','minLength':8,'maxLength':JUSTIFICATION_MAX}}};return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[ask,stop]}
def build_prompt_v5(context,aliases):
 from research.dialoguevpr_visual_materialization_v4 import build_prompt_v4
 base=build_prompt_v4(context,aliases)
 return base.replace('ASK requiere action, question, question_type, selected_evidence y justification.','ASK requiere action, question, question_type, question_scope, relation_candidate, selected_evidence y justification.').replace('Eres Qwen3-VL y decides libremente ASK/STOP, el par, evidencias, tipo y pregunta.','Eres Qwen3-VL y decides libremente ASK/STOP, el par, evidencias, tipo, scope y pregunta. Los candidatos son hipótesis alternativas: no fusiones sus rasgos como si coexistieran en una escena. Usa question_scope=single_candidate_observation para presencia/atributo observable; alternative_comparison para contrastar alternativas sin relaciones espaciales y con respuestas ambas/ninguna/no puedo comprobarlo; within_candidate_spatial_relation solo si la relación se observa dentro de una única imagen/candidato, con question_type=spatial_relation y relation_candidate igual a ese candidato. En los otros scopes relation_candidate debe ser null.').replace('STOP si no hay contraste seguro.','No uses frente a, detrás de, al lado de o entre para unir candidatos alternativos. STOP si no hay contraste seguro o relación local sustentada.')
def validate_comparative_semantics(payload:Mapping[str,Any],aliases:Mapping[str,Any])->None:
 if payload['action']=='STOP':return
 try:adapted=validate_and_adapt_v3(payload,aliases)
 except (VisualSemanticValidationError,VisualGroundingValidationError) as error:raise ComparativeSemanticError(list(error.reasons)) from error
 try:validate_text_integrity(payload)
 except NaturalLanguageIntegrityError as error:
  mapped=['comparison:neutral_answer_missing' if reason=='question:comparative_missing_neutral_answer' else reason for reason in error.reasons];raise ComparativeSemanticError(mapped) from error
 scope=payload['question_scope'];relation=payload['relation_candidate'];question=payload['question'];qtype=payload['question_type'];selected=set(adapted['candidates']);spatial=bool(SPATIAL.search(question));neutral=any(x in question.casefold() for x in NEUTRAL);reasons=[]
 if scope=='alternative_comparison':
  if relation is not None:reasons.append('comparison:relation_candidate_must_be_null')
  if spatial:reasons.append('comparison:cross_candidate_spatial_relation')
  if not neutral:reasons.append('comparison:neutral_answer_missing')
 elif scope=='within_candidate_spatial_relation':
  if qtype!='spatial_relation':reasons.append('relation:type_must_be_spatial_relation')
  if relation not in selected:reasons.append('relation:candidate_not_selected')
  if not spatial:reasons.append('relation:spatial_expression_missing')
 else:
  if relation is not None:reasons.append('observation:relation_candidate_must_be_null')
  if spatial:reasons.append('observation:spatial_scope_required')
 if reasons:raise ComparativeSemanticError(sorted(set(reasons)))
def materialize_v5(payload,context,aliases,model):
 validate_comparative_semantics(payload,aliases);document=materialize_direct_v3(payload,context,aliases,model)
 if payload['action']=='ASK':document['question_scope']=payload['question_scope'];document['relation_candidate_ref']=payload['relation_candidate'];document['relation_candidate_id']=aliases['candidates'][payload['relation_candidate']] if payload['relation_candidate'] else None
 return document
