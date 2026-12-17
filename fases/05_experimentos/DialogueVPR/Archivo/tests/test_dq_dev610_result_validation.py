import copy, json
from importlib import import_module

validate = import_module('fases.05_experimentos.DialogueVPR.Archivo.validate_dq_dev610_result').validate


def docs(worker):
    return [json.loads((worker / name).read_text()) for name in ('raw-output.json', 'response.json', 'commit.json')]


def test_real_output_is_lossless_but_cross_candidate_spatial_question_blocks(salida_visual_dq):
    worker, aliases, schema = salida_visual_dq('610')
    doc = validate(*docs(worker), aliases, schema)
    assert doc['checks']['json_schema_v4'] and doc['checks']['grounding_v3'] and doc['checks']['direct_v3_materialization'] and doc['checks']['lossless_projection'] and doc['checks']['text_integrity']
    assert not doc['checks']['question_type_consistent'] and (not doc['checks']['no_cross_candidate_spatial_relation']) and (not doc['checks']['comparative_allows_neutral_answer'])
    assert doc['question_publishable'] is False


def test_nonspatial_presence_question_would_pass(salida_visual_dq):
    worker, aliases, schema = salida_visual_dq('610')
    raw, response, commit = docs(worker)
    payload = json.loads(raw['raw_output'])
    payload['question'] = '¿Ves algún edificio con fachada curva y balcones negros?'
    payload['question_type'] = 'object_presence'
    raw['raw_output'] = json.dumps(payload, ensure_ascii=False)
    response = copy.deepcopy(response)
    response['decision']['question_core'] = payload['question']
    response['decision']['question_type'] = 'object_presence'
    doc = validate(raw, response, commit, aliases, schema)
    assert doc['status'] == 'ASK_READY_FOR_HUMAN_REVIEW' and (not doc['blocking_reasons'])
