import json
from importlib import import_module

validate = import_module('fases.05_experimentos.DialogueVPR.Archivo.validate_dq_dev69_result').validate


def test_real_v3_grounding_passes_but_text_and_legacy_adapter_block(salida_visual_dq):
    worker, aliases, schema = salida_visual_dq('69')
    doc = validate(json.loads((worker / 'raw-output.json').read_text()), aliases, schema, json.loads((worker / 'failure.json').read_text()))
    assert doc['checks']['json_schema_v3'] and doc['checks']['nested_grounding_v3'] and doc['checks']['justification_no_internal_alias']
    assert not doc['checks']['natural_language_below_field_limits'] and (not doc['checks']['natural_language_complete']) and (not doc['checks']['legacy_adapter_compatible'])
    assert doc['question_publishable'] is False


def test_complete_shorter_v3_payload_would_pass(salida_visual_dq):
    worker, aliases, schema = salida_visual_dq('69')
    raw = json.loads((worker / 'raw-output.json').read_text())
    payload = json.loads(raw['raw_output'])
    payload['question'] = '¿Ves edificios con fachadas curvas y balcones negros?'
    payload['question_type'] = 'object_presence'
    payload['justification'] = 'La pregunta contrasta formas arquitectónicas que pueden distinguir ambos entornos.'
    payload['selected_evidence'][1]['osm_evidence'] = ['O9', 'O13']
    raw['raw_output'] = json.dumps(payload, ensure_ascii=False)
    doc = validate(raw, aliases, schema, {'raw_output_preserved': True})
    assert doc['status'] == 'ASK_READY_FOR_HUMAN_REVIEW' and (not doc['blocking_reasons'])
