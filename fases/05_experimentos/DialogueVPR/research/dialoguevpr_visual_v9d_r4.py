"""V9d-r4: envelope plano compatible con XGrammar y revisión de ambigüedad."""
from __future__ import annotations
import hashlib
from typing import Any,Mapping,Sequence
from jsonschema import Draft202012Validator
from research.dialoguevpr_visual_v9c import TEMPORARY,canonical,fold,known_values
from research.dialoguevpr_visual_v9d import ANCHORS,FORBIDDEN,NEUTRAL_ANSWER,VisualV9dError
POLICY_VERSION='9.3.3-flat-envelope';PROMPT_VERSION='dialoguevpr-v9d-r4-flat-es-v1';ACTIONS=('ASK','STOP','ABSTAIN');TERMINAL_REASONS=('NO_RELIABLE_NOVEL_VISUAL_CONTRAST','INSUFFICIENT_VISUAL_COVERAGE','NO_CONTESTABLE_QUESTION','GROUNDING_UNVERIFIABLE','PERSPECTIVE_UNRESOLVED','EVIDENCE_AMBIGUOUS')
COEXISTENCE={('building_configuration','continuous_frontage','corner_building'):'corner_building_can_belong_to_continuous_frontage',('building_configuration','corner_building','continuous_frontage'):'corner_building_can_belong_to_continuous_frontage'}
def schema(contrast_refs:Sequence[str])->dict[str,Any]:
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object','additionalProperties':False,'required':['action','reason','contrast_ref','alternative_A','alternative_B','neutral_answer','public_question'],'properties':{'action':{'enum':list(ACTIONS)},'reason':{'enum':['NONE',*TERMINAL_REASONS]},'contrast_ref':{'enum':['NONE',*contrast_refs]},'alternative_A':{'type':'string','maxLength':40},'alternative_B':{'type':'string','maxLength':40},'neutral_answer':{'enum':['NONE',NEUTRAL_ANSWER]},'public_question':{'type':'string','maxLength':180}}}
def assess_contrast(contrast:Mapping[str,Any])->dict[str,Any]:
 reason=COEXISTENCE.get((contrast['family'],contrast['value_A'],contrast['value_B']))
 return {'contrast_ref':contrast['contrast_ref'],'status':'AMBIGUOUS_COEXISTENCE' if reason else 'ADMISSIBLE','reason':reason,'mutually_exclusive_practical':reason is None,'observable':True,'perspective_safe':True,'ground_truth_used':False}
def filter_contrasts(catalogue:Mapping[str,Any])->dict[str,Any]:
 assessments=[assess_contrast(x) for x in catalogue['contrasts']];allowed={x['contrast_ref'] for x in assessments if x['status']=='ADMISSIBLE'};rows=[x for x in catalogue['contrasts'] if x['contrast_ref'] in allowed];return {**dict(catalogue),'contract_version':'dialoguevpr-v9d-r4-reviewed-contrast-catalogue-v1','contrasts':rows,'contrast_assessments':assessments,'source_catalogue_id':catalogue['catalogue_id'],'catalogue_id':'v9d-r4-contrasts-sha256-'+hashlib.sha256(canonical(rows)).hexdigest()}
