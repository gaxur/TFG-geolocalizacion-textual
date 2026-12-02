"""FreeText-v2: prompt estricto y verificador conservador de invariantes."""
from __future__ import annotations
import hashlib,json,re,unicodedata
from typing import Any,Mapping

PROMPT_VERSION='dialogue-vpr-freetext-qwen-v2-strict-spatial'
CONTRACT='dialogue-freetext-semantic-validation-v1'
ENTITIES={
 'church':{'es':('iglesia','lugar de culto'),'en':('church','place of worship')},
 'commercial':{'es':('comercio','tienda'),'en':('store','shop','commercial establishment')},
 'monument':{'es':('monumento',),'en':('monument',)},
 'institute':{'es':('instituto',),'en':('institute',)},
 'tower':{'es':('torre','torres'),'en':('tower','towers')},
 'cross':{'es':('cruz','cruces'),'en':('cross','crosses')},
 'car':{'es':('coche','coches','vehiculo','vehiculos'),'en':('car','cars','vehicle','vehicles')},
}
UNCERTAINTY={'es':('creo que','podria','podría','parece','quizá','quiza','tal vez','no puedo comprobar'),'en':('i think','could be','might be','seems','perhaps','maybe','cannot verify','can not verify')}
QUANTIFIERS={'one':{'es':('una ', 'un '),'en':('one ','a ','an ')},'two':{'es':('dos ',),'en':('two ',)},'several':{'es':('varios ','varias '),'en':('several ',)},'each':{'es':('cada ',),'en':('each ',)}}

def canonical(v:Any)->bytes:return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha_text(text:str)->str:return hashlib.sha256(text.encode()).hexdigest()
def _fold(text:str)->str:
 value=unicodedata.normalize('NFKD',text.casefold());return ''.join(x for x in value if not unicodedata.combining(x))
def _span(text:str,start:int,end:int)->dict[str,Any]:return {'start':start,'end':end,'text':text[start:end]}

def build_strict_prompt(transcript:str)->str:
 return f'''You convert a literal Spanish geolocation dialogue into one English cartographic description for CrossText2Loc.

Fidelity is more important than fluency or brevity.

Mandatory rules:
1. Questions are context only. Assert only information present in the original description or human answers.
2. Preserve every observer anchor exactly: "a mi derecha" = "to my right", "a mi izquierda" = "to my left", "delante de mí" = "in front of me", and "detrás de mí" = "behind me". Never replace the observer with a store, building, street, or other object.
3. Preserve object-to-object relations with the same subject, predicate, and reference object. Never convert an observer-relative relation into an object-relative relation or vice versa.
4. Preserve negation, inability to observe, uncertainty, corrections, names, numbers, distributive quantifiers, qualitative and metric distances, and chronology.
5. Do not convert a state or location into an action: "at the entrance" is not "entering".
6. Preserve attribute strength: "light-coloured stone" is not necessarily "white stone".
7. Do not resolve contradictions, merge entities, infer omitted facts, infer cardinal directions, or add geographic knowledge.
8. Produce one concise English description and return only that description, without labels, JSON, markdown, or commentary.

Literal chronological dialogue:
{transcript}'''

def observation_text_from_transcript(transcript:str)->str:
 lines=transcript.splitlines();selected=[];capture=False
 for line in lines:
  if line=='[DESCRIPCIÓN ORIGINAL]' or re.fullmatch(r'\[TURNO \d+ — RESPUESTA LITERAL\]',line):capture=True;continue
  if line.startswith('[TURNO ') and line.endswith(' — PREGUNTA]'):capture=False;continue
  if line.startswith('[TURNO ') and line.endswith(' — RESPUESTA LITERAL]'):capture=True;continue
  if capture:selected.append(line)
 return '\n'.join(selected).strip()

def _mentions(text:str,language:str)->list[dict[str,Any]]:
 folded=_fold(text);rows=[]
 for concept,aliases in ENTITIES.items():
  for alias in aliases[language]:
   for match in re.finditer(rf'\b{re.escape(_fold(alias))}\b',folded):rows.append({'concept':concept,'span':_span(text,match.start(),match.end())})
 return sorted(rows,key=lambda x:(x['span']['start'],x['span']['end'],x['concept']))

def _names(text:str)->list[dict[str,Any]]:
 rows=[]
 for match in re.finditer(r'[«"]([^»"]{1,80})[»"]',text):rows.append({'value':match.group(1),'span':_span(text,match.start(1),match.end(1))})
 return rows

