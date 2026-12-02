import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_comparative_v5 import ComparativeSemanticError,decision_schema_v5,validate_comparative_semantics
ALIASES=json.loads(Path('/tmp/opencode/dq-dev610-h26-visual-pilot-v1/aliases.json').read_text())
def evidence():return [{'candidate':'C1','image':'I1','osm_evidence':['O1']},{'candidate':'C4','image':'I4','osm_evidence':['O9']}]
def ask(question='¿Ves algún edificio con fachada curva?',qtype='object_presence',scope='single_candidate_observation',relation=None):return {'action':'ASK','question':question,'question_type':qtype,'question_scope':scope,'relation_candidate':relation,'selected_evidence':evidence(),'justification':'La pregunta contrasta un rasgo arquitectónico que puede distinguir ambos entornos.'}
def test_presence_and_attribute_questions_are_valid():
 validate_comparative_semantics(ask(),ALIASES);validate_comparative_semantics(ask('¿De qué color es la fachada que puedes observar?','visual_attribute'),ALIASES)
def test_valid_alternative_comparison_requires_neutral_options():
 validate_comparative_semantics(ask('¿Predominan fachadas curvas o rectas, ambas, ninguna o no puedes comprobarlo?','visual_attribute','alternative_comparison'),ALIASES)
 with pytest.raises(ComparativeSemanticError,match='neutral_answer_missing'):validate_comparative_semantics(ask('¿Predominan fachadas curvas o rectas?','visual_attribute','alternative_comparison'),ALIASES)
def test_comparison_cannot_merge_candidates_spatially():
 with pytest.raises(ComparativeSemanticError):validate_comparative_semantics(ask('¿Hay una fachada curva frente a un edificio anaranjado, ambas, ninguna o no puedes comprobarlo?','spatial_relation','alternative_comparison'),ALIASES)
def test_frozen_v5_conservatively_rejects_frente_a_before_scope():
 with pytest.raises(ComparativeSemanticError,match='type_requires_object_presence'):validate_comparative_semantics(ask('¿Ves una fachada curva frente a una intersección?','spatial_relation','within_candidate_spatial_relation','C1'),ALIASES)
def test_relation_requires_selected_candidate_spatial_type_and_expression():
 for payload in (ask('¿Ves una fachada curva frente a una intersección?','object_presence','within_candidate_spatial_relation','C1'),ask('¿Ves una fachada curva frente a una intersección?','spatial_relation','within_candidate_spatial_relation','C3'),ask('¿Ves una fachada curva?','spatial_relation','within_candidate_spatial_relation','C1')):
  with pytest.raises(ComparativeSemanticError):validate_comparative_semantics(payload,ALIASES)
def test_observation_cannot_hide_spatial_relation():
 with pytest.raises(ComparativeSemanticError,match='spatial_scope_required'):validate_comparative_semantics(ask('¿Ves una fachada frente a una intersección?'),ALIASES)
def test_stop_and_abstention_are_valid():validate_comparative_semantics({'action':'STOP','reason':'NO_SAFE_DISCRIMINATIVE_FEATURE','justification':'No existe una pregunta suficientemente fundamentada.'},ALIASES)
def test_schema_requires_scope_and_relation_candidate():
 schema=decision_schema_v5(ALIASES);required=set(schema['oneOf'][0]['required']);assert {'question_scope','relation_candidate'}<=required
def test_real_dq610_output_rejected_as_old_contract_and_semantics():
 from jsonschema import Draft202012Validator
 payload=json.loads(json.loads(Path('/tmp/opencode/dq-dev610-h26-visual-run-v1/worker/raw-output.json').read_text())['raw_output']);assert list(Draft202012Validator(decision_schema_v5(ALIASES)).iter_errors(payload))
