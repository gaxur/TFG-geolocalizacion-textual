import json
from pathlib import Path
import pytest
from jsonschema import ValidationError
from research.dialoguevpr_visual_grounding_v3 import decision_schema_v3
from research.dialoguevpr_visual_worker_v4 import process_raw_output_v4
PILOT=Path('/tmp/opencode/dq-dev68-h26-visual-pilot-v1');ALIASES=json.loads((PILOT/'aliases.json').read_text());CONTEXT=json.loads((PILOT/'context.json').read_text());SCHEMA=decision_schema_v3(ALIASES);IDENTITY={'profile_sha256':'a'*64,'authorization_sha256':'b'*64,'request_id':'r'};MODEL={'model_id':'fixture','revision':'x','snapshot_sha256':'c'*64,'real_model_inference':False}
def payload():return {'action':'ASK','question':'¿Ves un edificio con fachada curva?','question_type':'object_presence','selected_evidence':[{'candidate':'C1','image':'I1','osm_evidence':['O1']},{'candidate':'C3','image':'I3','osm_evidence':['O5']}],'justification':'La pregunta contrasta una forma de fachada que puede distinguir ambos entornos.'}
def test_valid_ask_and_stop_materialize(tmp_path):
 raw=json.dumps(payload(),ensure_ascii=False);decision=process_raw_output_v4(output_root=tmp_path,raw=raw,output_tokens=80,maximum_new_tokens=512,reason='stop_token',identity=IDENTITY,schema=SCHEMA,context=CONTEXT,aliases=ALIASES,model=MODEL);assert decision['status']=='ask' and decision['candidate_refs']==['C1','C3'] and json.loads((tmp_path/'raw-output.json').read_text())['raw_output']==raw
 stop={'action':'STOP','reason':'AMBIGUOUS_PROXY_EVIDENCE','justification':'La evidencia no permite distinguir ambos entornos.'};assert process_raw_output_v4(output_root=tmp_path/'stop',raw=json.dumps(stop),output_tokens=30,maximum_new_tokens=512,reason='stop_token',identity=IDENTITY,schema=SCHEMA,context=CONTEXT,aliases=ALIASES,model=MODEL)['status']=='abstained'
def test_incomplete_json_preserved_without_repair(tmp_path):
 raw='{"action":"ASK"'
 with pytest.raises(json.JSONDecodeError):process_raw_output_v4(output_root=tmp_path,raw=raw,output_tokens=512,maximum_new_tokens=512,reason='max_new_tokens',identity=IDENTITY,schema=SCHEMA,context=CONTEXT,aliases=ALIASES,model=MODEL)
 doc=json.loads((tmp_path/'raw-output.json').read_text());assert doc['raw_output']==raw and doc['automatic_repair_attempted'] is False
def test_unknown_refs_and_cross_candidate_evidence_rejected(tmp_path):
 bad=payload();bad['selected_evidence'][0]['osm_evidence']=['O99']
 with pytest.raises(ValidationError):process_raw_output_v4(output_root=tmp_path,raw=json.dumps(bad),output_tokens=80,maximum_new_tokens=512,reason='stop_token',identity=IDENTITY,schema=SCHEMA,context=CONTEXT,aliases=ALIASES,model=MODEL)
def test_dq67_and_dq68_regressions_do_not_match_v3():
 from jsonschema import Draft202012Validator
 for path in ('/tmp/opencode/dq-dev67-h26-visual-run-v1/worker/raw-output.json','/tmp/opencode/dq-dev68-h26-visual-run-v1/worker/raw-output.json'):
  raw=json.loads(Path(path).read_text());assert list(Draft202012Validator(SCHEMA).iter_errors(json.loads(raw['raw_output'])))
