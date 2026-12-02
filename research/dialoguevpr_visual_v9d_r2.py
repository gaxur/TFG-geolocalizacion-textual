"""V9d-r2: Qwen selecciona contrast_ref y redacta; host resuelve evidencia/grupos."""
from __future__ import annotations
import hashlib,json,re
from typing import Any,Mapping,Sequence
from jsonschema import Draft202012Validator
from research.dialoguevpr_visual_v9c import TEMPORARY,VALUES,canonical,fold,known_values
from research.dialoguevpr_visual_v9d import ABSTAIN_REASONS,ANCHORS,FORBIDDEN,NEUTRAL_ANSWER,POLICY_ID,STOP_REASONS,VisualV9dError
POLICY_VERSION='9.3.1-contrast-ref-experimental';PROMPT_VERSION='dialoguevpr-v9d-r2-contrast-ref-es-v1'
NOVELTY_TERMS={'corner_building':('edificio de esquina','edificio en esquina'),'continuous_frontage':('fachadas continuas','fachada continua','frente continuo')}
def build_contrast_catalogue(*,evidence_catalogue:Mapping[str,Any],original_description:str,history:Sequence[Mapping[str,Any]]=())->dict[str,Any]:
 known=known_values(original_description,history);known_text=fold(original_description+' '+' '.join(str(x.get('answer_literal','')) for x in history));rows=evidence_catalogue['observations'];families={}
 for row in rows:
  if (row['family'],row['value']) in known or any(term in known_text for term in NOVELTY_TERMS.get(row['value'],())):continue
  families.setdefault(row['family'],{}).setdefault(row['value'],[]).append(dict(row))
 contrasts=[]
 for family,values in sorted(families.items()):
  names=sorted(values)
  for i,left in enumerate(names):
   for right in names[i+1:]:
    a_candidates=sorted({x['candidate_alias'] for x in values[left]});b_candidates=sorted({x['candidate_alias'] for x in values[right]})
    if set(a_candidates)&set(b_candidates):continue
    a_refs=sorted(x['evidence_ref'] for x in values[left]);b_refs=sorted(x['evidence_ref'] for x in values[right]);confidence='HIGH' if all(x['confidence']=='HIGH' for x in [*values[left],*values[right]]) else 'MEDIUM';plausibility='HIGH' if any(x['plausibility']=='HIGH' for x in [*values[left],*values[right]]) else 'MEDIUM'
    contrasts.append({'contrast_ref':f'K{len(contrasts)+1}','family':family,'value_A':left,'value_B':right,'evidence_refs_A':a_refs,'evidence_refs_B':b_refs,'candidate_aliases_A':a_candidates,'candidate_aliases_B':b_candidates,'visual_basis_A':[x['visual_basis_es'] for x in values[left]],'visual_basis_B':[x['visual_basis_es'] for x in values[right]],'confidence':confidence,'plausibility':plausibility})
 return {'schema_version':'1.0','contract_version':'dialoguevpr-v9d-r2-contrast-catalogue-v1','contrasts':contrasts,'known_values':[{'family':x[0],'value':x[1]} for x in sorted(known)],'source_catalogue_id':evidence_catalogue['catalogue_id'],'ground_truth_used':False,'catalogue_id':'v9d-r2-contrasts-sha256-'+hashlib.sha256(canonical(contrasts)).hexdigest()}
