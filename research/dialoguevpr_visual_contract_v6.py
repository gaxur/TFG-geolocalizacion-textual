"""Prototipo CPU del contrato visual V6 simplificado; no conectado al runtime."""
from __future__ import annotations
import hashlib,json,re,unicodedata
from typing import Any,Mapping
from jsonschema import Draft202012Validator
from research.dialogue_visual_uncertainty_d106 import UNCERTAINTY_SUFFIX

CONTRACT='dialoguevpr-visual-question-minimal-v6';DECISION_CONTRACT='dialoguevpr-visual-question-decision-v6';QUESTION_MIN=12;QUESTION_MAX=300
STOP_REASONS=('NO_SAFE_DISCRIMINATIVE_FEATURE','INSUFFICIENT_VISUAL_COVERAGE','IMAGE_QUALITY_INSUFFICIENT','BUDGET_EXHAUSTED')
ABSTAIN_REASONS=('PROXY_EVIDENCE_AMBIGUOUS','USER_ANSWERABILITY_UNCERTAIN','GROUNDING_UNVERIFIABLE')
SPATIAL=re.compile(r'\b(frente a|enfrente de|detrás de|delante de|al lado de|junto a|entre|al otro lado de)\b',re.I)
TEMPORARY=re.compile(r'\b(autob[uú]s|coche|autom[oó]vil|motocicleta|moto|peat[oó]n|persona|veh[ií]culo|sombra|lluvia|nieve|nublado|soleado|estacionado|aparcado)\b',re.I)
STABLE=re.compile(r'\b(calle|calzada|acera|intersecci[oó]n|edificio|fachada|balc[oó]n|monumento|torre|puente|plaza|parque|iglesia|estructura|señal|sem[aá]foro|parada|marquesina|carril|bolardo|portal|escalera)\b',re.I)
MOBILE_INFRASTRUCTURE=re.compile(r'\b(parada|marquesina|señal|carril)\b.{0,30}\b(autob[uú]s|taxi|bicicleta)\b|\b(autob[uú]s|taxi|bicicleta)\b.{0,30}\b(parada|marquesina|señal|carril)\b',re.I)
class VisualContractV6Error(ValueError):
 def __init__(self,reasons):self.reasons=tuple(reasons);super().__init__('visual_contract_v6: '+','.join(reasons))
def fold(text):return ''.join(char for char in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(char))
def alias_leaks(text,aliases):return any(re.search(rf'(?<![A-Za-z0-9]){re.escape(value)}(?![A-Za-z0-9])',text) for value in [*aliases['candidates'],*aliases['images'],*aliases['osm']])
def identifier_leak(text,aliases):
 real=[*aliases['candidates'].values(),*aliases['images'].values(),*aliases['osm'].values()];lower=text.casefold();return any(value.casefold() in lower for value in real) or bool(re.search(r'-?\d{1,3}\.\d{3,}\s*[,;]\s*-?\d{1,3}\.\d{3,}',text))
def candidate_branch(candidate,aliases):
 images=aliases['candidate_images'][candidate];osm=[ref for ref,row in aliases['osm_descriptions'].items() if row['candidate_alias']==candidate];return {'type':'object','additionalProperties':False,'required':['candidate','image','osm_evidence'],'properties':{'candidate':{'const':candidate},'image':{'enum':images},'osm_evidence':{'type':'array','maxItems':8,'uniqueItems':True,'items':{'enum':osm}}}}
def geographic_utility_signal(question:str)->dict[str,Any]:
 temporary=sorted(set(x.casefold() for x in TEMPORARY.findall(question)));stable=sorted(set(x.casefold() for x in STABLE.findall(question)));infrastructure=bool(MOBILE_INFRASTRUCTURE.search(question));temporary_primary=bool(temporary) and not stable and not infrastructure
 return {'temporary_features':temporary,'stable_features':stable,'stable_infrastructure_context':infrastructure,'temporary_feature_is_sole_basis':temporary_primary,'classification':'reject_temporary_only' if temporary_primary else 'eligible_for_independent_review','discriminative_utility':'unverified','negative_answer_informativeness':'unverified'}
