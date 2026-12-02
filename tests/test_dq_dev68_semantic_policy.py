import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_semantic_v2 import VisualSemanticValidationError,build_prompt_v2,validate_natural_language_fields
from research.dialoguevpr_visual_worker_v3 import process_raw_output_v3

PILOT=Path('/tmp/opencode/dq-dev62-h26-visual-pilot-v1');ALIASES=json.loads((PILOT/'aliases.json').read_text());CONTEXT=json.loads((PILOT/'context.json').read_text());SCHEMA=json.loads((PILOT/'decision-schema.json').read_text());MODEL={'model_id':'fixture','revision':'x','snapshot_sha256':'a'*64,'real_model_inference':False};IDENTITY={'profile_sha256':'b'*64,'authorization_sha256':'c'*64,'request_id':'r'}
def ask(question,qtype='object_presence',justification='La diferencia visual puede separar las alternativas.'):
 return {'action':'ASK','question':question,'question_type':qtype,'candidates':['C1','C4'],'images':['I1','I4'],'osm_evidence':['O1','O9'],'justification':justification}
def test_correct_presence_and_conditional_questions_pass():
 for payload in (ask('¿Ves algún establecimiento con un cierre metálico verde?'),ask('¿Puedes observar una fachada curva cerca de donde estás?')):validate_natural_language_fields(payload,ALIASES)
def test_valid_signage_and_visual_attribute_types_pass():
 validate_natural_language_fields(ask('¿Puedes leer algún nombre en un rótulo comercial?','text_or_signage'),ALIASES);validate_natural_language_fields(ask('¿De qué color es la fachada que puedes observar?','visual_attribute'),ALIASES)
def test_presupposition_and_type_mismatch_fail_without_rewrite():
 payload=ask('¿Qué nombre tiene el establecimiento con el cierre metálico verde?','visual_attribute')
 with pytest.raises(VisualSemanticValidationError) as error:validate_natural_language_fields(payload,ALIASES)
 assert {'question:unsafe_definite_presupposition','question:type_requires_text_or_signage'}<=set(error.value.reasons);assert payload['question']=='¿Qué nombre tiene el establecimiento con el cierre metálico verde?'
def test_structured_aliases_allowed_but_natural_language_aliases_rejected():
 validate_natural_language_fields(ask('¿Ves algún establecimiento con un cierre verde?'),ALIASES)
 with pytest.raises(VisualSemanticValidationError,match='justification:internal_alias'):validate_natural_language_fields(ask('¿Ves algún establecimiento con un cierre verde?',justification='C1/I1 contrasta con C4/I4.'),ALIASES)
def test_gt_coordinate_and_spurious_character_rejected():
 for text in ('El ground truth está en 40.1234, -3.5678.','La diferencia es visible,吻'):
  with pytest.raises(VisualSemanticValidationError):validate_natural_language_fields(ask('¿Ves algún establecimiento?',justification=text),ALIASES)
def test_legitimate_unicode_and_foreign_name_pass():
 validate_natural_language_fields(ask('¿Ves algún rótulo que diga Café Zürich?','text_or_signage','El nombre extranjero podría ser una pista visible.'),ALIASES)
def test_stop_remains_valid():validate_natural_language_fields({'action':'STOP','reason':'AMBIGUOUS_PROXY_EVIDENCE','justification':'La evidencia aproximada no permite una pregunta segura.'},ALIASES)
def test_real_dq67_output_is_regression_rejected():
 payload=json.loads(json.loads(Path('/tmp/opencode/dq-dev67-h26-visual-run-v1/worker/raw-output.json').read_text())['raw_output'])
 with pytest.raises(VisualSemanticValidationError) as error:validate_natural_language_fields(payload,ALIASES)
 assert {'justification:internal_alias','justification:spurious_trailing_character','question:unsafe_definite_presupposition','question:type_requires_text_or_signage'}<=set(error.value.reasons)
def test_invalid_output_preserves_raw_and_publishes_no_response(tmp_path):
 payload=ask('¿Qué nombre tiene el establecimiento con el cierre metálico verde?','visual_attribute','C1/I1 contrasta con C4/I4,吻');raw=json.dumps(payload,ensure_ascii=False)
 with pytest.raises(VisualSemanticValidationError):process_raw_output_v3(output_root=tmp_path,raw=raw,output_tokens=100,maximum_new_tokens=512,reason='stop_token',identity=IDENTITY,schema=SCHEMA,context=CONTEXT,aliases=ALIASES,model=MODEL)
 assert json.loads((tmp_path/'raw-output.json').read_text())['raw_output']==raw and not (tmp_path/'response.json').exists()
def test_prompt_v2_contains_proxy_and_no_alias_repetition_rules():
 prompt=build_prompt_v2(CONTEXT,ALIASES);assert 'no son fotografías de la posición exacta del usuario' in prompt and 'En question y justification no escribas aliases' in prompt and 'No presentes como existente o visible' in prompt
