import json,subprocess,sys
from pathlib import Path
import pytest
from research.dialoguevpr_visual_worker_v9 import finalize_generated_v9
from research.visual_question_telemetry_v1 import TelemetryRecorder
ROOT=Path(__file__).resolve().parents[4];P=Path('/tmp/opencode/dq-dev615-h27-v8-readiness-v1');R=json.loads((P/'request.json').read_text());C=json.loads((P/'context.json').read_text());A=json.loads((P/'aliases.json').read_text());S=json.loads((P/'decision-schema.json').read_text());I={'profile_sha256':'a'*64,'authorization_sha256':'b'*64,'request_id':R['request_id']};M={'model_id':'fixture','revision':'x','real_model_inference':False}
def rows():
 keys=list(A['candidates'])[:2];return [{'candidate':k,'image':A['candidate_images'][k][0],'osm_evidence':[x for x,v in A['osm_descriptions'].items() if v['candidate_alias']==k][:1]} for k in keys]
def rec(root):
 r=TelemetryRecorder(root/'telemetry.json',profile_identity=I,request_id=R['request_id'],context_id=C['context_id']);r.record_generation_limit(512);r.record_input(image_count=3);r.start_stage('generation');r.record_tokens(40);r.stream_ended();r.complete_stage('generation');return r
def finish(root,payload):return finalize_generated_v9(output_root=root,raw=json.dumps(payload,ensure_ascii=False),output_tokens=40,maximum_new_tokens=512,termination_reason='stop_token',identity=I,request=R,context=C,history=[],aliases=A,schema=S,model=M,recorder=rec(root))
def test_observable_ask_completes_full_path(tmp_path):
 d=finish(tmp_path,{'action':'ASK','question':'¿Ves algún edificio con fachada de piedra gris?','selected_evidence':rows()});assert d['status']=='ask';assert json.loads((tmp_path/'audit-sidecar.json').read_text())['answerability_v7']['deterministic_answerability']=='eligible_for_perceptual_review';assert (tmp_path/'commit.json').is_file()
@pytest.mark.parametrize('question',['¿En qué intersección se encuentra el edificio?','¿Ves un autobús azul?','¿Ves una fachada frente a una torre?'])
def test_invalid_questions_fail_after_raw_persistence(tmp_path,question):
 with pytest.raises(Exception):finish(tmp_path,{'action':'ASK','question':question,'selected_evidence':rows()})
 assert (tmp_path/'raw-output.json').is_file() and json.loads((tmp_path/'failure.json').read_text())['raw_output_preserved'] is True and not (tmp_path/'commit.json').exists()
def test_stop_abstain_and_open_description(tmp_path):
 assert finish(tmp_path/'s',{'action':'STOP','reason':'NO_SAFE_DISCRIMINATIVE_FEATURE'})['status']=='abstained';assert finish(tmp_path/'a',{'action':'ABSTAIN','reason':'USER_ANSWERABILITY_UNCERTAIN'})['status']=='abstained';assert finish(tmp_path/'o',{'action':'ASK','question':'¿Cómo es la fachada del edificio que ves?','selected_evidence':rows()})['status']=='ask'
def test_worker_v9_is_explicit():
 s=(ROOT/'scripts/qwen3_vl_visual_question_worker_v9.py').read_text();assert 'source.replace' not in s and 'exec(compile' not in s and 'finalize_generated_v9(' in s