def build_request(*,catalogue:Mapping[str,Any],original_description:str)->dict[str,Any]:
 rows='; '.join(f"{x['contrast_ref']}:{x['family']} {x['value_A']} vs {x['value_B']}" for x in catalogue['contrasts']) or 'ninguno';prompt=f'''Devuelve un único objeto JSON plano con todos estos campos: action, reason, contrast_ref, alternative_A, alternative_B, neutral_answer, public_question.
Contrastes admisibles: {rows}
Descripción conocida: {original_description}
Para ASK: action=ASK, reason=NONE, selecciona contrast_ref real, genera A/B como frases declarativas sin signos interrogativos, neutral_answer="{NEUTRAL_ANSWER}" y una public_question natural que contenga literalmente A y B. Para STOP/ABSTAIN: usa contrast_ref=NONE, A/B/public_question vacíos, neutral_answer=NONE y reason válido. Qwen selecciona y redacta; no uses plantillas, imágenes, candidatos, ranks o scores. Emite todos los campos exactamente una vez y termina tras cerrar }}.'''
 doc={'schema_version':'1.0','contract_version':'dialoguevpr-v9d-r4-generation-request-v1','request_id':'','policy_version':POLICY_VERSION,'prompt_version':PROMPT_VERSION,'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'schema':schema([x['contrast_ref'] for x in catalogue['contrasts']]),'contrast_catalogue':catalogue,'generation':{'do_sample':False,'max_new_tokens':384,'automatic_retries':0},'constraints':{'flat_envelope':True,'one_of_used':False,'question_templates_used':False,'ground_truth_used':False}};doc['request_id']='v9d-r4-request-sha256-'+hashlib.sha256(canonical({k:v for k,v in doc.items() if k!='request_id'})).hexdigest();return doc
def _anchor(text,value):return any(x in fold(text) for x in ANCHORS[value])
def validate(payload:Mapping[str,Any],*,request:Mapping[str,Any],original_description:str):
 errors=list(Draft202012Validator(request['schema']).iter_errors(payload))
 if errors:raise VisualV9dError(['schema:'+errors[0].message])
 action=payload['action'];reasons=[]
 if action in {'STOP','ABSTAIN'}:
  if payload['reason']=='NONE' or payload['contrast_ref']!='NONE' or any(payload[x] for x in ('alternative_A','alternative_B','public_question')) or payload['neutral_answer']!='NONE':reasons.append('terminal:invariant_violation')
  if reasons:raise VisualV9dError(reasons)
  return {'action':action,'status':'valid_terminal','reason':payload['reason']}
 if payload['reason']!='NONE' or payload['contrast_ref']=='NONE' or payload['neutral_answer']!=NEUTRAL_ANSWER:reasons.append('ask:invariant_violation')
 by_ref={x['contrast_ref']:x for x in request['contrast_catalogue']['contrasts']};contrast=by_ref.get(payload['contrast_ref'])
 if contrast is None:reasons.append('grounding:unknown_contrast')
 else:
  if not _anchor(payload['alternative_A'],contrast['value_A']):reasons.append('grounding:alternative_A_mismatch')
  if not _anchor(payload['alternative_B'],contrast['value_B']):reasons.append('grounding:alternative_B_mismatch')
  if (contrast['family'],contrast['value_A']) in known_values(original_description) or (contrast['family'],contrast['value_B']) in known_values(original_description):reasons.append('question:target_already_known')
 for group in ('A','B'):
  alt=' '.join(payload[f'alternative_{group}'].split())
  if not alt or '¿' in alt or '?' in alt:reasons.append(f'alternative_{group}:not_declarative')
  if alt.casefold() not in payload['public_question'].casefold():reasons.append(f'question:alternative_{group}_not_literal')
 question=' '.join(payload['public_question'].split())
 if not question.endswith('?') or question.count('?')!=1:reasons.append('question:not_simple_complete')
 if FORBIDDEN.search(question):reasons.append('question:internal_or_proxy_reference')
 if TEMPORARY.search(question):reasons.append('question:temporary_or_mutable')
 if reasons:raise VisualV9dError(reasons)
 return {'action':'ASK','status':'eligible_for_perceptual_review','contrast':contrast,'question':question,'alternatives':{'A':payload['alternative_A'],'B':payload['alternative_B'],'neutral':payload['neutral_answer']},'candidate_groups':{'A':contrast['candidate_aliases_A'],'B':contrast['candidate_aliases_B']},'selected_evidence':[{'group':'A','evidence_ref':x} for x in contrast['evidence_refs_A']]+[{'group':'B','evidence_ref':x} for x in contrast['evidence_refs_B']],'perceptual_review_required':True}
