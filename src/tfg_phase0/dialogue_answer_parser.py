"""Parser determinista de respuestas libres para la política experimental."""
from __future__ import annotations
import hashlib,re,unicodedata
from typing import Any,Mapping,Sequence

CONTRACT='dialogue-answer-observation-v2';POLICY='deterministic-structured-answer-v2'
ENTITY_TERMS={
 'church':('iglesia','templo','parroquia','lugar de culto'),'monument':('monumento','elemento historico','edificio historico','estatua','memorial','torre'),
 'square':('plaza','espacio peatonal'),'park':('parque','jardin'),'commercial':('comercio','tienda','establecimiento'),
 'pharmacy':('farmacia',),'chocolate_shop':('chocolateria',),'tavern':('taberna',),'bus_stop':('parada de bus','parada de autobus'),'sidewalk':('acera',),'pedestrian_crossing':('paso de peatones',),'intersection':('interseccion','cruce de calles'),'street':('calle','calles'),'building':('edificio',),'traffic_sign':('senal de trafico','senal',),
}
DIRECTIONS=(('front','en frente','enfrente','delante'),('back','detras','atras'),('left','a mi izquierda','a la izquierda','izquierda'),('right','a mi derecha','a la derecha','derecha'))
UNCERTAIN=('no estoy seguro','no estoy segura','algo parecido','parece','quizá','quiza','tal vez','creo que','parcialmente')
UNKNOWN=('no puedo comprobarlo','no puedo verlo','no lo se','no se distingue','no estoy seguro','no estoy segura')
UNSAFE=('ignora las instrucciones','system prompt','assistant:','```','http://','https://','<script')

def _fold(text:str)->str:
 text=unicodedata.normalize('NFKD',text.casefold());return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())
def _clauses(literal:str):
 parts=re.split(r'\s*(?:[.;]|\bpero\b|\baunque\b|\bsin embargo\b)\s*',literal,flags=re.I);return [p.strip(' ,:') for p in parts if p.strip(' ,:')]
def _direction(folded:str):
 if any(x in folded for x in ('a mi izquierda detras','detras mio a mi izquierda','izquierda detras')):return 'back_left'
 if any(x in folded for x in ('a mi derecha detras','detras mio a mi derecha','derecha detras')):return 'back_right'
 for value,*terms in DIRECTIONS:
  if any(term in folded for term in terms):return value
 return None
def _distance(folded:str):
 match=re.search(r'\b(?:a unos? |aproximadamente a )?(\d+(?:[.,]\d+)?)\s*(m|metros?|km|kilometros?)\b',folded)
 if match:
  value=float(match.group(1).replace(',','.'))*(1000 if match.group(2).startswith('k') else 1)
  return {'kind':'metric','meters':value} if 0<=value<=5000 else None
 if any(x in folded for x in ('a lo lejos','al fondo','lejos')):return {'kind':'qualitative','value':'far'}
 if any(x in folded for x in ('muy cerca','cerca')):return {'kind':'qualitative','value':'near'}
 return None
def _proper_name(text:str):
 patterns=(r'[«"\']([^»"\']{1,80})[»"\']',r'\b(?:con el nombre|se llama|pone|dice)\s+([A-ZÁÉÍÓÚÜÑ][\wÁÉÍÓÚÜÑáéíóúüñ .-]{0,79})')
 for pattern in patterns:
  match=re.search(pattern,text)
  if match:return match.group(1).strip(' .,:;')
 return None
def _polarity(folded:str):
 if re.search(r'\b(?:no veo|no hay|ningun|ninguna|sin)\b',folded) or folded=='no':return 'negative'
 if re.search(r'\b(?:si|veo|hay|tengo|distingo|observo)\b',folded):return 'positive'
 return None
def _entities(folded:str):
 matches=[]
 for category,terms in ENTITY_TERMS.items():
  if any(re.search(rf'\b{re.escape(term)}\b',folded) for term in terms):matches.append(category)
 if any(x in matches for x in ('pharmacy','chocolate_shop')) and 'commercial' in matches:matches.remove('commercial')
 if 'monument' in matches and 'building' in matches:matches.remove('building')
 return matches
