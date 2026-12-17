from importlib import import_module
import hashlib
import importlib.util
import json
from pathlib import Path
import stat
import subprocess
import sys

import pytest

from research.visual_question_telemetry_v1 import (
    AtomicWriteError,
    GenerationTelemetryStreamer,
    InstrumentedPrefix,
    JsonNormalizationError,
    TelemetryError,
    TelemetryRecorder,
    generate_with_telemetry,
    json_safe,
    reconcile_stale_telemetry,
    run_staged_fixture,
    write_emergency_error,
    write_json_atomic,
)
qwen3_vl_visual_question_worker = import_module("fases.05_experimentos.DialogueVPR.scripts.qwen3_vl_visual_question_worker")
WorkerTimeout = qwen3_vl_visual_question_worker.WorkerTimeout
deadline = qwen3_vl_visual_question_worker.deadline
profile_identity = qwen3_vl_visual_question_worker.profile_identity


ROOT=Path(__file__).resolve().parents[4]


class Clock:
    def __init__(self):self.value=100.0
    def __call__(self):return self.value
    def advance(self,value):self.value+=value


class Value:
    def __init__(self,value):self.value=value
    def tolist(self):return self.value


def recorder(tmp_path):
    clock=Clock();row=TelemetryRecorder(tmp_path/'telemetry.json',profile_identity={'profile_id':'p','profile_sha256':'a'*64,'profile_canonical_sha256':'b'*64},request_id='r',context_id='c',clock=clock,persist_interval_seconds=1,persist_every_tokens=2);return row,clock


def test_stage_transitions_are_atomic_and_private(tmp_path):
    row,clock=recorder(tmp_path);clock.advance(.2);row.start_stage('model_load');clock.advance(2);row.complete_stage('model_load');doc=json.loads((tmp_path/'telemetry.json').read_text());assert doc['completed_stage']=='model_load';assert doc['stages']['model_load']['duration_ms']==pytest.approx(2000);assert not (tmp_path/'telemetry.json.tmp').exists();assert stat.S_IMODE((tmp_path/'telemetry.json').stat().st_mode)==0o600


def test_partial_tokens_and_timeout_survive(tmp_path):
    row,clock=recorder(tmp_path);row.start_stage('generation');stream=GenerationTelemetryStreamer(row,input_token_count=4);stream.put(Value([[1,2,3,4]]));clock.advance(.5);stream.put(Value([[9]]));clock.advance(1.5);stream.put(Value([[10,11]]));row.finish(status='timeout',timeout_stage='generation',timeout_seconds=90,error_type='WorkerTimeout',error_message='generation_timeout');doc=json.loads((tmp_path/'telemetry.json').read_text());assert doc['status']=='timeout';assert doc['active_stage']=='generation';assert doc['generation']['generated_tokens_observed']==3;assert doc['generation']['first_token_ms']==pytest.approx(500);assert doc['generation']['tokens_per_second_after_first']==pytest.approx(2/1.5);assert doc['timeout']=={'stage':'generation','limit_seconds':90};assert '"token_ids"' not in json.dumps(doc)


def test_streamer_batch_validation_and_empty_end(tmp_path):
    row,_=recorder(tmp_path);row.start_stage('generation');stream=GenerationTelemetryStreamer(row,input_token_count=3)
    with pytest.raises(TelemetryError):stream.put(Value([[1],[2]]))
    stream.end();stream.end();assert row.snapshot()['generation']['generated_tokens_observed']==0;assert row.snapshot()['generation']['stream_ended'] is True


def test_fake_generate_receives_constraints_and_records_tokens(tmp_path):
    row,clock=recorder(tmp_path);row.start_stage('generation');stream=GenerationTelemetryStreamer(row,input_token_count=3)
    class Prefix:
        def __init__(self):self.calls=0
        def __call__(self,batch,sent):self.calls+=1;return [1]
        def metrics_snapshot(self):return {'calls':self.calls,'total_ms':self.calls*.1}
    raw=Prefix();prefix=InstrumentedPrefix(raw,row)
    class Model:
        def generate(self,**kwargs):
            assert kwargs['do_sample'] is False and kwargs['max_new_tokens']==8 and kwargs['prefix_allowed_tokens_fn'] is prefix
            kwargs['streamer'].put(Value([[1,2,3]]));clock.advance(.4);prefix(0,Value([1,2,3]));kwargs['streamer'].put(Value([[4]]));clock.advance(.6);kwargs['streamer'].put(Value([[5,6]]));kwargs['streamer'].end();return 'ok'
    assert generate_with_telemetry(model=Model(),inputs={'input_ids':'fixture'},max_new_tokens=8,prefix_allowed_tokens_fn=prefix,streamer=stream)=='ok';doc=row.snapshot();assert doc['generation']['generated_tokens_observed']==3;assert doc['generation']['first_prefix_callback_ms']==pytest.approx(400);assert doc['generation']['structured_decoder_metrics']['calls']==1


