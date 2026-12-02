import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_contract_v6 import VisualContractV6Error,audit_sidecar_v6,materialize_v6,schema_v6,validate_v6
A=json.loads(Path('/tmp/opencode/dq-dev611-h26-visual-pilot-v1/aliases.json').read_text());M={'model_id':'fixture','real_model_inference':False}
def ask(question='¿Ves algún edificio con fachada curva?',rows=None):return {'action':'ASK','question':question,'selected_evidence':rows or [{'candidate':'C1','image':'I1','osm_evidence':['O1']},{'candidate':'C4','image':'I4','osm_evidence':['O9']}]}
def test_schema_is_discriminated_and_minimal():
 schema=schema_v6(A);assert len(schema['oneOf'])==3;ask_branch=schema['oneOf'][0];assert set(ask_branch['required'])=={'action','question','selected_evidence'};text=json.dumps(schema);assert all(field not in text for field in ('question_type','question_scope','relation_candidate','justification'))
def test_valid_ask_stop_and_abstain():
 decision=materialize_v6(ask(),A,M);assert decision['status']=='ask' and decision['candidate_refs']==['C1','C4'];assert materialize_v6({'action':'STOP','reason':'NO_SAFE_DISCRIMINATIVE_FEATURE'},A,M)['abstention_kind']=='stop';assert materialize_v6({'action':'ABSTAIN','reason':'PROXY_EVIDENCE_AMBIGUOUS'},A,M)['abstention_kind']=='abstain'
def test_grounding_mismatch_duplicates_and_unknown_refs_fail():
 cases=[ask(rows=[{'candidate':'C1','image':'I2','osm_evidence':['O1']},{'candidate':'C4','image':'I4','osm_evidence':['O9']}]),ask(rows=[{'candidate':'C1','image':'I1','osm_evidence':['O1']},{'candidate':'C1','image':'I1','osm_evidence':['O2']}]),ask(rows=[{'candidate':'C1','image':'I1','osm_evidence':['O5']},{'candidate':'C4','image':'I4','osm_evidence':['O9']}]),ask(rows=[{'candidate':'C1','image':'I1','osm_evidence':['O99']},{'candidate':'C4','image':'I4','osm_evidence':['O9']}])]
 for payload in cases:
  with pytest.raises(VisualContractV6Error):validate_v6(payload,A)
def test_question_safety_and_comparison_neutral():
 for question in ('¿Ves C1?','¿Está en 40.1234, -3.5678?','¿Ves una fachada frente a otra?','¿Ves fachadas curvas o rectas?','Pregunta incompleta'):
  with pytest.raises(VisualContractV6Error):validate_v6(ask(question),A)
 validate_v6(ask('¿Ves fachadas curvas o rectas, ambas, ninguna o no puedes comprobarlo?'),A)
def test_audit_sidecar_does_not_invent_utility_or_explanation():
 payload=ask();decision=materialize_v6(payload,A,M);audit=audit_sidecar_v6(payload,decision);assert audit['discriminative_utility']=='unverified' and audit['user_answerability']=='unverified' and audit['generated_justification_present'] is False and audit['host_explanation_generated'] is False
def test_historical_outputs_are_classified_without_claiming_improvement():
 paths=['/tmp/opencode/dq-dev67-h26-visual-run-v1/worker/raw-output.json','/tmp/opencode/dq-dev68-h26-visual-run-v1/worker/raw-output.json','/tmp/opencode/dq-dev69-h26-visual-run-v1/worker/raw-output.json','/tmp/opencode/dq-dev610-h26-visual-run-v1/worker/raw-output.json','/tmp/opencode/dq-dev611-h26-visual-run-v1/worker/raw-output.json'];results=[]
 for path in paths:
  payload=json.loads(json.loads(Path(path).read_text())['raw_output'])
  try:validate_v6(payload,A);results.append('valid')
  except VisualContractV6Error:results.append('rejected')
 assert results==['rejected']*5
