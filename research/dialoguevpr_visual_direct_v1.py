"""Comparación visual directa generativa de dos candidatos, sin ontología cerrada."""
from __future__ import annotations
import hashlib,json,re,unicodedata
from typing import Any,Mapping,Sequence
from jsonschema import Draft202012Validator
POLICY_ID='dialoguevpr_visual_direct_v1';POLICY_VERSION='1.0.0-experimental';PROMPT_VERSION='dialoguevpr-direct-comparison-es-v1';NEUTRAL='No puedo determinarlo';ACTIONS=('ASK','STOP','ABSTAIN');REASONS=('NONE','NO_RELIABLE_POSITIVE_DIFFERENCE','INSUFFICIENT_VISUAL_COVERAGE','AMBIGUOUS_OR_COEXISTENT_FEATURES','PERSPECTIVE_UNRESOLVED','GROUNDING_UNVERIFIABLE')
FORBIDDEN_PUBLIC=re.compile(r'\b(imagen|imágenes|foto|fotografía|cámara|mapillary|candidato|ranking|rank|score|alias|ground truth)\b',re.I);TEMPORARY=re.compile(r'\b(coche|vehículo|autobús|moto|peatón|persona|sombra|luz|iluminación|clima|lluvia|obra|andamio|tienda|comercio|cartel|publicidad)\b',re.I);ABSENCE=re.compile(r'\b(no hay|no tiene|sin [a-záéíóúñ]+|ausencia|carece de|no se ve)\b',re.I)
class DirectVisualError(ValueError):
 def __init__(self,reasons):self.reasons=tuple(sorted(set(reasons)));super().__init__('direct_visual:'+','.join(self.reasons))
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def fold(text):
 value=unicodedata.normalize('NFKD',text.casefold());return ' '.join(''.join(x for x in value if not unicodedata.combining(x)).split())
