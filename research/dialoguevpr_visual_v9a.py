"""V9a prospectiva: selección adaptativa aceptada, prompt corto y gate agregado."""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path
from typing import Any,Mapping,Sequence
from jsonschema import Draft202012Validator
from research.dialoguevpr_visual_contract_v6 import VisualContractV6Error,fold,schema_v6,validate_v6
from research.dialoguevpr_visual_grounding_v8 import grounding_signal_v8
POLICY_ID='dialoguevpr_qwen3_vl_visual_v9a';POLICY_VERSION='9.0.0-a';PROMPT_VERSION='dialoguevpr-qwen3-vl-visual-v9a'
EGOCENTRIC=re.compile(r'\b(a\s+(mi|tu|la)\s+(izquierda|derecha)|delante\s+de\s+(mi|mí|ti)|detr[aá]s\s+de\s+(mi|mí|ti))\b',re.I)
NEGATIONS={'no','sin','nunca','tampoco','desconozco','ignoro'};STOPWORDS={'hay','una','uno','unos','unas','con','que','del','las','los','por','para','como','puedes','ver','observas','tiene','esta','este','algún','alguna','algun'}
class VisualV9aError(ValueError):
 def __init__(self,reasons):self.reasons=tuple(sorted(set(reasons)));super().__init__('visual_v9a: '+','.join(self.reasons))
def tokens(text):return {x for x in re.findall(r'[a-z0-9áéíóúñ]+',fold(text)) if len(x)>2 and x not in STOPWORDS}
def redundancy_signal(question,description):
 q=tokens(question);d=tokens(description);overlap=len(q&d)/max(1,len(q));qneg=bool(set(fold(question).split())&NEGATIONS);dneg=bool(set(fold(description).split())&NEGATIONS)
 return {'token_overlap_ratio':overlap,'question_negated':qneg,'description_negated':dneg,'redundant_user_fact':overlap>=.70 and qneg==dneg}
def validate_v9a(payload:Mapping[str,Any],aliases:Mapping[str,Any],description_original:str,history=()):
 errors=list(Draft202012Validator(schema_v6(aliases)).iter_errors(payload));reasons=[]
 if errors:raise VisualV9aError(['schema:'+errors[0].message])
 try:validate_v6(payload,aliases,history)
 except VisualContractV6Error as error:reasons.extend(error.reasons)
 if payload['action']!='ASK':
  if reasons:raise VisualV9aError(reasons)
  return {'action':payload['action'],'perceptual_grounding':'not_applicable'}
 signal=grounding_signal_v8(payload['question'])
 if signal['requires_external_location_knowledge']:reasons.append('question:requires_external_location_knowledge')
 if signal['requires_proxy_image_access']:reasons.append('question:requires_proxy_image_access')
 if signal['camera_dependent_relations'] or EGOCENTRIC.search(payload['question']):reasons.append('question:camera_dependent_spatial_relation')
 if signal['exact_text_claim']:reasons.append('question:exact_text_not_cpu_accredited')
 if signal['mutable_distinctive_features']:reasons.append('question:mutable_commercial_feature')
 if signal['out_of_frame_inferences']:reasons.append('question:out_of_frame_inference')
 if signal['generic_only']:reasons.append('question:generic_without_contrastive_attribute')
 if not signal['observational_form']:reasons.append('question:not_directly_observational')
 redundancy=redundancy_signal(payload['question'],description_original)
 if redundancy['redundant_user_fact']:reasons.append('question:redundant_with_user_description')
 if reasons:raise VisualV9aError(reasons)
 return {**signal,'redundancy':redundancy,'perceptual_grounding':'requires_independent_pixel_review','deterministic_status':'eligible_for_review'}
def build_prompt_v9a(context,aliases):
 evidence=[]
 for c in context['candidates']:
  image=','.join(c['image_aliases']);features=','.join(c['osm_feature_families']) or 'ninguna';evidence.append(f"{c['candidate_alias']}[image={image};cartographic_families={features};rank_hidden_from_model=true]")
 history=' | '.join(f"P{x['index']}:{x['question']} R{x['index']}:{x['answer_literal']}" for x in context.get('history',[])) or 'ninguno'
 return f'''Devuelve solo JSON con ASK, STOP o ABSTAIN según el schema.
No hay cuota mínima de ASK. Usa STOP o ABSTAIN si no puedes identificar un contraste visual nuevo, estable, observable y respaldado por al menos dos vistas.

CONTEXTO HUMANO DECLARADO, NO EVIDENCIA VISUAL:
{context['description_original']}

HISTORIAL LITERAL:
{history}

EVIDENCIA VISUAL PROXY AUTORIZADA:
{'; '.join(evidence)}

Si eliges ASK, formula exactamente una pregunta nueva en español. No repitas ni pidas confirmar hechos ya afirmados por la persona. La pregunta debe distinguir las vistas mediante un solo contraste visible y permanente: geometría vial, tipología de fachada, arco, soportal, pasaje completamente visible, balcón, rampa, señalización fija o estructura urbana.
No uses nombres de comercios, farmacia, publicidad, carteles, texto exacto, coches, autobuses, peatones, sombras o meteorología como base. No uses izquierda/derecha/delante/detrás respecto a usuario o cámara. No infieras partes fuera del encuadre. No inventes diferencias: si el contraste no es inequívoco, STOP o ABSTAIN.
Una respuesta negativa o incierta no excluye automáticamente un candidato. La cámara proxy no equivale a la perspectiva del usuario. El host no reescribe preguntas ni genera fallback.'''
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
