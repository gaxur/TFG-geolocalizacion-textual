"""V9d-r3: alternativas declarativas generadas por Qwen, sin reescritura host."""
from __future__ import annotations
import hashlib
from typing import Any,Mapping,Sequence
from jsonschema import Draft202012Validator
from research.dialoguevpr_visual_v9c import canonical
from research.dialoguevpr_visual_v9d import ABSTAIN_REASONS,NEUTRAL_ANSWER,POLICY_ID,STOP_REASONS,VisualV9dError
from research.dialoguevpr_visual_v9d_r2 import PROMPT_VERSION as R2_PROMPT,build_contrast_catalogue,materialize,validate as validate_r2
POLICY_VERSION='9.3.2-declarative-alternatives';PROMPT_VERSION='dialoguevpr-v9d-r3-declarative-es-v1'
def generation_schema(refs:Sequence[str])->dict[str,Any]:
 alternative={'type':'string','minLength':3,'maxLength':40,'pattern':r'^[^¿?]+$'}
 ask={'type':'object','additionalProperties':False,'required':['action','contrast_ref','alternative_A','alternative_B','neutral_answer','public_question','reasoning_summary'],'properties':{'action':{'const':'ASK'},'contrast_ref':{'enum':list(refs)},'alternative_A':alternative,'alternative_B':alternative,'neutral_answer':{'const':NEUTRAL_ANSWER},'public_question':{'type':'string','minLength':15,'maxLength':180},'reasoning_summary':{'type':'string','minLength':5,'maxLength':160}}}
 terminal=lambda action,reasons:{'type':'object','additionalProperties':False,'required':['action','reason'],'properties':{'action':{'const':action},'reason':{'enum':list(reasons)}}}
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[ask,terminal('STOP',STOP_REASONS),terminal('ABSTAIN',ABSTAIN_REASONS)]}
def build_request(*,catalogue:Mapping[str,Any],original_description:str,history:Sequence[Mapping[str,Any]])->dict[str,Any]:
 rows='; '.join(f"{x['contrast_ref']}:{x['family']} {x['value_A']}[{','.join(x['candidate_aliases_A'])}] vs {x['value_B']}[{','.join(x['candidate_aliases_B'])}] confidence={x['confidence']} plausibility={x['plausibility']}" for x in catalogue['contrasts']);prompt=f'''Devuelve solo JSON ASK, STOP o ABSTAIN. Selecciona libremente el contrast_ref y redacta una pregunta natural en español.
Descripción conocida: {original_description}
Contrastes host-validados: {rows}
Para ASK genera alternative_A y alternative_B como frases declarativas completas de máximo 40 caracteres, sin signos ¿ ni ?. Ambas frases deben aparecer literalmente completas dentro de public_question. Genera neutral "{NEUTRAL_ANSWER}". No inventes valores/evidencias ni menciones imágenes, candidatos, aliases, ranks o scores. Tú eliges el contraste y redactas alternativas y pregunta; el host no reescribe. STOP/ABSTAIN si no procede ASK. reasoning_summary no se publica.'''
 doc={'schema_version':'1.0','contract_version':'dialoguevpr-v9d-r3-generation-request-v1','request_id':'','policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'prompt_version':PROMPT_VERSION,'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'schema':generation_schema([x['contrast_ref'] for x in catalogue['contrasts']]),'contrast_catalogue':catalogue,'generation':{'do_sample':False,'max_new_tokens':384,'automatic_retries':0},'constraints':{'question_templates_used':False,'model_selects_contrast_and_wording':True,'host_derives_groups_and_evidence':True,'declarative_alternatives_required':True,'ground_truth_used':False}};doc['request_id']='v9d-r3-request-sha256-'+hashlib.sha256(canonical({k:v for k,v in doc.items() if k!='request_id'})).hexdigest();return doc
def validate(payload:Mapping[str,Any],*,request:Mapping[str,Any],original_description:str,history:Sequence[Mapping[str,Any]]):
 errors=list(Draft202012Validator(request['schema']).iter_errors(payload))
 if errors:raise VisualV9dError(['schema:'+errors[0].message])
 return validate_r2(payload,request=request,original_description=original_description,history=history)
