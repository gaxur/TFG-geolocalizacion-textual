import hashlib
import json
from pathlib import Path

import pytest

from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError,TransitionStore,call_id,digest,execute_answer,execute_paired,execute_retrieval,transition_id


RESTRICTIONS={"network":False,"ground_truth":False,"references":False,"coordinates":False,"vlm":False,"h38_h61":False,"automatic_retries":False}
def ranking(call_id_value):return {"call_id":call_id_value,"gallery_id":"madrid-50m","results":[{"rank":i,"candidate_id":f"c{i:03d}","latitude":40+i/10000,"longitude":-3-i/10000,"cosine_similarity":1-i/300} for i in range(1,254)]}
class Retriever:
    def __init__(self):self.calls=[]
    def retrieve(self,*,call,query_id,text,language):self.calls.append(call.call_id);return ranking(call.call_id)
class Compiler:
    def __init__(self):self.calls=[]
    def compile(self,*,call,spanish_source):self.calls.append(call.call_id);text='EN '+spanish_source['spanish_text'];return {"call_id":call.call_id,"text":text,"text_sha256":hashlib.sha256(text.encode()).hexdigest()}
def spec(*,mode='retrieval',query='H26',round_index=0,input_sha='a'*64,stage='retrieve_literal',arm='A0'):
    value={"contract_version":"dialogue-transition-plan-v1","transition_id":"","status":"prepared_not_authorized","mode":mode,"query_id":query,"source_round":None if round_index==0 else round_index-1,"target_round":round_index,"inputs":{},"calls":[],"restrictions":RESTRICTIONS,"implementation":{"engine_sha256":"e"*64},"execution_profile":"test_fake"};call={"call_key":f"{arm}{round_index}:{stage}","stage":stage,"arm":arm,"round_index":round_index,"input_sha256":input_sha,"worker_sha256":"w"*64,"model_id":"fake","model_revision":"r","model_artifact_sha256":"m"*64};value['calls']=[call];value['transition_id']=transition_id(value);return value
def auth(plan,call_spec):
    cid=call_id(transition_id_value=plan['transition_id'],stage=call_spec['stage'],arm=call_spec['arm'],query_id=plan['query_id'],round_index=call_spec['round_index'],input_sha256=call_spec['input_sha256'],worker_sha256=call_spec['worker_sha256'],model_revision=call_spec['model_revision']);return {"contract_version":"dialogue-transition-authorization-v1","status":"OPERATOR_AUTHORIZED","approved":True,"approved_by":"test","approved_at_utc":"2026-01-01T00:00:00Z","call":{"call_key":call_spec['call_key'],"call_id":cid,"transition_id":plan['transition_id'],"stage":call_spec['stage'],"arm":call_spec['arm'],"query_id":plan['query_id'],"round_index":call_spec['round_index'],"input_sha256":call_spec['input_sha256'],"worker_sha256":call_spec['worker_sha256'],"model_id":call_spec['model_id'],"model_revision":call_spec['model_revision'],"model_artifact_sha256":call_spec['model_artifact_sha256'],"maximum_calls":1,"maximum_model_loads":1,"automatic_retries":0},"restrictions":{"network":False,"downloads":False,"ground_truth":False,"references":False,"coordinates":False,"vlm":False,"h38_h61":False}}


def test_retrieval_authorization_checkpoint_and_idempotent_resume(tmp_path):
    text='Descripción';plan=spec(input_sha=hashlib.sha256(text.encode()).hexdigest());plan['retrieval_input']={"text":text,"language":"es"};plan['transition_id']=transition_id(plan);authorization=auth(plan,plan['calls'][0]);port=Retriever();store=TransitionStore(tmp_path)
    first=execute_retrieval(plan=plan,authorization=authorization,retriever=port,store=store);second=execute_retrieval(plan=plan,authorization=authorization,retriever=port,store=store)
    assert first==second and first['executed_calls']==1 and len(port.calls)==1
    assert (tmp_path/'checkpoints/0000-retrieve.json').is_file() and (tmp_path/'transition-result.json').is_file()


def test_authorization_is_bound_to_round_arm_and_input_before_port_call(tmp_path):
    text='Descripción';plan=spec(input_sha=hashlib.sha256(text.encode()).hexdigest());plan['retrieval_input']={"text":text,"language":"es"};plan['transition_id']=transition_id(plan);authorization=auth(plan,plan['calls'][0]);authorization['call']['round_index']=1;port=Retriever()
    with pytest.raises(DialogueTransitionError,match='call exacta'):execute_retrieval(plan=plan,authorization=authorization,retriever=port,store=TransitionStore(tmp_path))
    assert port.calls==[]


