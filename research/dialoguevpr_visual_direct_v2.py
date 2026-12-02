"""Direct v2: comparación visual sin descripción en prompt; novedad validada en host."""
from __future__ import annotations
import hashlib,json,re,unicodedata
from typing import Any,Mapping,Sequence
from jsonschema import Draft202012Validator
POLICY_ID='dialoguevpr_visual_direct_v2';POLICY_VERSION='2.0.0-experimental';PROMPT_VERSION='dialoguevpr-direct-v2-pixels-only-es';NEUTRAL='No puedo determinarlo';ACTIONS=('ASK','STOP','ABSTAIN');REASONS=('NONE','NO_RELIABLE_POSITIVE_DIFFERENCE','INSUFFICIENT_VISUAL_COVERAGE','AMBIGUOUS_OR_COEXISTENT_FEATURES','PERSPECTIVE_UNRESOLVED','GROUNDING_UNVERIFIABLE')
FORBIDDEN=re.compile(r'\b(imagen|imágenes|foto|fotografía|cámara|mapillary|candidato|ranking|rank|score|alias|ground truth)\b',re.I);TEMPORARY=re.compile(r'\b(coche|vehículo|autobús|moto|peatón|persona|sombra|iluminación|clima|lluvia|obra|andamio|tienda|comercio|cartel|publicidad)\b',re.I);ABSENCE=re.compile(r'\b(no hay|no tiene|sin [a-záéíóúñ]+|ausencia|carece de|no se ve)\b',re.I);STOPWORDS={'este','esta','esto','tramo','espacio','edificio','calle','tiene','presenta','encuentra','visual','zona','forma','lado'}
CONCEPTS={'COVERED':('cubiert','soportal','pasaje techado'),'OPEN_AIR':('aire libre','abiert'),'LINEAR':('lineal','rect'),'INTERSECTION':('interseccion','cruce','varios brazos'),'SQUARE':('plaza','espacio amplio'),'STAIRS':('escalera','escalones')}
class DirectV2Error(ValueError):
 def __init__(self,reasons):self.reasons=tuple(sorted(set(reasons)));super().__init__('direct_v2:'+','.join(self.reasons))
def fold(text):
 value=unicodedata.normalize('NFKD',text.casefold());return ' '.join(''.join(x for x in value if not unicodedata.combining(x)).split())
def tokens(text):return {x for x in re.findall(r'[a-záéíóúñ]+',fold(text)) if len(x)>3 and x not in STOPWORDS}
def similarity(a,b):
 left,right=tokens(a),tokens(b)
 return len(left&right)/max(1,len(left|right))
def concepts(text):
 normalized=fold(text);return {name for name,terms in CONCEPTS.items() if any(term in normalized for term in terms)}
def semantically_equivalent(a,b):
 left,right=concepts(a),concepts(b)
 return bool(left and left==right) or similarity(a,b)>=.72