def generation_schema(contrast_refs:Sequence[str])->dict[str,Any]:
 ask={'type':'object','additionalProperties':False,'required':['action','contrast_ref','alternative_A','alternative_B','neutral_answer','public_question','reasoning_summary'],'properties':{'action':{'const':'ASK'},'contrast_ref':{'enum':list(contrast_refs)},'alternative_A':{'type':'string','minLength':3,'maxLength':40},'alternative_B':{'type':'string','minLength':3,'maxLength':40},'neutral_answer':{'const':NEUTRAL_ANSWER},'public_question':{'type':'string','minLength':15,'maxLength':180},'reasoning_summary':{'type':'string','minLength':5,'maxLength':160}}}
 terminal=lambda action,reasons:{'type':'object','additionalProperties':False,'required':['action','reason'],'properties':{'action':{'const':action},'reason':{'enum':list(reasons)}}}
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[ask,terminal('STOP',STOP_REASONS),terminal('ABSTAIN',ABSTAIN_REASONS)]}
def build_request(*,catalogue:Mapping[str,Any],original_description:str,history:Sequence[Mapping[str,Any]])->dict[str,Any]:
 rows='; '.join(f"{x['contrast_ref']}:{x['family']} {x['value_A']}[{','.join(x['candidate_aliases_A'])}] vs {x['value_B']}[{','.join(x['candidate_aliases_B'])}] confidence={x['confidence']} plausibility={x['plausibility']}" for x in catalogue['contrasts']) or 'ninguno';transcript=' | '.join(f"P:{x.get('question','')} R:{x.get('answer_literal','')}" for x in history) or 'ninguno';prompt=f'''Devuelve solo JSON ASK, STOP o ABSTAIN. Selecciona libremente el contrast_ref más útil y redacta una pregunta natural en español.
Descripción conocida: {original_description}
Historial: {transcript}
Contrastes host-validados: {rows}
Para ASK usa un contrast_ref existente, redacta alternative_A/B completas (<=40 caracteres), neutral "{NEUTRAL_ANSWER}" y public_question. A y B deben aparecer literalmente completas en public_question. No inventes valores, candidatos ni evidencias: el host derivará grupos/evidencias desde contrast_ref. Prioriza contestabilidad, permanencia, novedad y plausibilidad. No menciones imágenes, cámaras, Mapillary, candidatos, aliases, ranks o scores. STOP/ABSTAIN si ningún contraste merece pregunta. reasoning_summary no se publica. No uses plantillas prefijadas.'''
 doc={'schema_version':'1.0','contract_version':'dialoguevpr-v9d-r2-generation-request-v1','request_id':'','policy_id':POLICY_ID,'policy_version':POLICY_VERSION,'prompt_version':PROMPT_VERSION,'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'schema':generation_schema([x['contrast_ref'] for x in catalogue['contrasts']]),'contrast_catalogue':catalogue,'generation':{'do_sample':False,'max_new_tokens':384,'automatic_retries':0},'constraints':{'question_templates_used':False,'model_selects_contrast_and_wording':True,'host_derives_groups_and_evidence':True,'ground_truth_used':False}};doc['request_id']='v9d-r2-request-sha256-'+hashlib.sha256(canonical({k:v for k,v in doc.items() if k!='request_id'})).hexdigest();return doc
def _anchor(text,value):return any(x in fold(text) for x in ANCHORS[value])
def validate(payload:Mapping[str,Any],*,request:Mapping[str,Any],original_description:str,history:Sequence[Mapping[str,Any]])->dict[str,Any]:
 errors=list(Draft202012Validator(request['schema']).iter_errors(payload))
 if errors:raise VisualV9dError(['schema:'+errors[0].message])
 if payload['action']!='ASK':return {'action':payload['action'],'status':'valid_terminal'}
 by_ref={x['contrast_ref']:x for x in request['contrast_catalogue']['contrasts']};contrast=by_ref.get(payload['contrast_ref']);reasons=[]
 if contrast is None:reasons.append('grounding:unknown_contrast')
 else:
  if set(contrast['candidate_aliases_A'])&set(contrast['candidate_aliases_B']):reasons.append('discrimination:overlapping_groups')
  if contrast['value_A']==contrast['value_B']:reasons.append('discrimination:identical_values')
  if not _anchor(payload['alternative_A'],contrast['value_A']):reasons.append('grounding:alternative_A_mismatch')
  if not _anchor(payload['alternative_B'],contrast['value_B']):reasons.append('grounding:alternative_B_mismatch')
  if (contrast['family'],contrast['value_A']) in known_values(original_description,history) or (contrast['family'],contrast['value_B']) in known_values(original_description,history):reasons.append('question:target_already_known')
 question=' '.join(payload['public_question'].split())
 if not question.endswith('?') or question.count('?')!=1:reasons.append('question:not_simple_complete')
 if FORBIDDEN.search(question):reasons.append('question:internal_or_proxy_reference')
 if TEMPORARY.search(question):reasons.append('question:temporary_or_mutable')
 for group in ('A','B'):
  answer=' '.join(payload[f'alternative_{group}'].split())
  if answer.casefold() not in question.casefold():reasons.append(f'question:alternative_{group}_not_literal')
  if answer.endswith((' de',' con',' hacia',' un',' una',' y',' o')):reasons.append(f'question:alternative_{group}_incomplete')
 if reasons:raise VisualV9dError(reasons)
 return {'action':'ASK','status':'eligible_for_perceptual_review','contrast':contrast,'question':question,'alternatives':{'A':payload['alternative_A'],'B':payload['alternative_B'],'neutral':payload['neutral_answer']},'candidate_groups':{'A':contrast['candidate_aliases_A'],'B':contrast['candidate_aliases_B']},'selected_evidence':[{'group':'A','evidence_ref':x} for x in contrast['evidence_refs_A']]+[{'group':'B','evidence_ref':x} for x in contrast['evidence_refs_B']],'potentially_discriminative':True,'perceptual_review_required':True}
def materialize(payload,validation,model):
 if payload['action']!='ASK':return {'status':'abstained','action':payload['action'],'reason':payload['reason'],'question':None,'model':dict(model)}
 doc={'status':'ask','action':'ASK','question':validation['question'],'question_origin':'qwen3_vl_visual_v9d_r2_contrast_ref','question_type':'model_generated_contrast_ref','contrast_ref':payload['contrast_ref'],'alternatives':validation['alternatives'],'candidate_groups':validation['candidate_groups'],'selected_evidence':validation['selected_evidence'],'contrast':validation['contrast'],'model':dict(model),'potentially_discriminative':True,'perceptual_review_required':True};doc['question_sha256']=hashlib.sha256(doc['question'].encode()).hexdigest();doc['decision_id']='v9d-r2-decision-sha256-'+hashlib.sha256(canonical(doc)).hexdigest();return doc
