import json
from importlib import import_module

validate = import_module('fases.05_experimentos.DialogueVPR.Archivo.validate_dq_dev611_result').validate


def test_real_output_is_grounded_but_semantically_incoherent_and_freezes(salida_visual_dq):
    worker, aliases, schema = salida_visual_dq('611')
    d = validate(json.loads((worker / 'raw-output.json').read_text()), json.loads((worker / 'failure.json').read_text()), aliases, schema)
    assert d['checks']['json_schema_v5'] and d['checks']['nested_grounding_v3'] and d['checks']['text_integrity']
    assert not d['checks']['natural_language_no_leaks'] and (not d['checks']['question_type_consistent']) and (not d['checks']['scope_semantics_consistent']) and (not d['checks']['comparison_neutral_when_applicable'])
    assert d['h26_further_automatic_adjustment_recommended'] is False and d['question_publishable'] is False


def test_consistent_single_observation_would_pass(salida_visual_dq):
    worker, aliases, schema = salida_visual_dq('611')
    raw = json.loads((worker / 'raw-output.json').read_text())
    p = json.loads(raw['raw_output'])
    p['question_type'] = 'object_presence'
    p['question_scope'] = 'single_candidate_observation'
    p['justification'] = 'La pregunta contrasta la presencia de un elemento que puede distinguir ambos entornos.'
    raw['raw_output'] = json.dumps(p, ensure_ascii=False)
    d = validate(raw, {'raw_output_preserved': True}, aliases, schema)
    assert d['status'] == 'ASK_READY_FOR_HUMAN_REVIEW' and (not d['blocking_reasons'])
