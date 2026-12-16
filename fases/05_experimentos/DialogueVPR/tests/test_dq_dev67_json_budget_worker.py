import hashlib,importlib.util,json
from pathlib import Path
import pytest
from jsonschema import ValidationError
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import decision_schema
from research.dialoguevpr_visual_worker_v2 import process_raw_output,termination_reason

PROJECT=Path(__file__).resolve().parents[4];SOURCE=Path('/tmp/opencode/dq-dev62-h26-visual-pilot-v1')
def docs():return json.loads((SOURCE/'context.json').read_text()),json.loads((SOURCE/'aliases.json').read_text()),json.loads((SOURCE/'decision-schema.json').read_text())
def model():return {'model_id':'fixture','revision':'test','snapshot_sha256':'a'*64,'real_model_inference':False}
def identity():return {'profile_sha256':'b'*64,'authorization_sha256':'c'*64,'request_id':'r'}
def process(tmp_path,payload):
 context,aliases,schema=docs();raw=json.dumps(payload,ensure_ascii=False,separators=(',',':'));decision=process_raw_output(output_root=tmp_path,raw=raw,output_tokens=40,maximum_new_tokens=512,reason='stop_token',identity=identity(),schema=schema,context=context,aliases=aliases,model=model());return raw,decision
def test_valid_ask_preserves_raw_and_materializes_question(tmp_path):
 payload={'action':'ASK','question':'¿Ves un rótulo rojo junto a una entrada?','question_type':'text_or_signage','candidates':['C1','C2'],'images':['I1','I2'],'osm_evidence':[],'justification':'El rótulo permitiría diferenciar ambas alternativas.'};raw,decision=process(tmp_path,payload);assert decision['status']=='ask' and decision['question_core']==payload['question'];doc=json.loads((tmp_path/'raw-output.json').read_text());assert doc['raw_output']==raw and doc['valid_question_published'] is False and doc['automatic_repair_attempted'] is False
def test_valid_stop_is_model_abstention(tmp_path):
 _,decision=process(tmp_path,{'action':'STOP','reason':'AMBIGUOUS_PROXY_EVIDENCE','justification':'Las evidencias proxy siguen siendo ambiguas.'});assert decision['status']=='abstained' and decision['abstention_reason']=='AMBIGUOUS_PROXY_EVIDENCE'
@pytest.mark.parametrize('raw,error',[('{"action":"ASK"',json.JSONDecodeError),('not json',json.JSONDecodeError)])
def test_invalid_or_truncated_json_preserves_exact_raw_without_repair(tmp_path,raw,error):
 context,aliases,schema=docs()
 with pytest.raises(error):process_raw_output(output_root=tmp_path,raw=raw,output_tokens=512,maximum_new_tokens=512,reason='max_new_tokens',identity=identity(),schema=schema,context=context,aliases=aliases,model=model())
 doc=json.loads((tmp_path/'raw-output.json').read_text());assert doc['raw_output']==raw and doc['termination_reason']=='max_new_tokens' and doc['automatic_repair_attempted'] is False;assert not (tmp_path/'response.json').exists()
def test_missing_required_field_preserves_raw_and_fails_schema(tmp_path):
 context,aliases,schema=docs();raw=json.dumps({'action':'STOP','reason':'BUDGET_EXHAUSTED'})
 with pytest.raises(ValidationError):process_raw_output(output_root=tmp_path,raw=raw,output_tokens=20,maximum_new_tokens=512,reason='stop_token',identity=identity(),schema=schema,context=context,aliases=aliases,model=model())
 assert json.loads((tmp_path/'raw-output.json').read_text())['raw_output']==raw
def test_termination_reason_is_explicit():
 assert termination_reason(output_tokens=512,maximum_new_tokens=512,final_token_id=7,stop_token_ids=(1,2))=='max_new_tokens';assert termination_reason(output_tokens=35,maximum_new_tokens=512,final_token_id=2,stop_token_ids=(1,2))=='stop_token';assert termination_reason(output_tokens=35,maximum_new_tokens=512,final_token_id=7,stop_token_ids=(1,2))=='other'
def test_schema_contract_still_has_ask_and_stop_only():
 context,aliases,schema=docs();assert hashlib.sha256((SOURCE/'decision-schema.json').read_bytes()).hexdigest()=='791e97baa89cadae2c3fb550fa2e1ede72523f863fd156ae35172da4c03a8035';assert len(schema['oneOf'])==2 and {branch['properties']['action']['const'] for branch in schema['oneOf']}=={'ASK','STOP'};ask=next(branch for branch in schema['oneOf'] if branch['properties']['action']['const']=='ASK');assert set(ask['properties']['candidates']['items']['enum'])==set(aliases['candidates']) and set(ask['properties']['images']['items']['enum'])==set(aliases['images']) and set(ask['properties']['osm_evidence']['items']['enum'])==set(aliases['osm'])
def test_worker_v1_frozen_and_v2_has_512_raw_before_parse():
 assert hashlib.sha256((PROJECT/'scripts/qwen3_vl_visual_question_worker_v1.py').read_bytes()).hexdigest()=='77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2';source=(PROJECT/'scripts/qwen3_vl_visual_question_worker_v2.py').read_text();assert 'MAX_NEW_TOKENS=512' in source and source.index('process_raw_output(')<source.index("write_json_atomic(a.output_root/'response.json'")
def test_consumed_dq66_authorization_rejected_by_launcher_contract():
 path=Path('/tmp/opencode/dq-dev66-h26-visual-authorization-v1/authorization.approved.json');spec=importlib.util.spec_from_file_location('dq67',PROJECT/'scripts/run_dq_dev67_visual_docker.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);assert hashlib.sha256(path.read_bytes()).hexdigest() in module.CONSUMED;assert json.loads(path.read_text())['contract_version']!='dq-dev67-visual-pilot-authorization-v1'
