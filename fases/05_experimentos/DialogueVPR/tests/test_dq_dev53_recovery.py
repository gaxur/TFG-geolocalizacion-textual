import hashlib,json
from pathlib import Path

ROOT=Path('/tmp/opencode/dq-dev53-a0-recovery-v1');DRY=Path('/tmp/opencode/dq-dev53-a0-dry-run-v1');GIT=Path('/tmp/opencode/dq-dev53-cvg-git-preflight-v1.json')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_new_a0_is_pending_and_hash_bound_to_git_preflight():
 manifest=json.loads((ROOT/'manifest.json').read_text());plan=json.loads((ROOT/'plan.json').read_text());request=json.loads((ROOT/'authorization-ct2l.request.json').read_text())
 assert manifest['status']=='PENDING_OPERATOR_AUTHORIZATION' and manifest['approved'] is False and request['status']=='PENDING_OPERATOR_AUTHORIZATION' and request['approved'] is False
 assert manifest['plan_sha256']==sha(ROOT/'plan.json') and manifest['request_sha256']==sha(ROOT/'authorization-ct2l.request.json') and manifest['call_id']==request['call']['call_id']
 assert manifest['cvg_git_preflight_sha256']==sha(GIT) and plan['runtime_identity']['cvg_git_preflight_sha256']==sha(GIT) and plan['runtime_identity']['cvg_commit']=='6910d2747a94fbe985309bde60cd4732bcbbf50f'
 assert plan['runtime']['git_safe_directory']=='/workspace/resources/external/CVG-Text' and plan['runtime']['git_config_scope']=='process_environment_only' and plan['runtime']['git_wildcard_safe_directory'] is False
 assert manifest['a2_authorizations_reused'] is False and request['call']['maximum_calls']==1 and request['call']['automatic_retries']==0
 assert '3bfed477aa581439b21dd82c0b2a76a447de45833a752c39939d97a807b2923c' in request['forbidden_authorizations']
def test_dry_run_keeps_authorization_unconsumed_and_no_real_run():
 value=json.loads((DRY/'dry-run.json').read_text());assert value['status']=='DRY_RUN_PASS' and value['authorization_consumed'] is False and value['subprocess_started'] is False and value['models_loaded'] is False and value['torch_imported'] is False and value['cuda_initialized'] is False
 assert value['git_safe_directory']=='/workspace/resources/external/CVG-Text' and 'GIT_CONFIG_COUNT=1' in value['command'] and 'GIT_CONFIG_KEY_0=safe.directory' in value['command'] and 'GIT_CONFIG_VALUE_0=/workspace/resources/external/CVG-Text' in value['command']
 assert not (DRY/'attempt.json').exists() and not (DRY/'supervisor.json').exists()
 if (ROOT/'run').exists():assert (ROOT/'run/attempt.json').is_file() and (ROOT/'run/supervisor.json').is_file() and not (ROOT/'run/ranking.json').exists()
def test_supervisor_v3_and_worker_remain_frozen():
 project=Path(__file__).resolve().parents[4];assert sha(project/'research/ct2l_supervisor_v3.py')=='2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c';assert sha(project/'fases/05_experimentos/CT2L/scripts/run_dq_dev2_exhaustive_ct2l_worker.py')=='d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce'
