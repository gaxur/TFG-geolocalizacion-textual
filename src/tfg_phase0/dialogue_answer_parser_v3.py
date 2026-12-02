"""Parser v3 aislado: correcciones direccionales, relaciones e IDs estables."""
from __future__ import annotations
import copy,hashlib,re,unicodedata
from typing import Any,Mapping,Sequence
from src.tfg_phase0.dialogue_answer_parser import parse_structured_answer as parse_v2,semantic_merge as merge_v2

CONTRACT='dialogue-answer-observation-v3';POLICY='deterministic-structured-answer-v3'
OPPOSITE={'left':'right','right':'left','front':'back','back':'front'}

def _fold(text:str)->str:
 text=unicodedata.normalize('NFKD',text.casefold());return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())

def _localize(parsed:dict[str,Any])->dict[str,Any]:
 """Hace explícito el namespace local antes de cualquier persistencia."""
 value=copy.deepcopy(parsed);mapping={}
 for index,row in enumerate(value.get('observations',()),1):
  old=row['observation_id'];new=f'local-observation-{index:03d}';mapping[old]=new;row['observation_id']=new
 def remap(identifier):return mapping.get(identifier,identifier)
 if value.get('target_response'):value['target_response']['observation_id']=remap(value['target_response'].get('observation_id'))
 for row in value.get('corrections',()):
  for key in ('old_observation_id','new_observation_id','previous_observation_id'):row[key]=remap(row.get(key))
 for row in value.get('conflicts',()):
  for key in ('previous_observation_id','current_observation_id'):row[key]=remap(row.get(key))
 for row in value.get('relations',()):
  row['subject']['observation_id']=remap(row['subject'].get('observation_id'));row['object']['observation_id']=remap(row['object'].get('observation_id'))
 value['reference_namespace']='parse_local';return value

def _institute_observation(text:str,previous:Sequence[Mapping[str,Any]])->dict[str,Any]|None:
 folded=_fold(text)
 if not re.search(r'\b(?:instituto|colegio|centro educativo)\b',folded):return None
 if 'que te he dicho' in folded and any(x.get('active',True) and x.get('entity',{}).get('category')=='institute' for x in previous):return None
 match=re.search(r'\b(instituto|colegio|centro educativo)\b',folded);prefix=folded[:match.start()] if match else folded;cues=list(re.finditer(r'a mi derecha|a la derecha|a mi izquierda|a la izquierda|en frente|enfrente|delante|detras',prefix));last=cues[-1].group(0) if cues else None
 direction=None
 if last:direction='right' if 'derecha' in last else 'left' if 'izquierda' in last else 'back' if 'detras' in last else 'front'
 uncertain=any(cue in folded for cue in ('intuyo','parece','como un','creo que','quizá','quiza','tal vez'))
 return {'observation_id':'local-observation-pending','scope':'supplemental','entity':{'category':'institute','surface':match.group(1) if match else 'instituto','name':None},'polarity':'positive','visibility_semantics':'human_visible_from_position','certainty':'uncertain' if uncertain else 'asserted','relative_direction':direction,'spatial_frame':'egocentric' if direction else None,'distance':None,'attributes':{},'source':'human_answer','round':None,'evidence_text':text,'relation_to_question':'additional','active':True,'query_eligible':not uncertain,'exclusion_reason':'uncertain_observation' if uncertain else None}

def parse_structured_answer_v3(literal:str,*,intent_feature:str,intent_label:str,submitted_kind:str|None=None,previous_observations:Sequence[Mapping[str,Any]]=())->dict[str,Any]:
 base=_localize(parse_v2(literal,intent_feature=intent_feature,intent_label=intent_label,submitted_kind=submitted_kind,previous_observations=previous_observations));base['contract_version']=CONTRACT;base['parser_policy']=POLICY
 folded=_fold(literal);institute=_institute_observation(literal,previous_observations)
 if institute:
  institute['observation_id']=f"local-observation-{len(base['observations'])+1:03d}";base['observations'].append(institute)
 # Las expresiones inferenciales solo rebajan las entidades de su cláusula; nunca inventan certeza.
 if any(cue in folded for cue in ('intuyo','como un monumento','como una monumento')):
  for row in base['observations']:
   if row['entity']['category'] in {'monument','institute'}:row['certainty']='uncertain';row['query_eligible']=False;row['exclusion_reason']='uncertain_observation'
 # Corrección acotada de un único comercio previo y un par direccional opuesto explícito.
 correction_match=re.search(r'\b(?:comercio|tienda|establecimiento)\b[^.;]{0,50}?\b(izquierda|derecha|delante|detras)\b[^.;]{0,25}?\bno\s+(?:a\s+la\s+)?(izquierda|derecha|delante|detras)\b',folded)
 if correction_match:
  names={'izquierda':'left','derecha':'right','delante':'front','detras':'back'};new=names[correction_match.group(1)];rejected=names[correction_match.group(2)];candidates=[x for x in previous_observations if x.get('active',True) and x.get('entity',{}).get('category')=='commercial' and x.get('relative_direction')==rejected]
  incoming=next((x for x in base['observations'] if x['entity']['category']=='commercial' and x.get('relative_direction')==new),None)
  if incoming and len(candidates)==1 and OPPOSITE.get(new)==rejected:
   incoming['supersedes']=candidates[0]['observation_id'];base['corrections'].append({'correction_id':f"local-correction-{len(base['corrections'])+1:03d}",'operation':'replace_attribute','previous_observation_id':candidates[0]['observation_id'],'new_observation_id':incoming['observation_id'],'attribute':'relative_direction','old_value':rejected,'new_value':new,'explicitly_rejected_value':rejected,'evidence_text':correction_match.group(0)})
  elif incoming:
   incoming['query_eligible']=False;incoming['exclusion_reason']='unresolvable_correction_target';base['conflicts'].append({'category':'commercial','current_observation_id':incoming['observation_id'],'reason':'unresolvable_correction_target'})
 # Relación explícita; ambos extremos deben resolverse de forma única.
 relation_match=re.search(r'\b(?:el\s+)?(?:comercio|tienda|establecimiento)\b[^.;]{0,35}?\b(?:en frente de|enfrente de|delante de)l?\s+(?:el\s+)?\b(instituto|colegio|centro educativo)\b',folded)
 if relation_match:
  current_commercial=[x for x in base['observations'] if x['entity']['category']=='commercial'];previous_commercial=[x for x in previous_observations if x.get('active',True) and x.get('entity',{}).get('category')=='commercial'];institutes=[x for x in [*previous_observations,*base['observations']] if x.get('active',True) and x.get('entity',{}).get('category')=='institute'];subject=current_commercial[-1] if current_commercial else previous_commercial[-1] if len(previous_commercial)==1 else None;obj=institutes[-1] if len(institutes)==1 else None;eligible=subject is not None and obj is not None
  base['relations'].append({'relation_id':f"local-relation-{len(base['relations'])+1:03d}",'subject':{'category':'commercial','observation_id':subject['observation_id'] if subject else None,'surface':'comercio'},'predicate':'in_front_of','object':{'category':'institute','observation_id':obj['observation_id'] if obj else None,'surface':'instituto'},'spatial_frame':'entity_relative','certainty':'asserted','evidence_text':relation_match.group(0),'query_eligible':eligible,'exclusion_reason':None if eligible else 'unresolved_entity_reference'})
 base['dialogue_act']='correction' if base['corrections'] else base['dialogue_act'];return base

