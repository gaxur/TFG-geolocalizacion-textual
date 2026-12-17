import json
from importlib import import_module

validate = import_module('fases.05_experimentos.DialogueVPR.Archivo.validate_dq_dev68_result').validate


def test_real_output_question_passes_but_justification_and_osm_block(salida_visual_dq):
    worker, aliases, schema = salida_visual_dq('68')
    doc = validate(json.loads((worker / 'raw-output.json').read_text()), aliases, schema, json.loads((worker / 'failure.json').read_text()))
    assert doc['checks']['question_semantic_safety'] is True and doc['checks']['candidate_image_grounding'] is True
    assert doc['checks']['justification_semantic_safety'] is False and doc['checks']['osm_grounding'] is False
    assert set(doc['observations']['invalid_osm_refs']) == {'O5', 'O6', 'O7', 'O8'}
    assert doc['question_publishable'] is False


def test_clean_grounded_payload_would_pass(salida_visual_dq):
    worker, aliases, schema = salida_visual_dq('68')
    raw = json.loads((worker / 'raw-output.json').read_text())
    payload = json.loads(raw['raw_output'])
    payload['justification'] = 'La fachada y los balcones permiten distinguir las alternativas.'
    payload['osm_evidence'] = ['O1', 'O2', 'O3', 'O4']
    raw['raw_output'] = json.dumps(payload, ensure_ascii=False)
    doc = validate(raw, aliases, schema, {'raw_output_preserved': True})
    assert doc['status'] == 'ASK_READY_FOR_HUMAN_REVIEW' and (not doc['blocking_reasons'])