def _relations(text:str,language:str,mentions:list[dict[str,Any]])->list[dict[str,Any]]:
 folded=_fold(text);rows=[]
 def nearest(position:int):
  candidates=sorted(mentions,key=lambda x:min(abs(x['span']['start']-position),abs(x['span']['end']-position)))
  return candidates[0]['concept'] if candidates else 'unknown'
 if language=='es':
  patterns=[(r'a mi derecha','right','observer','egocentric'),(r'a mi izquierda','left','observer','egocentric'),(r'(?:en frente mio|enfrente mio|frente a mi|delante de mi)','front','observer','egocentric'),(r'detras de mi','behind','observer','egocentric')]
  object_patterns=[(r'\b(iglesia|comercio|tienda|monumento|instituto)\b\s+(?:esta|se encuentra)\s+a la (derecha|izquierda) (?:de|del)\s+(?:la |el )?\b(iglesia|comercio|tienda|monumento|instituto)\b',None),(r'\b(el comercio|la tienda|el monumento|el instituto|la iglesia)\b\s+(?:esta|se encuentra)\s+(?:en frente de|frente a|delante de)\s+(?:la |el )?\b(iglesia|comercio|tienda|monumento|instituto)\b','front')]
 else:
  patterns=[(r'to my right','right','observer','egocentric'),(r'to my left','left','observer','egocentric'),(r'in front of me','front','observer','egocentric'),(r'behind me','behind','observer','egocentric')]
  object_patterns=[(r'\b(church|store|shop|monument|institute)\b\s+(?:is|stands)\s+to the (right|left) of\s+(?:the )?\b(church|store|shop|monument|institute)\b',None),(r'\b(the store|the shop|the monument|the institute|the church)\b\s+(?:is|stands)\s+(?:directly\s+)?(?:in front of|opposite)\s+(?:the )?\b(church|store|shop|monument|institute)\b','front')]
 alias_to_concept={_fold(a):c for c,v in ENTITIES.items() for a in v[language]}
 for pattern,predicate,reference,frame in patterns:
  for match in re.finditer(pattern,folded):rows.append({'subject':nearest(match.start()),'predicate':predicate,'frame':frame,'reference':reference,'polarity':'positive','span':_span(text,match.start(),match.end())})
 for pattern,fixed in object_patterns:
  for match in re.finditer(pattern,folded):
   subject=alias_to_concept.get(_fold(match.group(1).replace('el ','').replace('la ','').replace('the ','')),'unknown');predicate=fixed or {'derecha':'right','izquierda':'left','right':'right','left':'left'}[match.group(2)];obj_index=2 if fixed else 3;reference=alias_to_concept.get(_fold(match.group(obj_index).replace('el ','').replace('la ','').replace('the ','')),'unknown');rows.append({'subject':subject,'predicate':predicate,'frame':'object_relative','reference':reference,'polarity':'positive','span':_span(text,match.start(),match.end())})
 # Negación explícita de una relación: se conserva separada.
 negative_patterns=(r'no delante de (?:la |el )?(tienda|comercio|iglesia|instituto|monumento)',) if language=='es' else (r'not in front of (?:the )?(store|shop|church|institute|monument)',)
 for pattern in negative_patterns:
  for match in re.finditer(pattern,folded):rows.append({'subject':'unknown','predicate':'front','frame':'object_relative','reference':alias_to_concept.get(match.group(1),'unknown'),'polarity':'negative','span':_span(text,match.start(),match.end())})
 return sorted(rows,key=lambda x:(x['span']['start'],x['predicate'],x['frame']))

