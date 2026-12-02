import hashlib,json
from pathlib import Path
from src.tfg_phase0.dialogue_answer_parser_v3 import materialize_references_v3,parse_structured_answer_v3,semantic_merge_v3

FIXTURE=json.loads(Path('tests/fixtures/dialogue_adaptive_h27_v3_answers.json').read_text())

def test_h27_exact_correction_relation_and_uncertainty():
 previous=[];parsed=[]
 for answer in FIXTURE['answers']:
  assert hashlib.sha256(answer['literal'].encode()).hexdigest()==answer['sha256']
  row=parse_structured_answer_v3(answer['literal'],intent_feature=answer['feature'].split('|')[0],intent_label=answer['feature'],submitted_kind='free_text',previous_observations=previous);merge=semantic_merge_v3('',previous,row['observations']);row,merge,_=materialize_references_v3(row,merge,observation_offset=len(previous),relation_offset=0);parsed.append(row);previous.extend(merge['observations'])
 a1={x['entity']['category']:x for x in parsed[0]['observations']};assert a1['monument']['certainty']=='uncertain';assert a1['institute']['certainty']=='uncertain';assert a1['institute']['relative_direction']=='right'
 correction=parsed[2]['corrections'][0];assert (correction['operation'],correction['old_value'],correction['new_value'])==('replace_attribute','right','left');assert correction['previous_observation_id']=='observation-003';assert correction['new_observation_id']=='observation-004'
 relation=parsed[2]['relations'][0];assert (relation['subject']['observation_id'],relation['predicate'],relation['object']['observation_id'])==('observation-004','in_front_of','observation-002')
 assert parsed[1]['target_response']['observation_id']=='observation-003';assert parsed[2]['target_response']['observation_id']=='observation-004';assert parsed[2]['reference_namespace']=='persistent'

def test_ambiguous_correction_fails_closed():
 previous=[{'observation_id':'observation-001','active':True,'entity':{'category':'commercial'},'polarity':'positive','relative_direction':'right'},{'observation_id':'observation-002','active':True,'entity':{'category':'commercial'},'polarity':'positive','relative_direction':'right'}]
 parsed=parse_structured_answer_v3('El comercio lo tengo a la izquierda no a la derecha',intent_feature='commercial',intent_label='comercio',previous_observations=previous);row=parsed['observations'][0];assert not row['query_eligible'];assert row['exclusion_reason']=='unresolvable_correction_target';assert not parsed['corrections'];assert parsed['conflicts']

def test_negation_remains_supported():
 parsed=parse_structured_answer_v3('No veo un monumento',intent_feature='monument',intent_label='monumento');assert parsed['observations'][0]['polarity']=='negative';assert parsed['observations'][0]['query_eligible']

def test_relation_without_unique_institute_is_not_eligible():
 parsed=parse_structured_answer_v3('El comercio esta en frente del instituto',intent_feature='commercial',intent_label='comercio');assert parsed['relations'][0]['query_eligible'] is False;assert parsed['relations'][0]['exclusion_reason']=='unresolved_entity_reference'

def test_h28_v3_preserves_existing_entity_scope_and_relations():
 fixture=json.loads(Path('tests/fixtures/dialogue_adaptive_h28_answers.json').read_text());parsed=[]
 for answer in fixture['answers']:
  assert hashlib.sha256(answer['literal'].encode()).hexdigest()==answer['sha256'];parsed.append(parse_structured_answer_v3(answer['literal'],intent_feature=answer['feature'],intent_label=answer['feature'],submitted_kind='free_text'))
 a1={x['entity']['category']:x for x in parsed[0]['observations']};assert (a1['pedestrian_crossing']['relative_direction'],a1['pharmacy']['relative_direction'],a1['tavern']['relative_direction'])==('left','front','back')
 a2={x['entity']['category']:x for x in parsed[1]['observations']};assert a2['sidewalk']['relative_direction']=='right';assert {(r['subject']['category'],r['predicate'],r['object']['category']) for r in parsed[1]['relations']}=={('square','next_to','tavern'),('sidewalk','connects_to','bus_stop'),('bus_stop','in_front_of','pharmacy')}
 assert next(x for x in parsed[2]['observations'] if x['entity']['category']=='intersection')['relative_direction']=='back_left';assert parsed[2]['relations'][0]['predicate']=='converge_at'