def schema_v6(aliases):
 ask={'type':'object','additionalProperties':False,'required':['action','question','selected_evidence'],'properties':{'action':{'const':'ASK'},'question':{'type':'string','minLength':QUESTION_MIN,'maxLength':QUESTION_MAX},'selected_evidence':{'type':'array','minItems':2,'maxItems':2,'uniqueItems':True,'items':{'oneOf':[candidate_branch(c,aliases) for c in aliases['candidates']]}}}}
 stop={'type':'object','additionalProperties':False,'required':['action','reason'],'properties':{'action':{'const':'STOP'},'reason':{'enum':list(STOP_REASONS)}}}
 abstain={'type':'object','additionalProperties':False,'required':['action','reason'],'properties':{'action':{'const':'ABSTAIN'},'reason':{'enum':list(ABSTAIN_REASONS)}}};return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[ask,stop,abstain]}
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def validate_v6(payload:Mapping[str,Any],aliases:Mapping[str,Any],history=()):
 errors=list(Draft202012Validator(schema_v6(aliases)).iter_errors(payload))
 if errors:raise VisualContractV6Error(['schema:'+errors[0].message])
 if payload['action']!='ASK':return
 rows=payload['selected_evidence'];candidates=[r['candidate'] for r in rows];images=[r['image'] for r in rows];osm=[x for r in rows for x in r['osm_evidence']];reasons=[]
 if len(set(candidates))!=2:reasons.append('grounding:duplicate_candidate')
 if len(set(images))!=2:reasons.append('grounding:duplicate_image')
 if len(set(osm))!=len(osm):reasons.append('grounding:duplicate_osm')
 for row in rows:
  if row['image'] not in aliases['candidate_images'].get(row['candidate'],[]):reasons.append('grounding:image_mismatch')
  if any(aliases['osm_descriptions'].get(ref,{}).get('candidate_alias')!=row['candidate'] for ref in row['osm_evidence']):reasons.append('grounding:osm_mismatch')
 question=' '.join(payload['question'].strip().split());normalized=fold(question)
 if not question.endswith('?') or question.count('?')!=1:reasons.append('question:incomplete_or_not_simple')
 if alias_leaks(question,aliases) or identifier_leak(question,aliases):reasons.append('question:internal_reference')
 if re.search(r'\b(ground truth|ranking|rank|score|puntuacion|candidato correcto)\b',normalized):reasons.append('question:forbidden_information')
 if any(len(set(re.findall(r'[a-z0-9]+',normalized))&set(re.findall(r'[a-z0-9]+',fold(x.get('question','')))))/max(1,len(set(re.findall(r'[a-z0-9]+',normalized))|set(re.findall(r'[a-z0-9]+',fold(x.get('question',''))))))>=.72 for x in history if x.get('question')):reasons.append('question:repeated')
 if SPATIAL.search(question):reasons.append('question:spatial_relation_requires_separate_evidence_contract')
 if re.search(r'\s+o\s+',question,re.I) and not any(x in normalized for x in ('ambas','ninguna','ninguno','no puedes','no puedo','no lo sabes')):reasons.append('question:comparison_missing_neutral_answer')
 if geographic_utility_signal(question)['temporary_feature_is_sole_basis']:reasons.append('question:temporary_feature_only')
 if reasons:raise VisualContractV6Error(sorted(set(reasons)))
