from importlib import import_module
import json,subprocess,sys
from pathlib import Path
import pytest

ct2l_supervisor_v2 = import_module("fases.04_integracion_ia.CT2L.ct2l_supervisor_v2")
candidate_ids_hash = ct2l_supervisor_v2.candidate_ids_hash
run_once = ct2l_supervisor_v2.run_once
from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError
ROOT=Path(__file__).resolve().parents[4];DOUBLE=ROOT/'fases/04_integracion_ia/CT2L/tests/fixtures/ct2l_worker_double.py'
def setup(tmp_path,scenario):
 root=tmp_path/scenario;root.mkdir();ids=[f'c{i:03d}' for i in range(253)];ids_path=root/'ids.json';ids_path.write_text(json.dumps(ids));request=root/'request.json';request.write_text(json.dumps({'call_id':'call-1'}));attempt={'schema_version':'1.0','contract_version':'dq-dev4-ct2l-attempt-v1','attempt_id':'attempt-1','call_id':'call-1','authorization_sha256':'a'*64,'request_sha256':__import__('hashlib').sha256(request.read_bytes()).hexdigest(),'request_path':str(request),'automatic_retries':0};output=root/'ranking.json';command=[sys.executable,str(DOUBLE),'--scenario',scenario,'--request',str(request),'--output',str(output),'--candidate-ids',str(ids_path)];return root,attempt,command,output,candidate_ids_hash(ids)
@pytest.mark.parametrize(('scenario','kind'),[('pre_model_failure','WORKER_PRE_MODEL_FAILED'),('model_init_failure','MODEL_INIT_FAILED'),('nonzero_no_stderr','WORKER_PRE_MODEL_FAILED'),('missing_output','OUTPUT_MISSING'),('partial_output','OUTPUT_CONTRACT_INVALID'),('short_ranking','OUTPUT_CONTRACT_INVALID'),('divergent_universe','OUTPUT_CONTRACT_INVALID')])
def test_failures_persist_supervisor_and_never_publish_valid_result(tmp_path,scenario,kind):
 root,attempt,command,output,universe=setup(tmp_path,scenario);doc=run_once(root=root,attempt=attempt,command=command,ranking_path=output,expected_ids_hash=universe)
 assert doc['status']=='FAILED' and doc['failure_kind']==kind and doc['automatic_retries']==0 and (root/'attempt.json').is_file() and (root/'supervisor.json').is_file() and doc['validation'] is None
 if scenario=='pre_model_failure':assert 'pre-model failure' in doc['stderr']['text']
def test_success_is_auditable_and_idempotent(tmp_path):
 root,attempt,command,output,universe=setup(tmp_path,'success');first=run_once(root=root,attempt=attempt,command=command,ranking_path=output,expected_ids_hash=universe);second=run_once(root=root,attempt=attempt,command=['must-not-run'],ranking_path=output,expected_ids_hash=universe)
 assert first==second and first['status']=='SUCCEEDED' and first['validation']['candidate_count']==253
def test_consumed_failed_attempt_cannot_reexecute(tmp_path):
 root,attempt,command,output,universe=setup(tmp_path,'pre_model_failure');run_once(root=root,attempt=attempt,command=command,ranking_path=output,expected_ids_hash=universe);(root/'supervisor.json').unlink()
 with pytest.raises(DialogueTransitionError,match='consumida'):run_once(root=root,attempt=attempt,command=command,ranking_path=output,expected_ids_hash=universe)
def test_process_init_failure_and_signal_are_persisted(tmp_path):
 root,attempt,command,output,universe=setup(tmp_path,'init');doc=run_once(root=root,attempt=attempt,command=command,ranking_path=output,expected_ids_hash=universe,executor=lambda *a,**k:(_ for _ in ()).throw(OSError('no exec')));assert doc['failure_kind']=='PROCESS_INIT_FAILED' and 'no exec' in doc['stderr']['text']
 root,attempt,command,output,universe=setup(tmp_path,'interrupted');doc=run_once(root=root,attempt=attempt,command=command,ranking_path=output,expected_ids_hash=universe);assert doc['returncode']!=0 and doc['status']=='FAILED'
def test_timeout_and_secret_redaction_are_persisted(tmp_path):
 root,attempt,command,output,universe=setup(tmp_path,'timeout');command+=['--token','secret-value'];doc=run_once(root=root,attempt=attempt,command=command,ranking_path=output,expected_ids_hash=universe,executor=lambda *a,**k:(_ for _ in ()).throw(subprocess.TimeoutExpired(a[0],1,output='partial',stderr='timeout stderr')))
 assert doc['failure_kind']=='WORKER_TIMEOUT' and doc['timed_out'] is True and doc['stdout']['text']=='partial' and doc['stderr']['text']=='timeout stderr' and 'secret-value' not in doc['command'] and '[REDACTED]' in doc['command']
def test_different_attempt_in_existing_root_fails_closed(tmp_path):
 root,attempt,command,output,universe=setup(tmp_path,'success');run_once(root=root,attempt=attempt,command=command,ranking_path=output,expected_ids_hash=universe);different={**attempt,'attempt_id':'different'}
 with pytest.raises(DialogueTransitionError,match='otro intento'):run_once(root=root,attempt=different,command=command,ranking_path=output,expected_ids_hash=universe)