def schema():
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object','additionalProperties':False,'required':['action','reason','candidate_group_A','candidate_group_B','image_A','image_B','evidence_A','evidence_B','same_referent','practical_exclusivity','permanent_A','permanent_B','perspective_A','perspective_B','alternative_A','alternative_B','neutral_answer','public_question'],'properties':{'action':{'enum':list(ACTIONS)},'reason':{'enum':list(REASONS)},'candidate_group_A':{'enum':['NONE','C1','C2']},'candidate_group_B':{'enum':['NONE','C1','C2']},'image_A':{'enum':['NONE','I1','I2']},'image_B':{'enum':['NONE','I1','I2']},'evidence_A':{'type':'string','maxLength':100},'evidence_B':{'type':'string','maxLength':100},'same_referent':{'enum':['NONE','observer_space','same_building_part','same_road_segment','same_intersection']},'practical_exclusivity':{'enum':['NONE','MUTUALLY_EXCLUSIVE','MAY_COEXIST','UNCERTAIN']},'permanent_A':{'enum':['NONE','YES','NO','UNCERTAIN']},'permanent_B':{'enum':['NONE','YES','NO','UNCERTAIN']},'perspective_A':{'enum':['NONE','INDEPENDENT','DEPENDENT','UNCERTAIN']},'perspective_B':{'enum':['NONE','INDEPENDENT','DEPENDENT','UNCERTAIN']},'alternative_A':{'type':'string','maxLength':40},'alternative_B':{'type':'string','maxLength':40},'neutral_answer':{'enum':['NONE',NEUTRAL]},'public_question':{'type':'string','maxLength':180}}}
def prompt(*,description_original:str,history:Sequence[Mapping[str,Any]]=()):
 transcript=' | '.join(f"P:{x.get('question','')} R:{x.get('answer_literal','')}" for x in history) or 'ninguno'
 return f'''Compara conjuntamente I1 y I2, dos fotografías proxy de C1 y C2. Devuelve un único JSON plano con todos los campos del schema.
Descripción ya conocida: {description_original}
Historial: {transcript}
Tú decides ASK, STOP o ABSTAIN, qué diferencia visual positiva usar, grupos, alternativas y redacción. Para ASK usa C1/I1 y C2/I2 una vez cada uno, describe evidence_A/B observada positivamente, permanente y breve, mismo referente espacial, practical_exclusivity=MUTUALLY_EXCLUSIVE, perspectiva independiente, alternativas declarativas completas y neutral "{NEUTRAL}". Ambas alternativas deben aparecer literalmente en public_question.
No uses ausencia o falta de visibilidad, colores/materiales dudosos, personas, vehículos, comercios, texto, iluminación, orientación izquierda/derecha ni rasgos que puedan coexistir. No menciones imágenes, candidatos, aliases, rankings o scores en public_question. Si no puedes justificar una diferencia positiva, exclusiva, observable y nueva usa STOP/ABSTAIN con campos visuales/textuales vacíos o NONE. Qwen selecciona y redacta; no hay plantilla de pregunta.'''
def build_request(*,description_original:str,history=()):
 text=prompt(description_original=description_original,history=history);doc={'schema_version':'1.0','contract_version':'dialoguevpr-direct-request-v1','request_id':'','policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'prompt_version':PROMPT_VERSION,'prompt':text,'prompt_sha256':hashlib.sha256(text.encode()).hexdigest(),'schema':schema(),'images':[{'image_alias':'I1'},{'image_alias':'I2'}],'generation':{'do_sample':False,'max_new_tokens':512,'automatic_retries':0},'constraints':{'ground_truth_used':False,'scores_used':False,'question_templates_used':False,'independent_pixel_review_required':True}};doc['request_id']='direct-request-sha256-'+hashlib.sha256(canonical({k:v for k,v in doc.items() if k!='request_id'})).hexdigest();return doc
def _tokens(text):return {x for x in re.findall(r'[a-záéíóúñ]+',fold(text)) if len(x)>3}
def validate(payload:Mapping[str,Any],*,request:Mapping[str,Any],description_original:str,history=()):
 errors=list(Draft202012Validator(request['schema']).iter_errors(payload))
 if errors:raise DirectVisualError(['schema:'+errors[0].message])
 if payload['action']!='ASK':
  fields=('candidate_group_A','candidate_group_B','image_A','image_B','same_referent','practical_exclusivity','permanent_A','permanent_B','perspective_A','perspective_B','neutral_answer')
  if payload['reason']=='NONE' or any(payload[x]!='NONE' for x in fields) or any(payload[x] for x in ('evidence_A','evidence_B','alternative_A','alternative_B','public_question')):raise DirectVisualError(['terminal:invariant_violation'])
  return {'action':payload['action'],'status':'valid_terminal','reason':payload['reason']}
 reasons=[]
 if payload['reason']!='NONE':reasons.append('ask:reason_not_none')
 if {payload['candidate_group_A'],payload['candidate_group_B']}!={'C1','C2'}:reasons.append('grounding:candidate_groups')
 expected={'C1':'I1','C2':'I2'}
 if expected.get(payload['candidate_group_A'])!=payload['image_A'] or expected.get(payload['candidate_group_B'])!=payload['image_B']:reasons.append('grounding:image_candidate_mismatch')
 if payload['same_referent']=='NONE':reasons.append('discrimination:referent_missing')
 if payload['practical_exclusivity']!='MUTUALLY_EXCLUSIVE':reasons.append('discrimination:not_exclusive')
 if payload['permanent_A']!='YES' or payload['permanent_B']!='YES':reasons.append('grounding:not_permanent')
 if payload['perspective_A']!='INDEPENDENT' or payload['perspective_B']!='INDEPENDENT':reasons.append('grounding:perspective_dependent')
 for side in ('A','B'):
  evidence=' '.join(payload[f'evidence_{side}'].split());alternative=' '.join(payload[f'alternative_{side}'].split())
  if not evidence:reasons.append(f'grounding:evidence_{side}_empty')
  if TEMPORARY.search(evidence):reasons.append(f'grounding:evidence_{side}_temporary')
  if ABSENCE.search(evidence):reasons.append(f'grounding:evidence_{side}_absence')
  if not alternative or '¿' in alternative or '?' in alternative:reasons.append(f'alternative_{side}:not_declarative')
  if not (_tokens(evidence)&_tokens(alternative)):reasons.append(f'grounding:alternative_{side}_mismatch')
  if alternative.casefold() not in payload['public_question'].casefold():reasons.append(f'question:alternative_{side}_not_literal')
 if fold(payload['alternative_A'])==fold(payload['alternative_B']):reasons.append('discrimination:identical_alternatives')
 known_text=fold(description_original+' '+' '.join(str(x.get('answer_literal','')) for x in history));known_tokens=_tokens(known_text);alt_a=fold(payload['alternative_A']);alt_b=fold(payload['alternative_B'])
 if (alt_a and alt_a in known_text and alt_b and alt_b in known_text) or (_tokens(payload['evidence_A'])-{'tramo','inmediato','estructura'} and _tokens(payload['evidence_A'])-{'tramo','inmediato','estructura'}<=known_tokens and _tokens(payload['evidence_B'])-{'tramo','inmediato'} and _tokens(payload['evidence_B'])-{'tramo','inmediato'}<=known_tokens):reasons.append('question:target_already_known')
 question=' '.join(payload['public_question'].split())
 if not question.endswith('?') or question.count('?')!=1:reasons.append('question:not_simple_complete')
 if FORBIDDEN_PUBLIC.search(question):reasons.append('question:proxy_or_internal')
 if TEMPORARY.search(question):reasons.append('question:temporary')
 if payload['neutral_answer']!=NEUTRAL:reasons.append('question:neutral_invalid')
 if reasons:raise DirectVisualError(reasons)
 return {'action':'ASK','status':'contract_valid_grounding_pending_pixel_review','question':question,'alternatives':{'A':payload['alternative_A'],'B':payload['alternative_B'],'neutral':payload['neutral_answer']},'candidate_groups':{'A':[payload['candidate_group_A']],'B':[payload['candidate_group_B']]},'image_groups':{'A':[payload['image_A']],'B':[payload['image_B']]},'evidence':{'A':payload['evidence_A'],'B':payload['evidence_B']},'same_referent':payload['same_referent'],'perceptual_review_required':True,'potentially_discriminative_pending_review':True}
def review_schema():return {'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object','additionalProperties':False,'required':['reviewer','evidence_A_grounded','evidence_B_grounded','same_referent','practically_exclusive','observable_by_user','question_clear','decision','notes_es'],'properties':{'reviewer':{'type':'string','minLength':2},'evidence_A_grounded':{'type':'boolean'},'evidence_B_grounded':{'type':'boolean'},'same_referent':{'type':'boolean'},'practically_exclusive':{'type':'boolean'},'observable_by_user':{'type':'boolean'},'question_clear':{'type':'boolean'},'decision':{'enum':['approve','reject','insufficient']},'notes_es':{'type':['string','null'],'maxLength':500}}}