def extract_invariants(text:str,language:str)->dict[str,Any]:
 if language not in {'es','en'}:raise ValueError('idioma no soportado')
 mentions=_mentions(text,language);folded=_fold(text);uncertainty=[{'kind':'uncertainty','span':_span(text,m.start(),m.end())} for cue in UNCERTAINTY[language] for m in re.finditer(re.escape(_fold(cue)),folded)];quantifiers=[]
 for kind,aliases in QUANTIFIERS.items():
  for alias in aliases[language]:
   for m in re.finditer(re.escape(_fold(alias)),folded):quantifiers.append({'kind':kind,'span':_span(text,m.start(),m.end())})
 distance_pattern=r'\b(?:unos?\s+|aproximadamente\s+)?(\d+(?:[.,]\d+)?)\s*(m|metros?|km|kilometros?)\b' if language=='es' else r'\b(?:about\s+|approximately\s+)?(\d+(?:[.,]\d+)?)\s*(m|meters?|metres?|km|kilometers?)\b';distances=[]
 for m in re.finditer(distance_pattern,folded):distances.append({'value':m.group(1).replace(',','.'),'unit':'km' if m.group(2).startswith('k') else 'm','approximate':any(x in m.group(0) for x in ('unos','aproximadamente','about','approximately')),'span':_span(text,m.start(),m.end())})
 corrections=[{'kind':'correction','span':_span(text,m.start(),m.end())} for pattern in ((r'antes dije',r'pero esta',r'me corrijo',r'no .* sino'),(r'i previously said',r'but it is',r'i mean',r'not .* but'))[0 if language=='es' else 1] for m in re.finditer(pattern,folded)]
 inability=any(cue in folded for cue in (('no puedo comprobar','no se si'),('cannot verify','can not verify','not sure whether'))[0 if language=='es' else 1]);negation=[{'kind':'inability' if inability else 'negation','span':_span(text,m.start(),m.end())} for m in re.finditer(r'\b(?:no|sin|ningun|nunca|not|without|never|cannot|can not)\b',folded)]
 document={'schema_version':'1.0','contract_version':'semantic-invariants-v1','language':language,'text':text,'text_sha256':sha_text(text),'mentions':mentions,'names':_names(text),'relations':_relations(text,language,mentions),'uncertainty':sorted(uncertainty,key=lambda x:x['span']['start']),'negation':negation,'quantifiers':sorted(quantifiers,key=lambda x:x['span']['start']),'distances':distances,'corrections':corrections,'limitations':['fixture_bounded','not_a_full_semantic_parse','human_review_required']}
 for group in ('mentions','names','relations','uncertainty','negation','quantifiers','distances','corrections'):
  for row in document[group]:
   span=row['span'];assert text[span['start']:span['end']]==span['text']
 return document

def validate_semantic_fidelity(spanish:str,english:str)->dict[str,Any]:
 source=extract_invariants(spanish,'es');target=extract_invariants(english,'en');checks=[]
 def add(code,status,details):checks.append({'code':code,'status':status,'details':details})
 source_entities={x['concept'] for x in source['mentions']};target_entities={x['concept'] for x in target['mentions']}
 for concept in sorted(source_entities-target_entities):add('entity_lost','fail',{'concept':concept})
 for concept in sorted(target_entities-source_entities):add('entity_invented','fail',{'concept':concept})
 for name in sorted({x['value'] for x in source['names']}-{x['value'] for x in target['names']}):add('name_lost','fail',{'name':name})
 for name in sorted({x['value'] for x in target['names']}-{x['value'] for x in source['names']}):add('name_invented','fail',{'name':name})
 def signature(x):return (x['subject'],x['predicate'],x['frame'],x['reference'],x['polarity'])
 sr={signature(x) for x in source['relations']};tr={signature(x) for x in target['relations']}
 for rel in sorted(sr-tr):add('relation_lost','fail',{'signature':rel})
 for rel in sorted(tr-sr):add('relation_invented_or_reference_changed','fail',{'signature':rel})
 if bool(source['negation'])!=bool(target['negation']):add('negation_changed','fail',{'source':bool(source['negation']),'target':bool(target['negation'])})
 if bool(source['uncertainty'])!=bool(target['uncertainty']):add('uncertainty_changed','fail',{'source':bool(source['uncertainty']),'target':bool(target['uncertainty'])})
 sq=[x['kind'] for x in source['quantifiers']];tq=[x['kind'] for x in target['quantifiers']]
 for kind in sorted(set(sq)-set(tq)):add('quantifier_lost','fail',{'kind':kind})
 if {(x['value'],x['unit'],x['approximate']) for x in source['distances']}!={(x['value'],x['unit'],x['approximate']) for x in target['distances']}:add('distance_changed','fail',{})
 if bool(source['corrections']) and not bool(target['corrections']):add('correction_lost','fail',{})
 status='fail' if any(x['status']=='fail' for x in checks) else 'unknown' if not any((source[k] or target[k]) for k in ('mentions','names','relations','uncertainty','negation','quantifiers','distances','corrections')) else 'pass'
 return {'schema_version':'1.0','contract_version':CONTRACT,'status':status,'source':source,'target':target,'checks':checks,'coverage':{'source_invariants':sum(len(source[k]) for k in ('mentions','names','relations','uncertainty','negation','quantifiers','distances','corrections')),'target_invariants':sum(len(target[k]) for k in ('mentions','names','relations','uncertainty','negation','quantifiers','distances','corrections'))},'human_review_required':True,'semantic_equivalence_claimed':False}