def semantically_supported(evidence,alternative):return bool(tokens(evidence)&tokens(alternative) or concepts(evidence)&concepts(alternative))
def schema():return {'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object','additionalProperties':False,'required':['action','reason','candidate_A','candidate_B','image_A','image_B','evidence_A','evidence_B','visual_difference','alternative_A','alternative_B','neutral_answer','public_question'],'properties':{'action':{'enum':list(ACTIONS)},'reason':{'enum':list(REASONS)},'candidate_A':{'enum':['NONE','C1','C2']},'candidate_B':{'enum':['NONE','C1','C2']},'image_A':{'enum':['NONE','I1','I2']},'image_B':{'enum':['NONE','I1','I2']},'evidence_A':{'type':'string','maxLength':90},'evidence_B':{'type':'string','maxLength':90},'visual_difference':{'type':'string','maxLength':100},'alternative_A':{'type':'string','maxLength':40},'alternative_B':{'type':'string','maxLength':40},'neutral_answer':{'enum':['NONE',NEUTRAL]},'public_question':{'type':'string','maxLength':180}}}
def prompt():return f'''Compara directamente I1 y I2 píxel a píxel. No tienes descripción previa: identifica una diferencia visual positiva entre el mismo referente local de ambas escenas. Devuelve un único JSON plano con todos los campos del schema.
Tú decides ASK, STOP o ABSTAIN. Para ASK usa C1/I1 y C2/I2, evidence_A/B positivas y distintas, visual_difference concreta, alternativas declarativas distintas y neutral "{NEUTRAL}". Ambas alternativas deben aparecer literalmente en una sola public_question. No uses ausencia/falta de visibilidad, elementos temporales, texto/comercios, colores/materiales dudosos, iluminación, orientación izquierda/derecha ni rasgos compatibles simultáneamente. No copies una frase común para ambos lados. No menciones imágenes/candidatos/aliases/ranks/scores en public_question. Si no hay diferencia fiable, STOP/ABSTAIN con aliases NONE y strings vacíos. Qwen selecciona y redacta; no hay ontología ni plantilla.'''
def build_request():
 text=prompt();doc={'schema_version':'1.0','contract_version':'dialoguevpr-direct-v2-request-v1','request_id':'','policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'prompt_version':PROMPT_VERSION,'prompt':text,'prompt_sha256':hashlib.sha256(text.encode()).hexdigest(),'schema':schema(),'images':[{'image_alias':'I1'},{'image_alias':'I2'}],'generation':{'do_sample':False,'max_new_tokens':512,'automatic_retries':0},'constraints':{'description_sent_to_model':False,'history_sent_to_model':False,'ground_truth_used':False,'scores_used':False,'question_templates_used':False,'pixel_review_required':True}};doc['request_id']='direct-v2-request-sha256-'+hashlib.sha256(json.dumps({k:v for k,v in doc.items() if k!='request_id'},sort_keys=True,separators=(',',':')).encode()).hexdigest();return doc
def validate(payload:Mapping[str,Any],*,request:Mapping[str,Any],description_original:str,history:Sequence[Mapping[str,Any]]=()):
 errors=list(Draft202012Validator(request['schema']).iter_errors(payload))
 if errors:raise DirectV2Error(['schema:'+errors[0].message])
 if payload['action']!='ASK':
  aliases=('candidate_A','candidate_B','image_A','image_B','neutral_answer')
  if payload['reason']=='NONE' or any(payload[x]!='NONE' for x in aliases) or any(payload[x] for x in ('evidence_A','evidence_B','visual_difference','alternative_A','alternative_B','public_question')):raise DirectV2Error(['terminal:invariant_violation'])
  return {'action':payload['action'],'status':'valid_terminal','reason':payload['reason']}
 reasons=[]
 if payload['reason']!='NONE':reasons.append('ask:reason_not_none')
 if {payload['candidate_A'],payload['candidate_B']}!={'C1','C2'}:reasons.append('grounding:candidate_aliases')
 expected={'C1':'I1','C2':'I2'}
 if expected.get(payload['candidate_A'])!=payload['image_A'] or expected.get(payload['candidate_B'])!=payload['image_B']:reasons.append('grounding:image_candidate_mismatch')
 evidence_a,evidence_b=payload['evidence_A'].strip(),payload['evidence_B'].strip();alt_a,alt_b=payload['alternative_A'].strip(),payload['alternative_B'].strip();difference=payload['visual_difference'].strip()
 for side,text in (('A',evidence_a),('B',evidence_b)):
  if not text:reasons.append(f'grounding:evidence_{side}_empty')
  if TEMPORARY.search(text):reasons.append(f'grounding:evidence_{side}_temporary')
  if ABSENCE.search(text):reasons.append(f'grounding:evidence_{side}_absence')
 if fold(evidence_a)==fold(evidence_b):reasons.append('discrimination:identical_evidence')
 elif semantically_equivalent(evidence_a,evidence_b):reasons.append('discrimination:paraphrased_evidence')
 if not difference:reasons.append('discrimination:difference_empty')
 if ABSENCE.search(difference):reasons.append('discrimination:difference_uses_absence')
 if fold(alt_a)==fold(alt_b):reasons.append('discrimination:identical_alternatives')
 elif semantically_equivalent(alt_a,alt_b):reasons.append('discrimination:equivalent_alternatives')
 for side,evidence,alternative in (('A',evidence_a,alt_a),('B',evidence_b,alt_b)):
  if not alternative or '¿' in alternative or '?' in alternative:reasons.append(f'alternative_{side}:not_declarative')
  if not semantically_supported(evidence,alternative):reasons.append(f'grounding:alternative_{side}_mismatch')
  if alternative.casefold() not in payload['public_question'].casefold():reasons.append(f'question:alternative_{side}_not_literal')
 known=fold(description_original+' '+' '.join(str(x.get('answer_literal','')) for x in history))
 if evidence_a and fold(evidence_a) in known and evidence_b and fold(evidence_b) in known:reasons.append('question:copied_known_description')
 question=' '.join(payload['public_question'].split())
 if not question.endswith('?') or question.count('?')!=1:reasons.append('question:not_single_complete')
 if FORBIDDEN.search(question):reasons.append('question:proxy_or_internal')
 if payload['neutral_answer']!=NEUTRAL:reasons.append('question:neutral_invalid')
 if reasons:raise DirectV2Error(reasons)
 return {'action':'ASK','status':'contract_valid_semantic_distinction_pending_pixel_review','question':question,'alternatives':{'A':alt_a,'B':alt_b,'neutral':payload['neutral_answer']},'candidate_groups':{'A':[payload['candidate_A']],'B':[payload['candidate_B']]},'image_groups':{'A':[payload['image_A']],'B':[payload['image_B']]},'evidence':{'A':evidence_a,'B':evidence_b},'visual_difference':difference,'lexical_similarity':{'evidence':similarity(evidence_a,evidence_b),'alternatives':similarity(alt_a,alt_b)},'semantic_distinction_pending_pixel_review':True,'perceptual_review_required':True}
def review_schema():return {'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object','additionalProperties':False,'required':['reviewer','evidence_A_grounded','evidence_B_grounded','same_referent','difference_real','practically_exclusive','perspective_safe','observable_by_user','question_clear','alternatives_unambiguous','decision','notes_es'],'properties':{'reviewer':{'type':'string','minLength':2},'evidence_A_grounded':{'type':'boolean'},'evidence_B_grounded':{'type':'boolean'},'same_referent':{'type':'boolean'},'difference_real':{'type':'boolean'},'practically_exclusive':{'type':'boolean'},'perspective_safe':{'type':'boolean'},'observable_by_user':{'type':'boolean'},'question_clear':{'type':'boolean'},'alternatives_unambiguous':{'type':'boolean'},'decision':{'enum':['approve','reject','insufficient']},'notes_es':{'type':['string','null'],'maxLength':500}}}
