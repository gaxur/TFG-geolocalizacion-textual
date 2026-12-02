"""Política D107 para referencias al medio en preguntas visuales."""
from __future__ import annotations
import hashlib,json,re,unicodedata
from typing import Any,Mapping
from research.dialogue_visual_compact_d105 import build_alias_map
from research.dialogue_visual_uncertainty_d106 import UNCERTAINTY_SUFFIX,materialize,strip_host_suffix,validate_core_text,repeated,validate_refs

POLICY_ID="dialogue_visual_reference_policy_d107_v1";POLICY_VERSION="1.0.0";CONTRACT="dialogue-visual-reference-validation-d107-v1"
SAFE_MEDIA_LOCATIVES=(r"\s+en\s+(?:la|esta|esa)\s+imagen(?=\?)",r"\s+en\s+(?:la|esta|esa)\s+foto(?=\?)",r"\s+en\s+(?:la|esta|esa)\s+fotograf[ií]a(?=\?)")
UNSAFE_MEDIA=(r"\b(?:primera|segunda|tercera|última|ultima)\s+(?:imagen|foto|fotograf[ií]a)\b",r"\b(?:imagen|foto|fotograf[ií]a)\s+(?:de\s+la\s+)?(?:izquierda|derecha|anterior|siguiente)\b",r"\b(?:cuál|cual|qué|que)\s+de\s+(?:las|estas|esas)\s+(?:imágenes|imagenes|fotos|fotograf[ií]as)\b",r"\b(?:aparece|aparecen|se\s+muestra|se\s+observa|está\s+fotografiad[oa]|esta\s+fotografiad[oa])\s+en\s+(?:la|esta|esa)\s+(?:imagen|foto|fotograf[ií]a)\b",r"\b(?:primer\s+plano|encuadre|perspectiva\s+de\s+la\s+imagen|cámara\s+apunta|camara\s+apunta|fuera\s+de\s+la\s+imagen)\b")
INTERNAL=(r"\b(?:candidato|candidata|candidate|slot|opción|opcion|alternativa|resultado|hipótesis|hipotesis|ranking|rank|score|puntuación|puntuacion)\b",r"\b(?:C|I)\d+\b",r"\b(?:primer|segundo|tercer)\s+(?:candidato|resultado|puesto)\b",r"\btop[-\s]?\d+\b")
MEDIA_WORD=r"\b(?:imagen|imágenes|imagenes|foto|fotos|fotograf[ií]a|fotograf[ií]as|captura|fotograma|panel|encuadre)\b"
PRESUPPOSITION=(r"^¿?\s*d[oó]nde\s+(?:está|esta|se\s+encuentra)\b",r"\b(?:el|la)\s+[a-záéíóúüñ]+(?:\s+[a-záéíóúüñ]+){0,3}\?")

class ReferencePolicyError(ValueError):pass
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(value):return hashlib.sha256(canonical(value)).hexdigest()
def fold(text):return ''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c))
def matches(patterns,text):
 output=[]
 for rule_index,pattern in enumerate(patterns,1):
  for match in re.finditer(pattern,text,re.IGNORECASE):output.append({'rule_id':f'rule-{rule_index:02d}','start':match.start(),'end':match.end(),'matched_text':text[match.start():match.end()]})
 return sorted(output,key=lambda row:(row['start'],row['end'],row['rule_id']))

def validate_question_semantics(core:str,context:Mapping[str,Any],aliases:Mapping[str,Any],payload:Mapping[str,Any])->None:
 validate_core_text(core,aliases);validate_refs(payload,aliases)
 if repeated(core,list(context.get('history',[]))):raise ReferencePolicyError('pregunta repetida')

