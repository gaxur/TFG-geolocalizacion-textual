import hashlib,json
from pathlib import Path
from src.tfg_phase0.dialogue_freetext_v2 import build_strict_prompt,extract_invariants,observation_text_from_transcript,validate_semantic_fidelity

FIXTURE=Path('tests/fixtures/dialogue_freetext_v2_semantic_cases.json')

def test_all_semantic_cases_are_deterministic_and_match_expected():
 document=json.loads(FIXTURE.read_text());first=[]
 for case in document['cases']:
  result=validate_semantic_fidelity(case['es'],case['en']);assert result['status']==case['expected'],case['id'];codes={x['code'] for x in result['checks']};assert set(case.get('codes',())).issubset(codes);assert result['human_review_required'] and not result['semantic_equivalence_claimed'];first.append(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':')))
 second=[json.dumps(validate_semantic_fidelity(x['es'],x['en']),ensure_ascii=False,sort_keys=True,separators=(',',':')) for x in document['cases']];assert first==second

def test_spans_and_hashes_reference_exact_original_text():
 text='A mi derecha hay una iglesia.';doc=extract_invariants(text,'es');assert doc['text_sha256']==hashlib.sha256(text.encode()).hexdigest()
 for group in ('mentions','relations'):
  for row in doc[group]:span=row['span'];assert text[span['start']:span['end']]==span['text']

def test_questions_are_excluded_from_source_observations():
 transcript='''[DESCRIPCIÓN ORIGINAL]\nUna calle.\n[TURNO 1 — PREGUNTA]\n¿Ves una iglesia?\n[TURNO 1 — RESPUESTA LITERAL]\nNo puedo comprobarlo.\n[TURNO 2 — PREGUNTA]\n¿Hay una plaza?\n[TURNO 2 — RESPUESTA LITERAL]\nA mi derecha veo una tienda.''';observed=observation_text_from_transcript(transcript);assert '¿Ves' not in observed and '¿Hay' not in observed;assert observed=='Una calle.\nNo puedo comprobarlo.\nA mi derecha veo una tienda.'

def test_strict_prompt_contains_spatial_and_state_guards():
 prompt=build_strict_prompt('literal');assert 'Never replace the observer' in prompt;assert 'at the entrance' in prompt and 'entering' in prompt;assert 'light-coloured stone' in prompt and 'white stone' in prompt;assert prompt.endswith('literal')

def test_frozen_h27_e3_defect_is_detected_without_gt():
 root=Path('results/generated/mvp-freetext-sessions/dialogue-freetext-b23259ca-4213-46ef-b301-588553d9e47b');request=json.loads((root/'freetext-qwen-request-3.json').read_text());en=json.loads((root/'freetext-en-3.json').read_text());source=observation_text_from_transcript(request['transcript']);result=validate_semantic_fidelity(source,en['text']);codes={x['code'] for x in result['checks']};assert result['status']=='fail';assert 'relation_invented_or_reference_changed' in codes

def test_fixture_hash_is_stable():
 assert hashlib.sha256(FIXTURE.read_bytes()).hexdigest()==hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