def test_profile_identity_exact_and_canonical(tmp_path):
    first=tmp_path/'a.json';second=tmp_path/'b.json';first.write_text('{"approved":false,"profile_id":"p","policy_id":"q"}\n');second.write_text('{\n "policy_id":"q", "profile_id":"p", "approved":false\n}\n');a=json.loads(first.read_text());b=json.loads(second.read_text());ia=profile_identity(first,a);ib=profile_identity(second,b);assert ia['profile_sha256']!=ib['profile_sha256'];assert ia['profile_canonical_sha256']==ib['profile_canonical_sha256'];assert json.loads(first.read_text())==a


def test_deadline_exposes_stage_and_rejects_zero():
    with pytest.raises(ValueError):
        with deadline(0,'generation'):pass
    error=WorkerTimeout('generation',90);assert error.stage=='generation' and error.seconds==90 and str(error)=='generation_timeout'


def test_d098_exact_sentinel_and_visual_isolation():
    approval=ROOT/'config/freetext_application_approval_d098.json';assert hashlib.sha256(approval.read_bytes()).hexdigest()=='f7cc6df8d8225ca83c3be26538d0bcb869e8d01d75328a0a13cd679d914ab5f1';doc=json.loads(approval.read_text());assert doc['constraints']['vlm_permitted'] is False and doc['constraints']['h38_h61_permitted'] is False;policy=json.loads((ROOT/'fases/05_experimentos/Rendimiento/config/dialogue_visual_question_latency_d104.json').read_text());assert policy['constraints']['gpu_inference_permitted'] is False and policy['constraints']['ground_truth_permitted'] is False


def test_import_worker_does_not_import_backend_or_torch():
    code="import sys, importlib;importlib.import_module('fases.05_experimentos.DialogueVPR.scripts.qwen3_vl_visual_question_worker');print(any(x.startswith('backend.atlas_api') for x in sys.modules), 'torch' in sys.modules, 'transformers' in sys.modules)";result=subprocess.run([sys.executable,'-c',code],cwd=ROOT,check=True,capture_output=True,text=True);assert result.stdout.strip()=='False False False'


def test_non_json_processor_metadata_is_normalized(tmp_path):
    Size=type('SizeDict',(),{'__module__':'transformers.image_processing_utils'});value=Size();value.height=None;value.width=None;value.longest_edge=16777216;value.shortest_edge=65536;value.max_height=None;value.max_width=None
    row,clock=recorder(tmp_path);row.record_input(processor={'size':value,'merge_size':2});document=json.loads((tmp_path/'telemetry.json').read_text());assert document['input']['processor']['size']=={'longest_edge':16777216,'shortest_edge':65536}


def test_unknown_nan_cycles_and_non_string_keys_are_rejected():
    with pytest.raises(JsonNormalizationError):json_safe({'x':object()})
    with pytest.raises(JsonNormalizationError):json_safe({'x':float('nan')})
    with pytest.raises(JsonNormalizationError):json_safe({1:'bad'})
    value=[];value.append(value)
    with pytest.raises(JsonNormalizationError):json_safe(value)


def test_numpy_and_torch_metadata_are_explicitly_normalized():
    np=pytest.importorskip('numpy');torch=pytest.importorskip('torch');value={'scalar':np.int64(7),'float':np.float32(1.5),'array':np.array([[1,2]]),'size':torch.Size([1,2]),'dtype':torch.bfloat16,'device':torch.device('cpu'),'tensor':torch.tensor(9)};result=json_safe(value);assert result=={'scalar':7,'float':1.5,'array':[[1,2]],'size':[1,2],'dtype':'torch.bfloat16','device':'cpu','tensor':9}
    with pytest.raises(JsonNormalizationError):json_safe(torch.tensor([1,2]))


def test_stale_running_reconciliation_requires_liveness_evidence(tmp_path):
    row,_=recorder(tmp_path)
    with pytest.raises(TelemetryError):reconcile_stale_telemetry(row.path,process_alive=lambda owner:True)
    doc=reconcile_stale_telemetry(row.path,process_alive=lambda owner:False);assert doc['status']=='interrupted';assert doc['reconciliation']['reason']=='owner_not_alive';assert reconcile_stale_telemetry(row.path,process_alive=lambda owner:False)['status']=='interrupted'


