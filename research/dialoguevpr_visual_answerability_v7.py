"""Prototipo CPU post-V6 para contestabilidad observacional; no conectado a runtime."""
from __future__ import annotations
import re
from typing import Any,Mapping
from research.dialoguevpr_visual_contract_v6 import fold,geographic_utility_signal,validate_v6

POLICY_ID='dialoguevpr_qwen3_vl_visual_answerability_v7';POLICY_VERSION='7.0.0';PROMPT_VERSION='dialoguevpr-qwen3-vl-visual-answerability-v7'
IDENTIFICATION_PATTERNS=(
 (r'^¿?en qu[eé]\s+(intersecci[oó]n|calle|barrio|plaza|lugar|zona)\b','identify_location'),
 (r'^¿?(cu[aá]l|c[oó]mo)\s+se\s+llama\s+(la\s+)?(calle|intersecci[oó]n|plaza|barrio|lugar)\b','name_location'),
 (r'^¿?d[oó]nde\s+(est[aá]s|te\s+encuentras|se\s+encuentra)\b','state_location'),
 (r'\b(coordenadas?|latitud|longitud|c[oó]digo\s+postal)\b','coordinate_or_address_knowledge'),
)
OBSERVATIONAL_OPEN=re.compile(r'^¿?(qu[eé]\s+ves|c[oó]mo\s+es|qu[eé]\s+caracter[ií]sticas?\s+tiene|describe|puedes\s+describir)\b',re.I)
OBSERVATIONAL_CLOSED=re.compile(r'^¿?(ves|hay|puedes\s+ver|puedes\s+observar|observas|la\s+calle\s+tiene|el\s+edificio\s+presenta|la\s+intersecci[oó]n\s+tiene)\b',re.I)
DEFINITE_PRESUPPOSITION=re.compile(r'^¿?(qu[eé]|cu[aá]l|c[oó]mo|d[oó]nde|cu[aá]ntos?)\b.*\b(el|la|los|las)\b',re.I)
GENERIC_FEATURES=re.compile(r'\b(edificio|calle|fachada|balcones?|intersecci[oó]n|[aá]rboles?)\b',re.I)
SPECIFIC_ATTRIBUTES=re.compile(r'\b(curv[ao]s?|piedra|ladrillo|gris|rojo|anaranjad[ao]|negros?|monumental|varios\s+carriles|bolardos?|torre|arcos?|columnas?)\b',re.I)
class VisualAnswerabilityV7Error(ValueError):
 def __init__(self,reasons):self.reasons=tuple(reasons);super().__init__('visual_answerability_v7: '+','.join(reasons))
def answerability_signal(question:str)->dict[str,Any]:
 normalized=fold(' '.join(question.strip().split()));external=[]
 for pattern,reason in IDENTIFICATION_PATTERNS:
  if re.search(pattern,normalized,re.I):external.append(reason)
 observable_open=bool(OBSERVATIONAL_OPEN.search(normalized));observable_closed=bool(OBSERVATIONAL_CLOSED.search(normalized));presupposition=bool(DEFINITE_PRESUPPOSITION.search(normalized)) and not (observable_open or observable_closed);generic=sorted(set(x.casefold() for x in GENERIC_FEATURES.findall(normalized)));specific=sorted(set(x.casefold() for x in SPECIFIC_ATTRIBUTES.findall(normalized)));utility=geographic_utility_signal(question)
 return {'external_knowledge_reasons':external,'requires_map_or_location_knowledge':bool(external),'observational_form':observable_open or observable_closed,'observational_open':observable_open,'observational_closed':observable_closed,'definite_presupposition_signal':presupposition,'generic_features':generic,'specific_attributes':specific,'genericity':'requires_discriminative_review' if generic and not specific else 'specific_or_mixed','temporal_stability':utility['classification'],'temporary_feature_is_sole_basis':utility['temporary_feature_is_sole_basis'],'deterministic_answerability':'reject' if external or presupposition or utility['temporary_feature_is_sole_basis'] else 'eligible_for_perceptual_review','discriminative_utility':'unverified','observability':'unverified' if not external else 'not_observable_without_external_knowledge','negative_answer_interpretation':'non_exclusionary_due_to_proxy_occlusion_and_time'}
def validate_answerability_v7(payload:Mapping[str,Any],aliases:Mapping[str,Any],history=())->dict[str,Any]:
 validate_v6(payload,aliases,history)
 if payload['action']!='ASK':return {'action':payload['action'],'deterministic_answerability':'not_applicable'}
 signal=answerability_signal(payload['question']);reasons=[]
 if signal['requires_map_or_location_knowledge']:reasons.append('question:requires_external_location_knowledge')
 if signal['definite_presupposition_signal']:reasons.append('question:definite_presupposition')
 if signal['temporary_feature_is_sole_basis']:reasons.append('question:temporary_feature_only')
 if reasons:raise VisualAnswerabilityV7Error(reasons)
 return signal
def build_prompt_v7(context,aliases):
 from research.dialoguevpr_visual_contract_v6 import build_prompt_v6
 base=build_prompt_v6(context,aliases)
 return base.replace('La evidencia Mapillary es proxy y no la vista exacta del usuario.','La persona no sabe necesariamente dónde está. La pregunta debe poder responderse observando o recordando el entorno, sin mapa, coordenadas, nombres de calles, barrio ni identificación previa del lugar. Pregunta por lo que ve: presencia, apariencia, geometría o una descripción observable. Las preguntas abiertas son válidas si piden describir rasgos visibles, no identificar la ubicación. La evidencia Mapillary es proxy y no la vista exacta del usuario.').replace('Busca una incertidumbre realmente discriminativa, estable y potencialmente observable;','Busca una incertidumbre realmente discriminativa, estable y potencialmente observable. Considera si sí, no, no lo sé o no puedo comprobarlo aportarían información, sin tratar una respuesta negativa como descarte automático;')
