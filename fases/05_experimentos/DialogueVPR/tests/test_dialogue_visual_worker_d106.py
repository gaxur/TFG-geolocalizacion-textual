import hashlib,json
from pathlib import Path
import subprocess,sys
import pytest
from jsonschema import Draft202012Validator
from research.dialogue_visual_compact_d105 import build_alias_map
from research.dialogue_visual_uncertainty_d106 import UNCERTAINTY_SUFFIX,core_schema
from research.dialogue_visual_worker_d106 import D106WorkerError,diagnostic_document,ensure_fresh_output_root,process_decoded_output,publish_failure
from research.visual_question_telemetry_v1 import TelemetryRecorder

def context():return {'context_id':'ctx','description_original':'Veo una plaza.','description_effective':'I see a square.','history':[],'images':[{'image_id':f'image-{n}'} for n in range(1,5)],'candidates':[{'slot_id':f'candidate-{n:02d}','selected_image_ids':[f'image-{n}']} for n in range(1,5)]}
def setup(tmp_path):
 ctx=context();aliases=build_alias_map(ctx);request={'request_id':'req','generation':{'max_new_tokens':96}};profile={'profile_id':'p','profile_sha256':'a'*64,'profile_canonical_sha256':'b'*64};recorder=TelemetryRecorder(tmp_path/'telemetry.json',profile_identity=profile,request_id='req',context_id='ctx');recorder.record_input(input_tokens=100);recorder.start_stage('decision_validation');return ctx,aliases,request,profile,recorder
def diagnostic_schema():return json.loads((Path(__file__).resolve().parents[4]/'schemas/dialogue_visual_generation_diagnostic_d106.schema.json').read_text())
def ask():return {'a':'A','q':'¿La fachada tiene arcos visibles?','c':['C1','C2'],'i':['I1','I2']}

@pytest.mark.parametrize('payload,action',[({'a':'S','r':'D'},'STOP'),(ask(),'ASK')])
def test_successful_ask_stop_materializes_diagnostic_response_and_commit(tmp_path,payload,action):
 ctx,aliases,request,profile,recorder=setup(tmp_path);raw=json.dumps(payload,ensure_ascii=False,separators=(',',':'));decision=process_decoded_output(raw=raw,output_tokens=35,max_new_tokens=96,termination_reason='eos',decoder_metrics={'engine':'xgrammar','calls':35},request=request,context=ctx,aliases=aliases,schema=core_schema(aliases),profile_identity=profile,recorder=recorder,output_root=tmp_path,diagnostic_schema=diagnostic_schema());assert decision['action']==action;assert (tmp_path/'commit.json').is_file();commit=json.loads((tmp_path/'commit.json').read_text());assert commit['response_sha256']==hashlib.sha256((tmp_path/'response.json').read_bytes()).hexdigest();assert commit['generation_diagnostic_sha256']==hashlib.sha256((tmp_path/'generation-diagnostic.json').read_bytes()).hexdigest();assert json.loads((tmp_path/'telemetry.json').read_text())['status']=='completed'
 if action=='ASK':assert decision['question'].endswith(UNCERTAINTY_SUFFIX);assert decision['question_core']=='¿La fachada tiene arcos visibles?';assert decision['grounding']['resolved_image_ids']==['image-1','image-2']
 else:assert decision['question'] is None

@pytest.mark.parametrize('raw,error_type',[('{"a":"A"','JSONDecodeError'),(json.dumps({'a':'A','q':'texto','c':['C1','C2'],'i':['I1','I2']}),'ValidationError'),(json.dumps({'a':'A','q':'¿Ves candidate-01?','c':['C1','C2'],'i':['I1','I2']}),'UncertaintyPolicyError')])
def test_invalid_json_draft_or_materialization_preserves_raw_without_commit(tmp_path,raw,error_type):
 ctx,aliases,request,profile,recorder=setup(tmp_path)
 with pytest.raises(Exception) as raised:process_decoded_output(raw=raw,output_tokens=10,max_new_tokens=96,termination_reason='other',decoder_metrics={},request=request,context=ctx,aliases=aliases,schema=core_schema(aliases),profile_identity=profile,recorder=recorder,output_root=tmp_path)
 assert type(raised.value).__name__==error_type;diagnostic=json.loads((tmp_path/'generation-diagnostic.json').read_text());assert diagnostic['raw_output']==raw;assert diagnostic['raw_output_sha256']==hashlib.sha256(raw.encode()).hexdigest();assert diagnostic['validation']['error_type']==error_type;assert not (tmp_path/'commit.json').exists()