@pytest.mark.parametrize('stage',('model_load','image_decode','multimodal_processing','guidance_setup','generation','decode','decision_validation'))
def test_each_stage_failure_is_terminal_and_preserves_primary(tmp_path,stage):
    root=tmp_path/stage;row=TelemetryRecorder(root/'telemetry.json',profile_identity={'profile_id':'p'},request_id='r',context_id='c');result=run_staged_fixture(recorder=row,operations={},response_path=root/'response.json',response_document={'ok':True},failure_stage=stage);assert result['status']=='failed';assert str(result['primary'])==f'fixture_failure:{stage}';telemetry=json.loads((root/'telemetry.json').read_text());assert telemetry['status']=='failed';assert telemetry['active_stage']==stage;emergency=json.loads((root/'emergency-error.json').read_text());assert emergency['primary_error']['message']==f'fixture_failure:{stage}';assert not (root/'response.json').exists()


def test_response_write_failure_does_not_mark_completed(tmp_path):
    row,_=recorder(tmp_path)
    def fail(path,document):raise OSError('response disk full')
    result=run_staged_fixture(recorder=row,operations={},response_path=tmp_path/'response.json',response_document={'ok':True},response_writer=fail);assert result['status']=='failed';assert row.snapshot()['status']=='failed';assert row.snapshot()['completed_stage']=='decision_validation';emergency=json.loads((tmp_path/'emergency-error.json').read_text());assert emergency['primary_error']['message']=='response disk full'


def test_telemetry_failure_preserves_primary_in_emergency_sidecar(tmp_path):
    primary=RuntimeError('model failure');secondary=AtomicWriteError('write','not_committed',OSError('disk'))
    write_emergency_error(tmp_path/'emergency-error.json',primary=primary,request_id='r',context_id='c',active_stage='generation',completed_stage='guidance_setup',secondary_errors=(secondary,));doc=json.loads((tmp_path/'emergency-error.json').read_text());assert doc['primary_error']['message']=='model failure';assert doc['secondary_errors'][0]['commit_state']=='not_committed';assert doc['automatic_retry'] is False


def test_atomic_write_keeps_previous_document_on_normalization_failure(tmp_path):
    path=tmp_path/'state.json';write_json_atomic(path,{'version':1});before=path.read_bytes()
    with pytest.raises(AtomicWriteError) as error:write_json_atomic(path,{'bad':object()})
    assert error.value.commit_state=='not_committed';assert path.read_bytes()==before;assert not list(tmp_path.glob('*.tmp'))


def test_success_requires_response_terminal_telemetry_and_commit(tmp_path):
    row,_=recorder(tmp_path);result=run_staged_fixture(recorder=row,operations={},response_path=tmp_path/'response.json',response_document={'ok':True});assert result['status']=='completed';commit=json.loads((tmp_path/'commit.json').read_text());assert commit['status']=='committed';assert commit['response_sha256']==hashlib.sha256((tmp_path/'response.json').read_bytes()).hexdigest();assert commit['telemetry_sha256']==hashlib.sha256((tmp_path/'telemetry.json').read_bytes()).hexdigest();assert json.loads((tmp_path/'telemetry.json').read_text())['status']=='completed'


def test_real_processor_metadata_normalizes_without_unknown_fallback():
    model=Path('/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8')
    if not model.is_dir():pytest.skip('processor local ausente')
    from transformers import AutoProcessor
    processor=AutoProcessor.from_pretrained(model,local_files_only=True);metadata={'size':processor.image_processor.size,'patch_size':processor.image_processor.patch_size,'merge_size':processor.image_processor.merge_size,'dtype':'not_applicable'};normalized=json_safe(metadata);json.dumps(normalized,allow_nan=False);assert normalized['size']['longest_edge']==16777216;assert normalized['size']['shortest_edge']==65536;assert normalized['patch_size']==16;assert normalized['merge_size']==2


def test_terminal_telemetry_failure_keeps_primary_failure(tmp_path):
    row,_=recorder(tmp_path);original=row.finish
    def broken_finish(**kwargs):raise OSError('telemetry terminal unavailable')
    row.finish=broken_finish;result=run_staged_fixture(recorder=row,operations={},response_path=tmp_path/'response.json',response_document={'ok':True},failure_stage='generation');assert result['status']=='failed';assert str(result['primary'])=='fixture_failure:generation';assert str(result['secondary'][0])=='telemetry terminal unavailable';emergency=json.loads((tmp_path/'emergency-error.json').read_text());assert emergency['primary_error']['message']=='fixture_failure:generation';assert emergency['secondary_errors'][0]['message']=='telemetry terminal unavailable';row.finish=original
    JsonNormalizationError,
