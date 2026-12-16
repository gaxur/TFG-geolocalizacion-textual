import hashlib,json,subprocess,sys
from pathlib import Path
import pytest
from research.dialoguevpr_visual_worker_v8 import finalize_generated_v8
from research.visual_question_telemetry_v1 import TelemetryRecorder
ROOT=Path(__file__).resolve().parents[4];P=Path('/tmp/opencode/dq-dev613-v6-evaluation-v4');REQUEST=json.loads((P/'request.json').read_text());CONTEXT=json.loads((P/'context.json').read_text());ALIASES=json.loads((P/'aliases.json').read_text());SCHEMA=json.loads((P/'decision-schema.json').read_text());IDENTITY={'profile_sha256':'a'*64,'authorization_sha256':'b'*64,'request_id':REQUEST['request_id']};MODEL={'model_id':'fixture','revision':'x','snapshot_sha256':'c'*64,'real_model_inference':False}
def rows():
 keys=list(ALIASES['candidates'])[:2];return [{'candidate':k,'image':ALIASES['candidate_images'][k][0],'osm_evidence':[ref for ref,row in ALIASES['osm_descriptions'].items() if row['candidate_alias']==k][:1]} for k in keys]
def ask(question='¿Ves algún edificio con fachada de piedra?'):return {'action':'ASK','question':question,'selected_evidence':rows()}
def recorder(root):
 r=TelemetryRecorder(root/'telemetry.json',profile_identity=IDENTITY,request_id=REQUEST['request_id'],context_id=CONTEXT['context_id']);r.record_generation_limit(512);r.record_input(image_count=3);r.start_stage('generation');r.record_tokens(50);r.stream_ended();r.complete_stage('generation');return r
def finish(tmp_path,payload,writer=None,history=None):
 raw=json.dumps(payload,ensure_ascii=False);kwargs={'output_root':tmp_path,'raw':raw,'output_tokens':50,'maximum_new_tokens':512,'termination_reason':'stop_token','identity':IDENTITY,'request':REQUEST,'context':CONTEXT,'history':CONTEXT['history'] if history is None else history,'aliases':ALIASES,'schema':SCHEMA,'model':MODEL,'recorder':recorder(tmp_path)}
 if writer is not None:kwargs['writer']=writer
 return finalize_generated_v8(**kwargs)
@pytest.mark.parametrize('payload,status',[pytest.param(ask(),'ask',id='ask'),pytest.param({'action':'STOP','reason':'NO_SAFE_DISCRIMINATIVE_FEATURE'},'abstained',id='stop'),pytest.param({'action':'ABSTAIN','reason':'PROXY_EVIDENCE_AMBIGUOUS'},'abstained',id='abstain')])
def test_full_path_valid_decisions_publish_raw_response_sidecar_commit(tmp_path,payload,status):
 d=finish(tmp_path,payload);assert d['status']==status
 for name in ('raw-output.json','audit-sidecar.json','response.json','telemetry.json','commit.json'):assert (tmp_path/name).is_file()
 commit=json.loads((tmp_path/'commit.json').read_text());assert commit['raw_output_sha256']==hashlib.sha256((tmp_path/'raw-output.json').read_bytes()).hexdigest() and commit['automatic_retries']==0
def test_json_failure_happens_after_raw_persistence(tmp_path):
 with pytest.raises(json.JSONDecodeError):finalize_generated_v8(output_root=tmp_path,raw='{"action":',output_tokens=10,maximum_new_tokens=512,termination_reason='max_new_tokens',identity=IDENTITY,request=REQUEST,context=CONTEXT,history=CONTEXT['history'],aliases=ALIASES,schema=SCHEMA,model=MODEL,recorder=recorder(tmp_path));assert (tmp_path/'raw-output.json').is_file() and (tmp_path/'failure.json').is_file() and not (tmp_path/'response.json').exists()
@pytest.mark.parametrize('payload',[ask(rows()[0]['candidate']),ask('¿Ves un autobús azul?'),ask('¿Ves una fachada frente a otra?'),{'action':'ASK','question':'¿Ves edificios?','selected_evidence':[rows()[0],rows()[0]]}])
def test_grounding_semantic_and_temporary_failures_preserve_raw(tmp_path,payload):
 with pytest.raises(Exception):finish(tmp_path,payload)
 assert (tmp_path/'raw-output.json').is_file() and json.loads((tmp_path/'failure.json').read_text())['raw_output_preserved'] is True and not (tmp_path/'commit.json').exists()
def test_history_must_match_original_context_before_persistence(tmp_path):
 with pytest.raises(ValueError,match='history/context divergente'):finish(tmp_path,ask(),history=[{'question':'x'}]);assert not (tmp_path/'raw-output.json').exists()
def test_persistence_failure_stops_before_validation_and_records_failure(tmp_path):
 calls=[]
 def writer(path,document):
  calls.append(path.name)
  if path.name=='raw-output.json':raise OSError('disk full')
  from research.visual_question_telemetry_v1 import write_json_atomic
  return write_json_atomic(path,document)
 with pytest.raises(OSError,match='disk full'):finish(tmp_path,ask(),writer=writer)
 assert calls[0]=='raw-output.json' and (tmp_path/'failure.json').is_file() and not (tmp_path/'response.json').exists()
def test_signature_is_explicit_and_context_keyword_absent():
 source=(ROOT/'scripts/qwen3_vl_visual_question_worker_v8.py').read_text();assert 'finalize_generated_v8(' in source and "history=context.get('history',[])" in source and 'context=context' in source;support=(ROOT/'research/dialoguevpr_visual_worker_v8.py').read_text();assert 'context:Mapping[str,Any],history:Sequence' in support
def test_no_retries_fallback_or_dynamic_exec_in_worker_v8():
 source=(ROOT/'scripts/qwen3_vl_visual_question_worker_v8.py').read_text();assert "with_name('qwen3_vl_visual_question_worker" not in source and 'exec(compile(' not in source and 'source.replace(' not in source and 'automatic_retries' in source and 'fallback_executed' in source
def test_cli_seam_uses_real_finalizer(tmp_path):
 fixture=tmp_path/'fixture.json';fixture.write_text(json.dumps({'raw_output':json.dumps(ask(),ensure_ascii=False),'output_tokens':50,'termination_reason':'stop_token'}));out=tmp_path/'out';result=subprocess.run([sys.executable,str(ROOT/'scripts/run_dq_dev615_post_generation_seam.py'),'--root',str(P),'--raw-fixture',str(fixture),'--output-root',str(out)],capture_output=True,text=True);assert result.returncode==0 and json.loads(result.stdout)['status']=='COMPLETED' and (out/'commit.json').is_file()