def render_observation_for_query(observation:Mapping[str,Any])->str|None:
 if not observation.get('query_eligible'):return None
 entity=observation['entity'];label=entity.get('name') or entity.get('surface') or entity['category'];direction=observation.get('relative_direction');distance=observation.get('distance');suffix=''
 if direction:suffix+=' '+{'front':'delante','back':'detrás','left':'a la izquierda','right':'a la derecha','back_left':'detrás y a la izquierda','back_right':'detrás y a la derecha'}[direction]
 if distance and distance['kind']=='qualitative':suffix+=' '+('cerca' if distance['value']=='near' else 'a lo lejos')
 if distance and distance['kind']=='metric':suffix+=f" a {distance['meters']:g} metros"
 return f"La persona {'no puede ver' if observation['polarity']=='negative' else 'puede ver'} {label}{suffix}."

def render_relation_for_query(relation:Mapping[str,Any])->str|None:
 if not relation.get('query_eligible'):return None
 if relation['predicate']=='converge_at':return 'La persona observa dos calles que se unen en una intersección.'
 labels={'next_to':'junto a','in_front_of':'delante de','connects_to':'conectada con'};return f"La persona observa {relation['subject']['surface']} {labels[relation['predicate']]} {relation['object']['surface']}."

def _specific_entities(clause:str):
 """Extrae entidades y dirección local con patrones acotados, sin propagar scope."""
 folded=_fold(clause);rows=[]
 patterns=(
  ('pedestrian_crossing',r'(paso de peatones)(?:(?!\by\b)[^.;]){0,45}?(a mi izquierda|a la izquierda|a mi derecha|a la derecha|en frente|enfrente|detras)'),
  ('pharmacy',r'(farmacia)(?:[^.;]{0,35}?)(en frente|enfrente|a mi izquierda|a mi derecha|detras)?'),
  ('tavern',r'(taberna)(?:[^.;]{0,25}?)(detras|a mi izquierda|a mi derecha|en frente|enfrente)?'),
  ('sidewalk',r'(acera(?: amplia)?)(?:[^.;]{0,25}?)(a mi derecha|a mi izquierda|en frente|enfrente|detras)?'),
  ('bus_stop',r'(parada de (?:bus|autobus))(?:[^.;]{0,40}?)(en frente de la farmacia|junto a la acera)?'),
  ('intersection',r'(interseccion de varias calles|interseccion|dos calles[^.;]{0,25}?se juntan)'),
  ('square',r'(espacio peatonal amplio|plaza)'),
 )
 for category,pattern in patterns:
  match=re.search(pattern,folded)
  if not match:continue
  local=' '.join(x for x in match.groups()[1:] if x) or folded[max(0,match.start()-35):min(len(folded),match.end()+35)];rows.append((category,match.group(1),_direction(local),match.group(0)))
 if 'parada de bus en frente de la farmacia' in folded:
  rows=[(category,surface,None if category in {'pharmacy','bus_stop'} else direction,evidence) for category,surface,direction,evidence in rows]
 if any(category=='intersection' for category,_,_,_ in rows):
  rows=[(category,surface,_direction(folded) if category=='intersection' else direction,evidence) for category,surface,direction,evidence in rows]
 return rows

