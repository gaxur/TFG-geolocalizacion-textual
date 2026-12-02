"""Contrato V3 con evidencia anidada y grounding relacional fail-closed."""
from __future__ import annotations
from typing import Any,Mapping
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import QUESTION_TYPES,STOP_REASONS,materialize_decision
from research.dialoguevpr_visual_semantic_v2 import VisualSemanticValidationError,validate_natural_language_fields

POLICY_ID='dialoguevpr_qwen3_vl_visual_questions_v3';POLICY_VERSION='3.0.0';PROMPT_VERSION='dialoguevpr-qwen3-vl-visual-question-v3'
class VisualGroundingValidationError(ValueError):
 def __init__(self,reasons):self.reasons=tuple(reasons);super().__init__('grounding_validation: '+','.join(reasons))
def candidate_branch(candidate,aliases):
 images=aliases['candidate_images'][candidate];osm=[ref for ref,row in aliases['osm_descriptions'].items() if row['candidate_alias']==candidate]
 return {'type':'object','additionalProperties':False,'required':['candidate','image','osm_evidence'],'properties':{'candidate':{'const':candidate},'image':{'enum':images},'osm_evidence':{'type':'array','maxItems':8,'uniqueItems':True,'items':{'enum':osm}}}}
def decision_schema_v3(aliases):
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[{'type':'object','additionalProperties':False,'required':['action','question','question_type','selected_evidence','justification'],'properties':{'action':{'const':'ASK'},'question':{'type':'string','minLength':12,'maxLength':140},'question_type':{'enum':list(QUESTION_TYPES)},'selected_evidence':{'type':'array','minItems':2,'maxItems':2,'uniqueItems':True,'items':{'oneOf':[candidate_branch(c,aliases) for c in aliases['candidates']]}},'justification':{'type':'string','minLength':8,'maxLength':240}}},{'type':'object','additionalProperties':False,'required':['action','reason','justification'],'properties':{'action':{'const':'STOP'},'reason':{'enum':list(STOP_REASONS)},'justification':{'type':'string','minLength':8,'maxLength':240}}}]}
def build_prompt_v3(context,aliases):
 history=' | '.join(f"P{i}:{r['question']} R{i}:{r['answer_literal']}" for i,r in enumerate(context.get('history',[]),1)) or 'ninguno';rows=[]
 for candidate in aliases['candidates']:
  images=','.join(aliases['candidate_images'][candidate]);osm=','.join(f"{ref}:{aliases['osm_descriptions'][ref]['feature']}" for ref in aliases['osm'] if aliases['osm_descriptions'][ref]['candidate_alias']==candidate) or 'ninguna';rows.append(f'{candidate}[image={images};osm={osm}]')
 return f'''Genera solo JSON. ASK requiere action, question, question_type, selected_evidence y justification. selected_evidence contiene exactamente dos objetos distintos, cada uno con candidate, su image asociada y solo osm_evidence de ese mismo candidate. STOP requiere action, reason y justification.
Eres Qwen3-VL y decides libremente ASK/STOP, el par, evidencias, tipo y pregunta. Mapillary es evidencia aproximada, no la vista exacta del usuario. Formula una pregunta breve en español, abierta/condicional/de presencia, grounded y útil para distinguir los dos entornos sin presuponer visibilidad. Usa tipos coherentes. En question y justification no escribas aliases, IDs, coordenadas, rankings, scores ni GT; las referencias ya están en selected_evidence. La justification explica en lenguaje natural qué contraste puede aportar la pregunta, sin afirmar visibilidad exacta ni repetir referencias internas. No inventes correspondencias OSM. STOP si no hay contraste seguro. Sin markdown ni texto externo.
Descripción: {context['description_original']}
Transcript: {context['description_effective']}
Historial: {history}
Asociaciones internas autorizadas: {'; '.join(rows)}'''
def validate_and_adapt_v3(payload:Mapping[str,Any],aliases:Mapping[str,Any])->dict[str,Any]:
 validate_natural_language_fields(payload,aliases)
 if payload['action']=='STOP':return dict(payload)
 rows=payload['selected_evidence'];candidates=[r['candidate'] for r in rows];images=[r['image'] for r in rows];osm=[x for r in rows for x in r['osm_evidence']];reasons=[]
 if len(set(candidates))!=2:reasons.append('selected_evidence:duplicate_candidate')
 if len(set(images))!=2:reasons.append('selected_evidence:duplicate_image')
 if len(osm)!=len(set(osm)):reasons.append('selected_evidence:duplicate_osm')
 for row in rows:
  c=row['candidate']
  if row['image'] not in aliases['candidate_images'].get(c,[]):reasons.append('selected_evidence:image_mismatch')
  if any(aliases['osm_descriptions'].get(ref,{}).get('candidate_alias')!=c for ref in row['osm_evidence']):reasons.append('selected_evidence:osm_mismatch')
 if not any(word in payload['justification'].casefold() for word in ('disting','diferenc','contrasta','separ','descartar','confirm')):reasons.append('justification:discriminative_utility_unclear')
 if reasons:raise VisualGroundingValidationError(sorted(set(reasons)))
 return {'action':'ASK','question':payload['question'],'question_type':payload['question_type'],'candidates':candidates,'images':images,'osm_evidence':osm,'justification':payload['justification']}
def materialize_v3(payload,context,aliases,model):return materialize_decision(validate_and_adapt_v3(payload,aliases),context,aliases,model)