def test_diagnostic_truncation_is_declared_and_schema_valid(tmp_path):
 raw='x'*5000;doc=diagnostic_document(request_id='r',context_id='c',profile_identity={},raw=raw,output_tokens=96,max_new_tokens=96,termination_reason='max_new_tokens',decoder_metrics={});assert len(doc['raw_output'])==4096;assert doc['raw_output_truncated_for_persistence'] is True;assert doc['raw_output_sha256']==hashlib.sha256(raw.encode()).hexdigest();schema=json.loads((Path(__file__).resolve().parents[4]/'schemas/dialogue_visual_generation_diagnostic_d106.schema.json').read_text());Draft202012Validator(schema).validate(doc)

def test_failure_fallback_has_no_commit_and_preserves_primary(tmp_path):
 ctx,aliases,request,profile,recorder=setup(tmp_path);error=RuntimeError('generation failed');publish_failure(error=error,request=request,context=ctx,profile_identity=profile,recorder=recorder,output_root=tmp_path);response=json.loads((tmp_path/'response.json').read_text());assert response['decision']['action']=='STOP';assert response['decision']['abstention_reason']=='OUTPUT_INVALID';assert not (tmp_path/'commit.json').exists();emergency=json.loads((tmp_path/'emergency-error.json').read_text());assert emergency['primary_error']['message']=='generation failed';assert json.loads((tmp_path/'telemetry.json').read_text())['status']=='failed'

def test_timeout_fallback_is_distinct(tmp_path):
 ctx,aliases,request,profile,recorder=setup(tmp_path);error=TimeoutError('generation_timeout');publish_failure(error=error,request=request,context=ctx,profile_identity=profile,recorder=recorder,output_root=tmp_path,timeout=True);assert json.loads((tmp_path/'response.json').read_text())['decision']['abstention_reason']=='WORKER_TIMEOUT';assert json.loads((tmp_path/'telemetry.json').read_text())['status']=='timeout'

def test_fresh_output_root_rejects_terminal_or_running_artifacts(tmp_path):
 ensure_fresh_output_root(tmp_path);(tmp_path/'response.json').write_text('{}')
 with pytest.raises(D106WorkerError):ensure_fresh_output_root(tmp_path)

def test_worker_is_import_safe_and_stub_removed():
 source=(Path(__file__).resolve().parents[4]/'fases/05_experimentos/DialogueVPR/scripts/qwen3_vl_uncertainty_question_worker_d106.py').read_text();assert 'D106 GPU execution not enabled' not in source;assert 'process_decoded_output' in source;assert 'max_new_tokens=96' in source;assert "deadline(90,'generation')" in source

def test_pending_profile_blocks_before_gpu_and_tamper_is_detected_cpu(tmp_path):
 root=Path(__file__).resolve().parents[4];fixture=Path('/tmp/opencode/d106-uncertainty-host-final-v1')
 if not (fixture/'profile.json').is_file():pytest.skip('fixture D106 ausente')
 command=[sys.executable,str(root/'fases/05_experimentos/DialogueVPR/scripts/qwen3_vl_uncertainty_question_worker_d106.py'),'--profile',str(fixture/'profile.json'),'--policy',str(root/'fases/05_experimentos/DialogueVPR/config/dialogue_visual_uncertainty_d106_v1.json'),'--inventory','/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/results/generated/mapillary/d004-buffer100m/inventory.json','--model-root','/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8','--root',str(fixture),'--authorized-root','/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/data/cache/mapillary','--output-root',str(tmp_path/'blocked'),'--validate-only'];result=subprocess.run(command,cwd=root,check=True,capture_output=True,text=True);assert json.loads(result.stdout)['abstention_reason']=='POLICY_BLOCKED';assert not (tmp_path/'blocked').exists()

def test_response_never_contains_invalid_raw(tmp_path):
 ctx,aliases,request,profile,recorder=setup(tmp_path);raw='{"a":"A","q":"secret invalid';
 with pytest.raises(Exception):process_decoded_output(raw=raw,output_tokens=3,max_new_tokens=96,termination_reason='other',decoder_metrics={},request=request,context=ctx,aliases=aliases,schema=core_schema(aliases),profile_identity=profile,recorder=recorder,output_root=tmp_path)
 publish_failure(error=RuntimeError('invalid output'),request=request,context=ctx,profile_identity=profile,recorder=recorder,output_root=tmp_path);response=(tmp_path/'response.json').read_text();assert raw not in response;assert json.loads((tmp_path/'generation-diagnostic.json').read_text())['raw_output']==raw