def semantic_merge_v3(original_text:str,previous:Sequence[Mapping[str,Any]],incoming:Sequence[Mapping[str,Any]])->dict[str,Any]:
 value=merge_v2(original_text,previous,incoming)
 for row,decision in zip(value['observations'],value['decisions']):
  if row.get('supersedes'):
   row['merge_status']='corrected';row['query_eligible']=True;row['exclusion_reason']=None;decision.update({'status':'corrected','reason':None,'supersedes':row['supersedes']})
 return {'observations':value['observations'],'accepted':[x for x in value['observations'] if x.get('query_eligible')],'decisions':value['decisions']}

def materialize_references_v3(parsed:Mapping[str,Any],merge:Mapping[str,Any],*,observation_offset:int,relation_offset:int)->tuple[dict[str,Any],dict[str,Any],dict[str,str]]:
 parsed=copy.deepcopy(parsed);merge=copy.deepcopy(merge);mapping={}
 for index,row in enumerate(parsed.get('observations',()),1):mapping[row['observation_id']]=f'observation-{observation_offset+index:03d}'
 for index,row in enumerate(parsed.get('relations',()),1):mapping[row['relation_id']]=f'relation-{relation_offset+index:03d}'
 for index,row in enumerate(parsed.get('corrections',()),1):mapping[row['correction_id']]=f'correction-{observation_offset+index:03d}'
 def remap(identifier):return mapping.get(identifier,identifier)
 for row in parsed.get('observations',()):row['observation_id']=remap(row['observation_id']);row['supersedes']=remap(row.get('supersedes')) if row.get('supersedes') else None
 if parsed.get('target_response'):parsed['target_response']['observation_id']=remap(parsed['target_response'].get('observation_id'))
 for row in parsed.get('corrections',()):
  row['correction_id']=remap(row['correction_id'])
  for key in ('previous_observation_id','new_observation_id','old_observation_id'): 
   if key in row:row[key]=remap(row.get(key))
 for row in parsed.get('conflicts',()):
  for key in ('previous_observation_id','current_observation_id'):
   if key in row:row[key]=remap(row.get(key))
 for row in parsed.get('relations',()):row['relation_id']=remap(row['relation_id']);row['subject']['observation_id']=remap(row['subject'].get('observation_id'));row['object']['observation_id']=remap(row['object'].get('observation_id'))
 for row in merge.get('observations',()):row['observation_id']=remap(row['observation_id']);row['supersedes']=remap(row.get('supersedes')) if row.get('supersedes') else None
 for row in merge.get('accepted',()):row['observation_id']=remap(row['observation_id']);row['supersedes']=remap(row.get('supersedes')) if row.get('supersedes') else None
 for row in merge.get('decisions',()):row['observation_id']=remap(row['observation_id']);row['supersedes']=remap(row.get('supersedes')) if row.get('supersedes') else None
 parsed['reference_namespace']='persistent';assert not any(str(x).startswith('local-') for x in _reference_values(parsed));return parsed,merge,mapping

def _reference_values(value:Any):
 if isinstance(value,Mapping):
  for key,item in value.items():
   if key.endswith('_id') and item is not None:yield item
   yield from _reference_values(item)
 elif isinstance(value,(list,tuple)):
  for item in value:yield from _reference_values(item)

def render_observation_v3(row:Mapping[str,Any])->str|None:
 if not row.get('query_eligible'):return None
 label=row['entity'].get('surface') or row['entity']['category'];direction=row.get('relative_direction');suffix={'left':' a la izquierda','right':' a la derecha','front':' delante','back':' detrás'}.get(direction,'')
 return f"La persona {'no puede ver' if row['polarity']=='negative' else 'puede ver'} {label}{suffix}."

def render_relation_v3(row:Mapping[str,Any])->str|None:
 if not row.get('query_eligible'):return None
 return f"La persona observa {row['subject']['surface']} delante de {row['object']['surface']}." if row['predicate']=='in_front_of' else None