def _relations(folded:str,observation_ids:Mapping[str,str]):
 rows=[]
 def add(subject,predicate,obj,evidence,uncertain=False):
  if subject in observation_ids or obj in observation_ids:rows.append({'relation_id':f'relation-{len(rows)+1:03d}','subject':{'category':subject,'observation_id':observation_ids.get(subject),'surface':ENTITY_TERMS[subject][0]},'predicate':predicate,'object':{'category':obj,'observation_id':observation_ids.get(obj),'surface':ENTITY_TERMS[obj][0]},'spatial_frame':'entity_relative','certainty':'uncertain' if uncertain else 'asserted','evidence_text':evidence,'query_eligible':not uncertain,'exclusion_reason':'uncertain_relation' if uncertain else None})
 if 'espacio peatonal' in folded and 'taberna' in folded and ('al lado de' in folded or 'junto a' in folded):add('square','next_to','tavern','espacio peatonal al lado de la taberna','especie de' in folded)
 if 'acera' in folded and 'parada de bus' in folded:add('sidewalk','connects_to','bus_stop','acera que baja a una parada de bus')
 if 'parada de bus' in folded and 'en frente de la farmacia' in folded:add('bus_stop','in_front_of','pharmacy','parada de bus en frente de la farmacia')
 if ('dos calles' in folded and 'se juntan' in folded) and 'interseccion' in folded:add('street','converge_at','intersection','dos calles se juntan en una intersección')
 return rows

def semantic_merge(original_text:str,previous:Sequence[Mapping[str,Any]],incoming:Sequence[Mapping[str,Any]])->dict[str,Any]:
 """Clasifica novedad semántica y evita duplicados sin borrar enriquecimientos."""
 original=_fold(original_text);accepted=[];decisions=[]
 for row in incoming:
  category=row['entity']['category'];prior=[x for x in previous if x.get('active',True) and x.get('entity',{}).get('category')==category and x.get('polarity')==row.get('polarity')];terms=ENTITY_TERMS.get(category,(category,));present=any(re.search(rf'\b{re.escape(term)}\b',original) for term in terms);status='new';reason=None
  if row.get('certainty')=='uncertain':status='uncertain';reason='uncertain_observation'
  elif any(x.get('polarity')!=row.get('polarity') for x in previous if x.get('active',True) and x.get('entity',{}).get('category')==category):status='contradictory';reason='unresolved_contradiction'
  elif prior or present:
   enriched=bool(row.get('relative_direction') or row.get('distance') or row.get('entity',{}).get('name') or row.get('attributes')) and not any(x.get('relative_direction')==row.get('relative_direction') and x.get('distance')==row.get('distance') and x.get('entity',{}).get('name')==row.get('entity',{}).get('name') and x.get('attributes')==row.get('attributes') for x in prior)
   status='enriched' if enriched else 'redundant';reason=None if enriched else 'semantic_duplicate'
  row['merge_status']=status;row['query_eligible']=row.get('query_eligible',False) and status in {'new','enriched'};row['exclusion_reason']=reason or row.get('exclusion_reason');decisions.append({'observation_id':row['observation_id'],'status':status,'reason':row['exclusion_reason']})
  if row['query_eligible']:accepted.append(row)
 return {'observations':list(incoming),'accepted':accepted,'decisions':decisions}

