"""Contrato V4: límites 300/500 y materialización V3 directa sin pérdida."""
from __future__ import annotations
import hashlib,re
from typing import Any,Mapping
from research.dialogue_visual_uncertainty_d106 import UNCERTAINTY_SUFFIX,question_tokens
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import QUESTION_TYPES,STOP_REASONS,digest
from research.dialoguevpr_visual_grounding_v3 import VisualGroundingValidationError,candidate_branch,validate_and_adapt_v3

POLICY_ID='dialoguevpr_qwen3_vl_visual_questions_v4';POLICY_VERSION='4.0.0';PROMPT_VERSION='dialoguevpr-qwen3-vl-visual-question-v4';DECISION_CONTRACT='dialoguevpr-visual-question-decision-v3';QUESTION_MAX=300;JUSTIFICATION_MAX=500
class NaturalLanguageIntegrityError(ValueError):
 def __init__(self,reasons):self.reasons=tuple(reasons);super().__init__('natural_language_integrity: '+','.join(reasons))
def decision_schema_v4(aliases):
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[{'type':'object','additionalProperties':False,'required':['action','question','question_type','selected_evidence','justification'],'properties':{'action':{'const':'ASK'},'question':{'type':'string','minLength':12,'maxLength':QUESTION_MAX},'question_type':{'enum':list(QUESTION_TYPES)},'selected_evidence':{'type':'array','minItems':2,'maxItems':2,'uniqueItems':True,'items':{'oneOf':[candidate_branch(c,aliases) for c in aliases['candidates']]}},'justification':{'type':'string','minLength':8,'maxLength':JUSTIFICATION_MAX}}},{'type':'object','additionalProperties':False,'required':['action','reason','justification'],'properties':{'action':{'const':'STOP'},'reason':{'enum':list(STOP_REASONS)},'justification':{'type':'string','minLength':8,'maxLength':JUSTIFICATION_MAX}}}]}
def validate_text_integrity(payload:Mapping[str,Any])->None:
 reasons=[];justification=payload.get('justification','').strip()
 if justification and justification[-1] not in '.!?':reasons.append('justification:incomplete_ending')
 if re.search(r'\b(?:y|o|de|con|sin|para|por|un|una|el|la)\s+[a-záéíóúñ]$',justification,re.I):reasons.append('justification:word_fragment')
 if payload.get('action')=='ASK':
  question=payload.get('question','').strip()
  if not question.endswith('?') or question.count('?')!=1:reasons.append('question:incomplete_or_not_simple')
  if re.search(r'\b(?:y|o|de|con|sin|para|por|un|una|el|la)\s+[a-záéíóúñ]\??$',question,re.I):reasons.append('question:word_fragment')
  comparative=' o ' in question.casefold()
  if comparative and not any(x in question.casefold() for x in ('ambas','ninguna','ninguno','no puedes','no puedo','no lo sabes')):reasons.append('question:comparative_missing_neutral_answer')
 if reasons:raise NaturalLanguageIntegrityError(sorted(set(reasons)))
def build_prompt_v4(context,aliases):
 from research.dialoguevpr_visual_grounding_v3 import build_prompt_v3
 base=build_prompt_v3(context,aliases)
 return base.replace('Genera solo JSON.','Genera solo JSON con question preferentemente menor de 180 caracteres y justification preferentemente menor de 300, siempre como frases completas.').replace('Sin markdown ni texto externo.','Si comparas dos alternativas, permite responder ambas, ninguna o no puedo comprobarlo. Termina question en ? y justification con puntuación final. Sin markdown ni texto externo.')
def materialize_direct_v3(payload,context,aliases,model):
 adapted=validate_and_adapt_v3(payload,aliases);validate_text_integrity(payload)
 if payload['action']=='STOP':return {'schema_version':'1.0','contract_version':DECISION_CONTRACT,'status':'abstained','question':None,'question_origin':'vlm_model_abstention','question_type':None,'candidate_refs':[],'image_refs':[],'osm_refs':[],'selected_evidence':[],'justification':payload['justification'],'abstention_reason':payload['reason'],'fallback':None,'model':dict(model),'compatibility_projection':{'contract':'visual-question-flat-refs-v1','lossless':True}}
 core=' '.join(payload['question'].strip().split())
 if any(len(question_tokens(core)&question_tokens(x.get('question','')))/max(1,len(question_tokens(core)|question_tokens(x.get('question',''))))>=.72 for x in context.get('history',[]) if x.get('question')):raise NaturalLanguageIntegrityError(['question:repeated'])
 final=f'{core} {UNCERTAINTY_SUFFIX}';rows=[{'candidate_ref':r['candidate'],'image_ref':r['image'],'osm_refs':list(r['osm_evidence']),'resolved_candidate_id':aliases['candidates'][r['candidate']],'resolved_image_id':aliases['images'][r['image']],'resolved_osm_refs':[aliases['osm'][x] for x in r['osm_evidence']]} for r in payload['selected_evidence']];candidate_refs=[r['candidate_ref'] for r in rows];image_refs=[r['image_ref'] for r in rows];osm_refs=[x for r in rows for x in r['osm_refs']]
 document={'schema_version':'1.0','contract_version':DECISION_CONTRACT,'status':'ask','question':final,'question_core':core,'question_sha256':hashlib.sha256(final.encode()).hexdigest(),'question_origin':'qwen3_vl_visual','question_type':payload['question_type'],'selected_evidence':rows,'candidate_refs':candidate_refs,'image_refs':image_refs,'osm_refs':osm_refs,'resolved_candidate_ids':[r['resolved_candidate_id'] for r in rows],'resolved_image_ids':[r['resolved_image_id'] for r in rows],'resolved_osm_refs':[x for r in rows for x in r['resolved_osm_refs']],'justification':payload['justification'],'abstention_reason':None,'fallback':None,'model':dict(model),'host_materialization':{'uncertainty_suffix':UNCERTAINTY_SUFFIX,'semantic_rewrite':False,'direct_v3':True},'compatibility_projection':{'contract':'visual-question-flat-refs-v1','lossless':True,'osm_ref_count':len(osm_refs)}};document['decision_id']='dialoguevpr-visual-question-v3-sha256-'+digest(document);return document
def legacy_v1_projection(document):
 if len(document.get('osm_refs',[]))>8:raise VisualGroundingValidationError(['legacy_v1_projection:lossy_conversion_required'])
 return {key:document.get(key) for key in ('status','question','question_sha256','question_origin','question_type','candidate_refs','image_refs','osm_refs','abstention_reason','fallback')}
