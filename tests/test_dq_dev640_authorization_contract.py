import copy,json
from pathlib import Path
import pytest
from src.tfg_phase0.visual_authorization_v9a import VisualAuthorizationV9aError,authorization_id,validate_authorization_v9a,validate_pending_request_v9a
ROOT=Path(__file__).resolve().parents[1]
def files(tmp_path):
 profile=tmp_path/'profile.json';request=tmp_path/'request.json';profile.write_text(json.dumps({'worker_sha256':'a'*64,'worker_support_sha256':'b'*64,'grounding_policy_sha256':'c'*64,'outcome_policy_sha256':'d'*64}));request.write_text('{}');return profile,request
def auth(profile,request,output):
 import hashlib
 d={'schema_version':'1.0','contract_version':'visual-v9a-one-shot-authorization-v1','authorization_id':'','status':'OPERATOR_AUTHORIZED','approved':True,'gpu_authorized':True,'authorization_source':'fixture','runtime_manifest_sha256':'e'*64,'profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),'request_sha256':hashlib.sha256(request.read_bytes()).hexdigest(),'worker_sha256':'a'*64,'worker_support_sha256':'b'*64,'policy_sha256':'c'*64,'outcome_policy_sha256':'d'*64,'execution_supervisor_sha256':'f'*64,'query_id':'H28','stage':'E0','maximum_calls':1,'maximum_model_loads':1,'maximum_new_tokens':512,'automatic_retries':0,'fallback_permitted':False,'batching':False,'qwen_text_calls':0,'ct2l_calls':0,'qwen3_vl_calls':1,'ground_truth_permitted':False,'h38_h61_permitted':False,'human_answers_permitted':False,'e1_permitted':False,'network_permitted':False,'output_root':str(output),'one_shot':True,'reusable':False,'authorization_consumed':False};d['authorization_id']=authorization_id(d);return d
def validate(d,profile,request,output):return validate_authorization_v9a(d,profile_path=profile,request_path=request,output_root=output,runtime_manifest_sha256='e'*64,expected_supervisor_sha256='f'*64)
def test_valid_contract_passes(tmp_path):
 p,r=files(tmp_path);o=tmp_path/'out';assert validate(auth(p,r,o),p,r,o)['approved'] is True
@pytest.mark.parametrize('missing',['profile_sha256','request_sha256','worker_sha256','policy_sha256','maximum_calls','authorization_consumed'])
def test_missing_required_fields_fail(tmp_path,missing):
 p,r=files(tmp_path);o=tmp_path/'out';d=auth(p,r,o);d.pop(missing);d['authorization_id']=authorization_id(d)
 with pytest.raises(VisualAuthorizationV9aError,match='ausentes'):validate(d,p,r,o)
@pytest.mark.parametrize('field,value,reason',[('profile_sha256','0'*64,'hash profile/request'),('request_sha256','0'*64,'hash profile/request'),('approved',False,'no aprobada'),('status','PENDING','no aprobada'),('authorization_consumed',True,'divergentes'),('maximum_calls',2,'divergentes'),('maximum_model_loads',2,'divergentes'),('worker_sha256','0'*64,'divergentes'),('policy_sha256','0'*64,'divergentes'),('runtime_manifest_sha256','0'*64,'divergentes'),('execution_supervisor_sha256','0'*64,'divergentes')])
def test_divergent_fields_fail_before_model(tmp_path,field,value,reason):
 p,r=files(tmp_path);o=tmp_path/'out';d=auth(p,r,o);d[field]=value;d['authorization_id']=authorization_id(d)
 with pytest.raises(VisualAuthorizationV9aError,match=reason):validate(d,p,r,o)
def test_authorization_id_mismatch_fails(tmp_path):
 p,r=files(tmp_path);o=tmp_path/'out';d=auth(p,r,o);d['authorization_id']='visual-v9a-authorization-sha256-'+'0'*64
 with pytest.raises(VisualAuthorizationV9aError,match='authorization_id'):validate(d,p,r,o)
def test_output_preexisting_fails(tmp_path):
 p,r=files(tmp_path);o=tmp_path/'out';d=auth(p,r,o);o.mkdir()
 with pytest.raises(VisualAuthorizationV9aError,match='preexistente'):validate(d,p,r,o)
def test_worker_validates_before_torch_import():
 source=(ROOT/'scripts/qwen3_vl_visual_question_worker_v11.py').read_text();assert source.index('validate_authorization_v9a(')<source.index('import torch')
def test_old_authorization_is_proven_incomplete():
 d=json.load(open('/tmp/opencode/dq-dev639-v9a-h28-e0-authorization-v2.json'));assert 'profile_sha256' not in d and 'request_sha256' not in d
def test_pending_request_validates_zero_budget_and_hashes(tmp_path):
 manifest=tmp_path/'manifest.json';profile=tmp_path/'profile.json';request=tmp_path/'request.json';output=tmp_path/'run';manifest.write_text('{}');profile.write_text('{}');request.write_text('{}');output.mkdir()
 import hashlib
 d={'schema_version':'1.0','contract_version':'dq-dev640-v9a-recovery-authorization-request-v1','status':'PENDING_NEW_EXPLICIT_AUTHORIZATION','approved':False,'gpu_authorized':False,'manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),'profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),'request_sha256':hashlib.sha256(request.read_bytes()).hexdigest(),'maximum_calls':0,'maximum_model_loads':0,'qwen_text_calls':0,'ct2l_calls':0,'qwen3_vl_calls':0,'proposed_future_limits_not_authorized':{'qwen3_vl_calls':1,'qwen3_vl_loads':1,'maximum_new_tokens':512},'automatic_retries':0,'fallback_permitted':False,'output_root':str(output),'previous_authorization_consumed_sha256':'a'*64}
 assert validate_pending_request_v9a(d,manifest_path=manifest,profile_path=profile,request_path=request,output_root=output)['status']=='PENDING_VALIDATED'
 d['maximum_calls']=1
 with pytest.raises(VisualAuthorizationV9aError,match='pending divergente'):validate_pending_request_v9a(d,manifest_path=manifest,profile_path=profile,request_path=request,output_root=output)
