import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_contract_v6 import VisualContractV6Error,geographic_utility_signal,materialize_v6,schema_v6
from importlib import import_module
from research.dialoguevpr_visual_worker_v7 import process_raw_output_v7

adapter = import_module("fases.05_experimentos.DialogueVPR.dialoguevpr_visual_iterative_v6")
terminal_from_v6, turn_from_v6 = adapter.terminal_from_v6, adapter.turn_from_v6
# Dos candidatos de prueba suficientes para comprobar la correspondencia C–I–OSM.
A = {
    "candidates": {"C1":"fixture-candidate-1", "C2":"fixture-candidate-2"},
    "images": {"I1":"fixture-image-1", "I2":"fixture-image-2"},
    "candidate_images": {"C1":["I1"], "C2":["I2"]},
    "osm": {"O1":"fixture-feature-1", "O2":"fixture-feature-2"},
    "osm_descriptions": {"O1":{"candidate_alias":"C1"}, "O2":{"candidate_alias":"C2"}},
}
S = schema_v6(A)
M = {"model_id":"fixture", "real_model_inference":False}
I = {"profile_sha256":"a"*64, "authorization_sha256":"b"*64, "request_id":"r"}

def evidence():
 keys=list(A['candidates'])[:2];return [{'candidate':key,'image':A['candidate_images'][key][0],'osm_evidence':[ref for ref,row in A['osm_descriptions'].items() if row['candidate_alias']==key][:1]} for key in keys]
def ask(q='¿Ves algún edificio con una fachada de piedra?'):return {'action':'ASK','question':q,'selected_evidence':evidence()}
def test_worker_v7_ask_writes_raw_sidecar_and_lossless_decision(tmp_path):
 p=ask();d=process_raw_output_v7(output_root=tmp_path,raw=json.dumps(p,ensure_ascii=False),output_tokens=60,maximum_new_tokens=512,reason='stop_token',identity=I,schema=S,history=[],aliases=A,model=M);assert d['status']=='ask' and d['compatibility_projection']['lossless'] is True and (tmp_path/'raw-output.json').is_file();audit=json.loads((tmp_path/'audit-sidecar.json').read_text());assert audit['discriminative_utility']=='unverified' and audit['user_answerability']=='unverified'
def test_worker_v7_stop_and_abstain(tmp_path):
 for root,payload,kind in ((tmp_path/'stop',{'action':'STOP','reason':'NO_SAFE_DISCRIMINATIVE_FEATURE'},'stop'),(tmp_path/'abstain',{'action':'ABSTAIN','reason':'PROXY_EVIDENCE_AMBIGUOUS'},'abstain')):
  d=process_raw_output_v7(output_root=root,raw=json.dumps(payload),output_tokens=10,maximum_new_tokens=512,reason='stop_token',identity=I,schema=S,history=[],aliases=A,model=M);assert d['abstention_kind']==kind
def test_temporary_object_only_rejected_but_infrastructure_allowed():
 assert geographic_utility_signal('¿Ves un autobús azul?')['temporary_feature_is_sole_basis'] is True
 assert geographic_utility_signal('¿Ves una parada señalizada de autobús?')['temporary_feature_is_sole_basis'] is False
 with pytest.raises(VisualContractV6Error,match='temporary_feature_only'):materialize_v6(ask('¿Ves un autobús azul?'),A,M)
 materialize_v6(ask('¿Ves una parada señalizada de autobús?'),A,M)
def test_iterative_adapter_keeps_evidence_and_no_synthetic_type():
 d=materialize_v6(ask(),A,M);turn=turn_from_v6(d,1);assert turn['question']['type'] is None and turn['question']['selected_evidence']==d['selected_evidence'];terminal=terminal_from_v6(materialize_v6({'action':'ABSTAIN','reason':'USER_ANSWERABILITY_UNCERTAIN'},A,M));assert terminal['stop_reason']=='visual_questioner_abstain'
def test_v5_historical_worker_identity_unchanged():
 import hashlib
 root=Path(__file__).resolve().parents[4];assert hashlib.sha256((root/'scripts/qwen3_vl_visual_question_worker_v6.py').read_bytes()).hexdigest()=='992775fc979565b099e1de6a17a834c2519e712a5628fcb2e3bc77ae390a2541';assert hashlib.sha256((root/'research/dialoguevpr_visual_comparative_v5.py').read_bytes()).hexdigest()=='965ffed39f055b4f82707801f5297ba08ee219a096b69f0af31520eef29b8701'
def test_v6_contract_has_no_policy_v2_v3_dependency():
 source=(Path(__file__).resolve().parents[4]/'research/dialoguevpr_visual_contract_v6.py').read_text();assert 'dialoguevpr_visual_semantic_v2' not in source and 'dialoguevpr_visual_grounding_v3' not in source