def test_answer_validates_exact_inputs_and_never_modifies_literal(tmp_path):
    parent={"query_id":"H26","status":"awaiting_answer"};question="¿Ves algo?";package={"query_id":"H26","package_id":"pkg","turn_index":1,"question":question,"question_sha256":hashlib.sha256(question.encode()).hexdigest()};literal='No, literalmente.';response={"query_id":"H26","package_id":"pkg","turn_index":1,"answer_literal":literal,"answer_sha256":hashlib.sha256(literal.encode()).hexdigest()};source={"round":1,"spanish_text":"Texto. No puedo verlo.","spanish_text_sha256":hashlib.sha256('Texto. No puedo verlo.'.encode()).hexdigest()};plan=spec(mode='answer',round_index=1);plan['calls']=[];plan['inputs']={"parent_state_sha256":digest(parent),"turn_package_sha256":digest(package),"response_sha256":digest(response),"spanish_source_sha256":digest(source)};plan['terminal_without_inference']=False;plan['transition_id']=transition_id(plan)
    result=execute_answer(plan=plan,parent_state=parent,turn_package=package,response=response,spanish_source=source,store=TransitionStore(tmp_path));decision=json.loads((tmp_path/'artifacts/answer-decision.json').read_text())
    assert result['status']=='prepared_for_authorized_inference' and result['executed_calls']==0 and decision['answer_literal']==literal


def test_terminal_third_answer_needs_zero_calls(tmp_path):
    parent={"query_id":"H26"};package={"query_id":"H26","package_id":"p","turn_index":3};literal='No';response={"query_id":"H26","package_id":"p","turn_index":3,"answer_literal":literal,"answer_sha256":hashlib.sha256(literal.encode()).hexdigest()};source={"round":3,"spanish_text":"Texto final"};plan=spec(mode='answer',round_index=3);plan['calls']=[];plan['inputs']={"parent_state_sha256":digest(parent),"turn_package_sha256":digest(package),"response_sha256":digest(response),"spanish_source_sha256":digest(source)};plan['terminal_without_inference']=True;plan['terminal_reason']='max_questions_reached';plan['transition_id']=transition_id(plan)
    result=execute_answer(plan=plan,parent_state=parent,turn_package=package,response=response,spanish_source=source,store=TransitionStore(tmp_path));assert result['status']=='completed_without_inference' and result['executed_calls']==0


def test_paired_same_spanish_source_and_distinct_authorizations(tmp_path):
    accumulation={"query_id":"H27","rounds":[{"round":0,"spanish_text":"Texto","spanish_text_sha256":hashlib.sha256(b'Texto').hexdigest(),"available_turns":[]}]};plan=spec(mode='paired',query='H27');plan['inputs']={"accumulation_sha256":digest(accumulation)};calls=[]
    for key,stage,arm,input_sha in (("R0:retrieve_literal","retrieve_literal","A2",hashlib.sha256(b'Texto').hexdigest()),("E0:compile_en","compile_en","A3",hashlib.sha256(b'Texto').hexdigest()),("E0:retrieve_en","retrieve_en","A3","b"*64)):
        calls.append({"call_key":key,"stage":stage,"arm":arm,"round_index":0,"input_sha256":input_sha,"worker_sha256":"w"*64,"model_id":"fake","model_revision":"r","model_artifact_sha256":"m"*64})
    # EN retrieval identity binds the compiled result hash known from deterministic fake.
    en='EN Texto';calls[2]['input_sha256']=hashlib.sha256(en.encode()).hexdigest();plan['calls']=calls;plan['transition_id']=transition_id(plan);authorizations={x['call_key']:auth(plan,x) for x in calls};compiler=Compiler();retriever=Retriever();result=execute_paired(plan=plan,accumulation=accumulation,authorizations=authorizations,compiler=compiler,literal_retriever=retriever,en_retriever=retriever,store=TransitionStore(tmp_path))
    assert result['executed_calls']==3 and len(compiler.calls)==1 and len(retriever.calls)==2
    bundle=json.loads((tmp_path/'artifacts/paired-bundle.json').read_text());assert bundle['same_spanish_source_between_arms'] is True and bundle['rankings_used_for_question_selection'] is False


def test_existing_artifact_with_different_bytes_fails_closed(tmp_path):
    store=TransitionStore(tmp_path);store.publish('artifact.json',{'a':1})
    with pytest.raises(DialogueTransitionError,match='divergente'):store.publish('artifact.json',{'a':2})
