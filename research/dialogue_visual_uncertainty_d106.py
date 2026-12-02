"""Materialización D106: núcleo visual generativo y cláusula de incertidumbre host."""
from __future__ import annotations
import hashlib,json,re,unicodedata
from typing import Any,Mapping
from jsonschema import Draft202012Validator
from research.dialogue_visual_compact_d105 import CompactDecisionError,MODEL_STOP_REASONS,build_alias_map

POLICY_ID="visual_question_uncertainty_host_v1"
GENERATED_CONTRACT="dialogue-visual-compact-core-decision-v2"
FINAL_CONTRACT="dialogue-visual-generative-decision-v3"
UNCERTAINTY_SUFFIX="Si no lo sabes o no puedes comprobarlo, indícalo."
CORE_MIN=12
CORE_MAX=120
FINAL_MAX=180

class UncertaintyPolicyError(ValueError):pass
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(value):return hashlib.sha256(canonical(value)).hexdigest()
def fold(text):return ''.join(char for char in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(char))

def core_schema(alias_map:Mapping[str,Any])->dict[str,Any]:
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','oneOf':[{'type':'object','additionalProperties':False,'required':['a','q','c','i'],'properties':{'a':{'const':'A'},'q':{'type':'string','minLength':CORE_MIN,'maxLength':CORE_MAX},'c':{'type':'array','minItems':2,'maxItems':2,'uniqueItems':True,'items':{'enum':sorted(alias_map['slots'])}},'i':{'type':'array','minItems':2,'maxItems':4,'uniqueItems':True,'items':{'enum':sorted(alias_map['images'])}}}},{'type':'object','additionalProperties':False,'required':['a','r'],'properties':{'a':{'const':'S'},'r':{'enum':sorted(MODEL_STOP_REASONS)}}}]}

def strip_host_suffix(question:str)->str:
 value=' '.join(question.strip().split());suffix=fold(UNCERTAINTY_SUFFIX)
 if fold(value).endswith(suffix):value=value[:len(value)-len(UNCERTAINTY_SUFFIX)].rstrip()
 return value

def validate_core_text(question:str,alias_map:Mapping[str,Any])->str:
 core=strip_host_suffix(question)
 if not CORE_MIN<=len(core)<=CORE_MAX:raise UncertaintyPolicyError('longitud núcleo inválida')
 if not core.endswith('?') or core.count('?')!=1:raise UncertaintyPolicyError('núcleo no es una pregunta simple')
 if not re.search(r'[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]',core):raise UncertaintyPolicyError('núcleo sin contenido lingüístico')
 if any(alias.casefold() in core.casefold() for alias in [*alias_map['slots'],*alias_map['images']]):raise UncertaintyPolicyError('núcleo expone alias')
 real_ids=[*alias_map['slots'].values(),*alias_map['images'].values()]
 if any(value.casefold() in core.casefold() for value in real_ids) or re.search(r'-?\d{1,3}\.\d{3,}',core):raise UncertaintyPolicyError('núcleo expone identificador o coordenada')
 return core

def question_tokens(text:str)->set[str]:
 stop={'puedes','puedo','podrias','una','uno','con','para','desde','indicalo','sabes','comprobarlo'}
 return {token for token in re.findall(r'[a-z0-9]+',fold(strip_host_suffix(text))) if len(token)>2 and token not in stop}

def repeated(core:str,history:list[Mapping[str,Any]],threshold:float=.72)->bool:
 current=question_tokens(core)
 return any(len(current&question_tokens(row.get('question','')))/max(1,len(current|question_tokens(row.get('question',''))))>=threshold for row in history if row.get('question'))

def validate_refs(payload:Mapping[str,Any],alias_map:Mapping[str,Any])->None:
 slots=payload['c'];images=payload['i'];allowed={image for slot in slots for image in alias_map['associations'][slot]}
 if not set(images)<=allowed:raise UncertaintyPolicyError('imagen no asociada a slots')
 if any(not set(alias_map['associations'][slot])&set(images) for slot in slots):raise UncertaintyPolicyError('slot sin evidencia citada')

def materialize(payload:Mapping[str,Any],context:Mapping[str,Any],alias_map:Mapping[str,Any])->dict[str,Any]:
 errors=list(Draft202012Validator(core_schema(alias_map)).iter_errors(payload))
 if errors:raise UncertaintyPolicyError('schema D106: '+errors[0].message)
 if payload['a']=='S':
  return {'schema_version':'1.0','contract_version':FINAL_CONTRACT,'action':'STOP','question':None,'question_core':None,'grounding':None,'abstention_reason':MODEL_STOP_REASONS[payload['r']],'expected_answer_type':None,'generation_contract':GENERATED_CONTRACT,'materialization_policy':POLICY_ID}
 core=validate_core_text(payload['q'],alias_map);validate_refs(payload,alias_map)
 if repeated(core,list(context.get('history',[]))):raise UncertaintyPolicyError('pregunta repetida')
 final=f"{core} {UNCERTAINTY_SUFFIX}"
 if len(final)>FINAL_MAX:raise UncertaintyPolicyError('pregunta final excede límite')
 document={'schema_version':'1.0','contract_version':FINAL_CONTRACT,'action':'ASK','question':final,'question_core':core,'question_core_sha256':hashlib.sha256(core.encode()).hexdigest(),'grounding':{'slot_refs':list(payload['c']),'image_refs':list(payload['i']),'resolved_candidate_slots':[alias_map['slots'][value] for value in payload['c']],'resolved_image_ids':[alias_map['images'][value] for value in payload['i']]},'abstention_reason':None,'expected_answer_type':'free_text','generation_contract':GENERATED_CONTRACT,'materialization_policy':POLICY_ID,'uncertainty_clause':{'text':UNCERTAINTY_SUFFIX,'added_by':'host','version':'v1'}}
 document['decision_sha256']=digest(document);return document

def build_prompt(context:Mapping[str,Any],alias_map:Mapping[str,Any])->str:
 history=' | '.join(f"P{index}:{row.get('question','')} R{index}:{row.get('answer_literal','')} ({row.get('answer_interpretation',{}).get('kind','unknown')})" for index,row in enumerate(context.get('history',[]),1)) or 'ninguno';panel='; '.join(f"{slot}={','.join(images) or 'sin imagen'}" for slot,images in alias_map['associations'].items())
 return f"""Genera JSON visual compacto. ASK={{"a":"A","q":"núcleo de pregunta?","c":["C?","C?"],"i":["I?","I?"]}}. STOP={{"a":"S","r":"D|C|Q|A"}}.
En ASK genera solo una pregunta visual breve en español, terminada en ?, sobre una única diferencia visible. Compara dos slots y cita únicamente sus imágenes. No incluyas cláusula de «no lo sé»: el host la añadirá. No reveles aliases, IDs, coordenadas ni ranks. STOP si no hay pregunta grounded y respondible. Sin markdown ni explicación.
Original: {context['description_original']}
Texto CT2L: {context['description_effective']}
Historial: {history}
Panel: {panel}"""