def apply_policy(*,source_decision:Mapping[str,Any],context:Mapping[str,Any],alias_map:Mapping[str,Any],source_identity:Mapping[str,Any],policy_sha256:str)->dict[str,Any]:
 if source_decision.get('action')=='STOP':
  category='ACCEPT';core=None;output_decision=dict(source_decision);reason_codes=['MODEL_STOP_UNCHANGED'];found=[];operation='none';removed=None
 elif source_decision.get('action')!='ASK':raise ReferencePolicyError('acción D106 incompatible')
 else:
  core=source_decision.get('question_core');grounding=source_decision.get('grounding') or {};payload={'a':'A','q':core,'c':list(grounding.get('slot_refs',[])),'i':list(grounding.get('image_refs',[]))};unsafe=matches(UNSAFE_MEDIA,core);internal=matches(INTERNAL,core);safe=matches(SAFE_MEDIA_LOCATIVES,core);media=matches((MEDIA_WORD,),core);reason_codes=[];found=[{**row,'normalized_class':'unsafe_media_reference'} for row in unsafe]+[{**row,'normalized_class':'internal_reference'} for row in internal]
  if unsafe or internal:
   category='REJECT';operation='none';removed=None;output_decision=None;reason_codes+=['UNSAFE_MEDIA_REFERENCE'] if unsafe else [];reason_codes+=['INTERNAL_REFERENCE'] if internal else []
  elif len(safe)==1 and len(media)==1:
   validate_refs(payload,alias_map);match=safe[0];transformed=(core[:match['start']]+core[match['end']:]).replace('  ',' ').strip();validate_question_semantics(transformed,context,alias_map,{**payload,'q':transformed});category='TRANSFORM';operation='delete_exact_span';removed=core[match['start']:match['end']];found=[{**match,'normalized_class':'media_locative'}];output_decision=materialize({**payload,'q':transformed},context,alias_map);reason_codes=['MEDIA_LOCATIVE_REMOVED']
  elif media:
   category='REJECT';operation='none';removed=None;output_decision=None;found=[{**row,'normalized_class':'unclassified_media_reference'} for row in media];reason_codes=['MEDIA_REFERENCE_NOT_SAFELY_REMOVABLE']
  else:
   validate_question_semantics(core,context,alias_map,payload);category='ACCEPT';operation='none';removed=None;output_decision=dict(source_decision);reason_codes=['NO_MEDIA_OR_INTERNAL_REFERENCE']
  if any(re.search(pattern,core,re.IGNORECASE) for pattern in PRESUPPOSITION):reason_codes.append('PRESUPPOSITION_REQUIRES_HUMAN_REVIEW')
 document={'schema_version':'1.0','contract_version':CONTRACT,'validation_id':'','policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'policy_sha256':policy_sha256,'source_identity':dict(source_identity),'source_decision_sha256':source_decision.get('decision_sha256'),'source_core':core,'source_core_sha256':hashlib.sha256((core or '').encode()).hexdigest() if core is not None else None,'source_question':source_decision.get('question'),'category':category,'reason_codes':sorted(set(reason_codes)),'matches':found,'transformation':{'operation':operation,'removed_text':removed,'output_core':output_decision.get('question_core') if output_decision and output_decision.get('action')=='ASK' else None,'output_core_sha256':output_decision.get('question_core_sha256') if output_decision else None},'output_decision':output_decision,'slot_refs':list((source_decision.get('grounding') or {}).get('slot_refs',[])),'image_refs':list((source_decision.get('grounding') or {}).get('image_refs',[])),'resolved_candidate_slots':list((source_decision.get('grounding') or {}).get('resolved_candidate_slots',[])),'resolved_image_ids':list((source_decision.get('grounding') or {}).get('resolved_image_ids',[])),'automatic_checks_passed':category in {'ACCEPT','TRANSFORM'},'human_review_required':True,'publishable':False,'ground_truth_used':False,'limitations':['textual_policy_does_not_prove_visual_grounding','textual_policy_does_not_prove_candidate_discrimination']};document['validation_id']='d107-validation-sha256-'+sha({k:v for k,v in document.items() if k!='validation_id'});return document

def validate_human_review(review:Mapping[str,Any],package:Mapping[str,Any])->dict[str,Any]:
 if review.get('package_id')!=package.get('package_id') or review.get('validation_id')!=package.get('policy_validation',{}).get('validation_id'):raise ReferencePolicyError('review no pertenece al package')
 if review.get('ground_truth_used') is not False or review.get('blindness')!={'ground_truth_visible':False,'ranking_scores_visible':False,'candidate_real_ids_visible':False,'other_review_visible':False}:raise ReferencePolicyError('review contaminada')
 if review.get('status')=='pending':
  if review.get('decision')!='pending' or review.get('reviewer_pseudonym') is not None or review.get('reviewed_at_utc') is not None:return dict(review)
  return dict(review)
 if review.get('status')!='reviewed' or not review.get('reviewer_pseudonym') or not review.get('reviewed_at_utc') or review.get('decision') not in {'accept','accept_transformed','reject','unresolved'} or not review.get('justification_es'):raise ReferencePolicyError('review terminal incompleta')
 rows=review.get('image_reviews',[])
 if len(rows)!=2 or {row.get('image_ref') for row in rows}!={'I1','I2'} or any(row.get('crosswalk_visibility')=='pending' or row.get('distinguishable')=='pending' or row.get('occlusion')=='pending' for row in rows):raise ReferencePolicyError('review de imágenes incompleta')
 if review['candidate_discrimination']=='pending' or review['user_answerable_in_situ']=='pending' or review['presupposition_safe']=='pending':raise ReferencePolicyError('checks humanos pendientes')
 if review['decision'] in {'accept','accept_transformed'}:
  if review['candidate_discrimination']!='supported' or review['user_answerable_in_situ']!='yes' or review['presupposition_safe']!='pass':raise ReferencePolicyError('aceptación sin criterios suficientes')
  visible={row['image_ref'] for row in rows if row['crosswalk_visibility']=='visible'}
  if visible!={'I1','I2'}:raise ReferencePolicyError('aceptación sin evidencia visible en ambos lados')
 return dict(review)
