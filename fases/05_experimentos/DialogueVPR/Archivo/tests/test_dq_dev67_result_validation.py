import json
from importlib import import_module

validate = import_module('fases.05_experimentos.DialogueVPR.Archivo.validate_dq_dev67_result').validate


def aliases_de_prueba(archivo_dq):
    import os
    if os.environ.get('TFG_DIALOGUE_TEST_DATA') == 'synthetic':
        # Para este ejemplo sintético, I1 identifica la vista de C1 e I4 la de C4.
        return {'candidates': ['C1', 'C4'], 'images': ['I1', 'I2', 'I4'], 'osm': ['O1', 'O9'], 'candidate_images': {'C1': ['I1'], 'C4': ['I4']}, 'osm_descriptions': {'O1': {'candidate_alias': 'C1'}, 'O9': {'candidate_alias': 'C4'}}}
    pilot = archivo_dq('dq-dev67-h26-visual-pilot-v1')
    return json.loads((pilot / 'aliases.json').read_text(encoding='utf-8'))


def fixture():
    decision = {'status': 'ask', 'question_origin': 'qwen3_vl_visual', 'question': '¿Ves un rótulo rojo? Si no lo sabes o no puedes comprobarlo, indícalo.', 'question_core': '¿Ves un rótulo rojo?', 'question_type': 'text_or_signage', 'candidate_refs': ['C1', 'C4'], 'image_refs': ['I1', 'I4'], 'osm_refs': ['O1', 'O9'], 'justification': 'El texto visible podría distinguir ambas alternativas.', 'model': {'real_model_inference': True}}
    return ({'decision': decision}, {'automatic_repair_attempted': False, 'termination_reason': 'stop_token', 'output_tokens': 100, 'maximum_new_tokens': 512}, {'status': 'committed', 'raw_output_sha256': 'a' * 64})


def test_safe_grounded_ask_passes(archivo_dq):
    aliases = aliases_de_prueba(archivo_dq)
    response, raw, commit = fixture()
    doc = validate(response, raw, aliases, commit)
    assert doc['status'] == 'ASK_READY_FOR_HUMAN_REVIEW' and (not doc['blocking_reasons'])


def test_alias_leak_presupposition_and_type_mismatch_block(archivo_dq):
    aliases = aliases_de_prueba(archivo_dq)
    response, raw, commit = fixture()
    d = response['decision']
    d['question_core'] = '¿Qué nombre tiene el establecimiento con el cierre metálico verde en la esquina?'
    d['question_type'] = 'visual_attribute'
    d['justification'] = 'C1/I1 contrasta con C4/I4.'
    doc = validate(response, raw, aliases, commit)
    assert doc['status'] == 'REJECTED_NOT_READY_FOR_HUMAN_REVIEW'
    assert {'no_internal_alias_leak_in_free_text', 'presupposition_safe', 'question_type_consistent'} <= set(doc['blocking_reasons'])


def test_bad_grounding_blocks_structural_validation(archivo_dq):
    aliases = aliases_de_prueba(archivo_dq)
    response, raw, commit = fixture()
    response['decision']['image_refs'] = ['I1', 'I2']
    doc = validate(response, raw, aliases, commit)
    assert doc['structural_validation'] == 'FAIL' and 'candidate_image_grounding' in doc['blocking_reasons']
