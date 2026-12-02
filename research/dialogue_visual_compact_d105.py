"""Contrato compacto D105 para decisiones visuales grounded ASK/STOP."""
from __future__ import annotations
import hashlib,json,re,unicodedata
from typing import Any,Mapping
from jsonschema import Draft202012Validator

COMPACT_CONTRACT="dialogue-visual-compact-decision-v1"
NORMALIZED_CONTRACT="dialogue-visual-generative-decision-v2"
MODEL_STOP_REASONS={"D":"NO_DISCRIMINATIVE_VISIBLE_FEATURE","C":"INSUFFICIENT_CANDIDATE_COVERAGE","Q":"IMAGE_QUALITY_INSUFFICIENT","A":"AMBIGUOUS_OR_SHARED_EVIDENCE"}

class CompactDecisionError(ValueError):pass
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def _fold(text):return ''.join(x for x in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(x))

def build_alias_map(context:Mapping[str,Any])->dict[str,Any]:
 images={row['image_id']:f"I{index}" for index,row in enumerate(context['images'],1)};slots={row['slot_id']:f"C{index}" for index,row in enumerate(context['candidates'],1)}
 if len(images)>8 or len(slots)>6:raise CompactDecisionError('presupuesto alias excedido')
 associations={}
 for row in context['candidates']:
  alias=slots[row['slot_id']];associations[alias]=[images[value] for value in row['selected_image_ids'] if value in images]
 document={'contract_version':'dialogue-visual-compact-alias-map-v1','context_id':context['context_id'],'slots':{value:key for key,value in slots.items()},'images':{value:key for key,value in images.items()},'associations':associations}
 document['alias_map_id']='compact-alias-map-sha256-'+hashlib.sha256(canonical(document)).hexdigest();return document

def compact_schema(alias_map:Mapping[str,Any])->dict[str,Any]:
 slots=sorted(alias_map['slots']);images=sorted(alias_map['images'])
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[{'type':'object','additionalProperties':False,'required':['a','q','c','i'],'properties':{'a':{'const':'A'},'q':{'type':'string','minLength':20,'maxLength':180},'c':{'type':'array','minItems':2,'maxItems':2,'uniqueItems':True,'items':{'enum':slots}},'i':{'type':'array','minItems':2,'maxItems':4,'uniqueItems':True,'items':{'enum':images}}}},{'type':'object','additionalProperties':False,'required':['a','r'],'properties':{'a':{'const':'S'},'r':{'enum':sorted(MODEL_STOP_REASONS)}}}]}

def build_compact_prompt(context:Mapping[str,Any],alias_map:Mapping[str,Any])->str:
 history=' | '.join(f"P{n}:{x.get('question','')} R{n}:{x.get('answer_literal','')} ({x.get('answer_interpretation',{}).get('kind','unknown')})" for n,x in enumerate(context.get('history',[]),1)) or 'ninguno';panel='; '.join(f"{slot}={','.join(images) or 'sin imagen'}" for slot,images in alias_map['associations'].items())
 return f"""Genera una decisión visual JSON compacta. ASK={{"a":"A","q":"pregunta breve","c":["C?","C?"],"i":["I?","I?"]}}. STOP={{"a":"S","r":"D|C|Q|A"}}.
ASK debe usar una sola diferencia visible, comparar exactamente dos slots, citar solo imágenes asociadas a esos slots y preguntar en español sin revelar aliases/IDs/coordenadas/ranks. Debe permitir «no lo sé» o «no puedo comprobarlo». STOP si no hay pregunta visible, discriminativa y respondible. Sin markdown ni explicación adicional.
Original: {context['description_original']}
Texto CT2L: {context['description_effective']}
Historial: {history}
Panel: {panel}"""

def validate_compact(payload:Mapping[str,Any],context:Mapping[str,Any],alias_map:Mapping[str,Any])->dict[str,Any]:
 errors=list(Draft202012Validator(compact_schema(alias_map)).iter_errors(payload))
 if errors:raise CompactDecisionError('schema compacto: '+errors[0].message)
 if payload['a']=='S':return {'schema_version':'1.0','contract_version':NORMALIZED_CONTRACT,'action':'STOP','question':None,'grounding':None,'abstention_reason':MODEL_STOP_REASONS[payload['r']],'generation_contract':COMPACT_CONTRACT}
 question=payload['q'];folded=_fold(question)
 if '?' not in question or not any(x in folded for x in ('no lo se','no lo sabes','no puedo','no puedes','no se distingue','no puedo comprobar','no puedes comprobar')):raise CompactDecisionError('pregunta sin incertidumbre')
 if any(alias.casefold() in question.casefold() for alias in [*alias_map['slots'],*alias_map['images']]):raise CompactDecisionError('pregunta expone alias')
 real_ids=[*alias_map['slots'].values(),*alias_map['images'].values()]
 if any(value.casefold() in question.casefold() for value in real_ids) or re.search(r'-?\d{1,3}\.\d{3,}',question):raise CompactDecisionError('pregunta expone identificador o coordenada')
 slots=payload['c'];images=payload['i'];allowed={image for slot in slots for image in alias_map['associations'][slot]}
 if not set(images)<=allowed or any(not set(alias_map['associations'][slot])&set(images) for slot in slots):raise CompactDecisionError('grounding slot-imagen inválido')
 prior=[row.get('question','') for row in context.get('history',[])]
 normalized=lambda value:set(re.findall(r'[a-z0-9]+',_fold(value)))
 if any(len(normalized(question)&normalized(value))/max(1,len(normalized(question)|normalized(value)))>=.72 for value in prior if value):raise CompactDecisionError('pregunta repetida')
 return {'schema_version':'1.0','contract_version':NORMALIZED_CONTRACT,'action':'ASK','question':question,'grounding':{'slot_refs':slots,'image_refs':images,'resolved_candidate_slots':[alias_map['slots'][x] for x in slots],'resolved_image_ids':[alias_map['images'][x] for x in images]},'abstention_reason':None,'expected_answer_type':'free_text','generation_contract':COMPACT_CONTRACT}