def materialize_v6(payload,aliases,model,history=()):
 validate_v6(payload,aliases,history)
 if payload['action'] in {'STOP','ABSTAIN'}:return {'schema_version':'1.0','contract_version':DECISION_CONTRACT,'status':'abstained','question':None,'question_origin':'vlm_model_abstention','abstention_kind':payload['action'].casefold(),'abstention_reason':payload['reason'],'candidate_refs':[],'image_refs':[],'osm_refs':[],'selected_evidence':[],'model':dict(model),'fallback':None}
 core=' '.join(payload['question'].strip().split());rows=[{'candidate_ref':r['candidate'],'image_ref':r['image'],'osm_refs':list(r['osm_evidence']),'resolved_candidate_id':aliases['candidates'][r['candidate']],'resolved_image_id':aliases['images'][r['image']],'resolved_osm_refs':[aliases['osm'][x] for x in r['osm_evidence']]} for r in payload['selected_evidence']];question=f'{core} {UNCERTAINTY_SUFFIX}';document={'schema_version':'1.0','contract_version':DECISION_CONTRACT,'status':'ask','question':question,'question_core':core,'question_sha256':hashlib.sha256(question.encode()).hexdigest(),'question_origin':'qwen3_vl_visual','selected_evidence':rows,'candidate_refs':[r['candidate_ref'] for r in rows],'image_refs':[r['image_ref'] for r in rows],'osm_refs':[x for r in rows for x in r['osm_refs']],'model':dict(model),'fallback':None,'compatibility_projection':{'contract':'visual-question-flat-refs-v1','lossless':True}};document['decision_id']='dialoguevpr-visual-v6-sha256-'+hashlib.sha256(canonical(document)).hexdigest();return document
def audit_sidecar_v6(payload,decision):
 utility=geographic_utility_signal(payload.get('question','')) if payload['action']=='ASK' else None
 return {'schema_version':'1.0','contract_version':'dialoguevpr-visual-question-audit-v6','decision_id':decision.get('decision_id'),'action':payload['action'],'evidence_count':len(payload.get('selected_evidence',[])),'question_sha256':decision.get('question_sha256'),'grounding_validation':'passed','semantic_safety_validation':'passed','geographic_utility_signal':utility,'discriminative_utility':'unverified','user_answerability':'unverified','proxy_visibility_not_claimed':True,'generated_justification_present':False,'host_explanation_generated':False}
def build_prompt_v6(context,aliases):
 rows=[]
 for candidate in aliases['candidates']:
  images=','.join(aliases['candidate_images'][candidate]);osm=','.join(f"{ref}:{aliases['osm_descriptions'][ref]['feature']}" for ref in aliases['osm'] if aliases['osm_descriptions'][ref]['candidate_alias']==candidate) or 'ninguna';rows.append(f'{candidate}[image={images};osm={osm}]')
 history=' | '.join(f"P{i}:{row.get('question','')} R{i}:{row.get('answer_literal','')}" for i,row in enumerate(context.get('history',[]),1)) or 'ninguno'
 return f'''Genera solo JSON V6. ASK={{"action":"ASK","question":"¿...?","selected_evidence":[dos objetos grounded]}}. STOP={{"action":"STOP","reason":"..."}}. ABSTAIN={{"action":"ABSTAIN","reason":"..."}}.
Decide libremente ASK, STOP o ABSTAIN, selecciona dos candidatos/evidencias y formula una única pregunta breve en español. Prioriza rasgos geográficamente estables: calles, intersecciones, edificios, fachadas, formas arquitectónicas, balcones, monumentos, estructuras permanentes y señalización fija verificable. Trata con cautela comercios, rótulos, toldos, cierres y mobiliario. No bases la pregunta principalmente en autobuses, coches, motos, peatones, vehículos estacionados, sombras o meteorología; sí puedes preguntar por infraestructura estable relacionada, como una parada señalizada, si está grounded. La ausencia actual de un objeto móvil no descarta una ubicación.
La evidencia Mapillary es proxy y no la vista exacta del usuario. Busca una incertidumbre realmente discriminativa, estable y potencialmente observable; si no existe, usa STOP o ABSTAIN. No inventes relaciones espaciales, visibilidad, nombres ilegibles, GT, coordenadas, rankings o scores. No reveles aliases. Las comparativas deben permitir ambas, ninguna o no puedo comprobarlo. Sin markdown ni explicación fuera del JSON.
Descripción: {context['description_original']}
Transcript: {context['description_effective']}
Historial: {history}
Asociaciones internas autorizadas: {'; '.join(rows)}'''