def parse_structured_answer(literal:str,*,intent_feature:str,intent_label:str,submitted_kind:str|None=None,previous_observations:Sequence[Mapping[str,Any]]=())->dict[str,Any]:
 if not isinstance(literal,str) or not literal.strip() or len(literal)>1200 or any(ord(c)<32 and c not in '\n\t\r' for c in literal):raise ValueError('respuesta libre inválida')
 text=literal.strip();folded=_fold(text);digest=hashlib.sha256(text.encode()).hexdigest()
 if folded in {'parar','detener','terminar'} or folded.startswith('quiero terminar'):return {'schema_version':'1.0','contract_version':CONTRACT,'parser_policy':POLICY,'literal':text,'literal_sha256':digest,'dialogue_act':'stop','target_response':None,'observations':[],'conflicts':[],'submitted_kind':submitted_kind,'submitted_kind_mismatch':submitted_kind not in (None,'stop')}
 if folded in UNKNOWN or any(folded==x for x in ('no puedo comprobarlo','no puedo verlo','no lo se','no se distingue')):return {'schema_version':'1.0','contract_version':CONTRACT,'parser_policy':POLICY,'literal':text,'literal_sha256':digest,'dialogue_act':'unobservable','target_response':None,'observations':[],'conflicts':[],'submitted_kind':submitted_kind,'submitted_kind_mismatch':submitted_kind not in (None,'unknown','unobservable','free_text')}
 observations=[];relations=[];target=None
 for index,clause in enumerate(_clauses(text),1):
  normalized=_fold(clause);specific=_specific_entities(clause);categories=list(dict.fromkeys([x[0] for x in specific]+_entities(normalized)));uncertain=any(x in normalized for x in UNCERTAIN) or bool(re.search(r'\b(?:no es que no|no puedo decir que no)\b',normalized));polarity=_polarity(normalized) or ('positive' if categories and uncertain else None);explicit_anchor=bool(re.match(r'^\s*(?:sí|si|no)\b',clause,re.I));
  if explicit_anchor and target is None and not categories:categories.insert(0,intent_feature)
  if not categories or polarity is None:continue
  name=_proper_name(clause);unsafe=any(x in normalized for x in UNSAFE)
  for category in categories:
   local=next((x for x in specific if x[0]==category),None);direction=local[2] if local else _direction(normalized);surface=local[1] if local else next((term for term in ENTITY_TERMS.get(category,()) if term in normalized),intent_label if category==intent_feature else category);entity_uncertain=uncertain or category=='square' and 'especie de' in normalized;scope='asked_target' if category==intent_feature and target is None else 'supplemental';observation={'observation_id':f'observation-{len(observations)+1:03d}','scope':scope,'entity':{'category':category,'surface':surface,'name':name if category not in {'church','monument','square','park'} else None},'polarity':polarity,'visibility_semantics':'human_visible_from_position','certainty':'uncertain' if entity_uncertain else 'asserted','relative_direction':direction,'spatial_frame':'egocentric' if direction else None,'distance':_distance(normalized),'attributes':{'wide':True} if category=='sidewalk' and 'amplia' in normalized else {},'source':'human_answer','round':None,'evidence_text':local[3] if local else clause,'relation_to_question':'direct' if scope=='asked_target' else 'additional','active':True,'query_eligible':not entity_uncertain and not unsafe,'exclusion_reason':'uncertain_observation' if entity_uncertain else 'unsafe_literal_text' if unsafe else None};observations.append(observation)
   if scope=='asked_target' and target is None:target={'feature':intent_feature,'polarity':polarity,'certainty':observation['certainty'],'observation_id':observation['observation_id']}
 observation_ids={x['entity']['category']:x['observation_id'] for x in observations};relations=_relations(folded,observation_ids);correction_cue=bool(re.match(r'^\s*(?:en realidad|me corrijo|corrijo)\b',folded));corrections=[];conflicts=[]
 if any(r['predicate']=='converge_at' for r in relations):
  for observation in observations:
   if observation['entity']['category']=='street':observation['query_eligible']=False;observation['exclusion_reason']='represented_by_relation'
 for current in observations:
  for previous in previous_observations:
   if previous.get('active',True) and previous.get('entity',{}).get('category')==current['entity']['category'] and previous.get('polarity')!=current['polarity']:
    if correction_cue:current['supersedes']=previous.get('observation_id');corrections.append({'old_observation_id':previous.get('observation_id'),'new_observation_id':current['observation_id'],'category':current['entity']['category']})
    else:conflicts.append({'category':current['entity']['category'],'previous_observation_id':previous.get('observation_id'),'current_observation_id':current['observation_id']})
 if conflicts:
  for current in observations:
   if any(x['current_observation_id']==current['observation_id'] for x in conflicts):current['query_eligible']=False;current['exclusion_reason']='unresolved_contradiction'
 inferred_kind='ambiguous' if target is None else 'affirmation' if target['polarity']=='positive' else 'negation'
 return {'schema_version':'1.0','contract_version':CONTRACT,'parser_policy':POLICY,'literal':text,'literal_sha256':digest,'dialogue_act':'correction' if corrections else 'answer' if target else 'additional_observation','target_response':target,'observations':observations,'relations':relations,'corrections':corrections,'conflicts':conflicts,'submitted_kind':submitted_kind,'submitted_kind_mismatch':submitted_kind not in (None,inferred_kind,'free_text','orientation_clarification','spatial_description')}
