import hashlib,json,subprocess
from pathlib import Path

ROOT=Path('/tmp/opencode/dq-dev55-a0-recovery-v1');DRY=Path('/tmp/opencode/dq-dev55-a0-dry-run-v1');PREFLIGHT=Path('/tmp/opencode/dq-dev55-resource-preflight-v1.json')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_resource_preflight_passes_without_compute_processes():
 value=json.loads(PREFLIGHT.read_text());assert value['status']=='PASS' and value['gate']['passed'] is True and value['compute_processes_before']==[] and value['authorized_containers_stopped'] is True and value['ct2l_calls']==0 and value['models_loaded'] is False and value['cuda_initialized'] is False
def test_new_a0_is_pending_and_bound_to_resource_release():
 manifest=json.loads((ROOT/'manifest.json').read_text());plan=json.loads((ROOT/'plan.json').read_text());request=json.loads((ROOT/'authorization-ct2l.request.json').read_text())
 assert manifest['status']=='PENDING_OPERATOR_AUTHORIZATION' and manifest['approved'] is False and request['status']=='PENDING_OPERATOR_AUTHORIZATION' and request['approved'] is False
 assert manifest['plan_sha256']==sha(ROOT/'plan.json') and manifest['request_sha256']==sha(ROOT/'authorization-ct2l.request.json') and manifest['resource_preflight_sha256']==sha(PREFLIGHT)
 assert plan['resource_release']['container_state']=='stopped_preserved_not_removed' and plan['resource_release']['d098_runtime_active'] is False and plan['resource_release']['persistent_state_volume']=='atlas-app-state' and plan['resource_release']['gpu_compute_processes']==0
 assert manifest['ct2l_executed'] is False and manifest['a2_authorizations_reused'] is False and request['call']['automatic_retries']==0
def test_dry_run_does_not_consume_or_execute():
 value=json.loads((DRY/'dry-run.json').read_text());assert value['status']=='DRY_RUN_PASS' and value['authorization_consumed'] is False and value['subprocess_started'] is False and value['models_loaded'] is False and value['cuda_initialized'] is False
 assert not (DRY/'attempt.json').exists() and not (DRY/'supervisor.json').exists()
 if (ROOT/'run').exists():
  supervisor=json.loads((ROOT/'run/supervisor.json').read_text());assert supervisor['status']=='SUCCEEDED' and (ROOT/'run/attempt.json').is_file() and (ROOT/'run/ranking.json').is_file()
def test_authorized_containers_remain_stopped_not_removed():
 ids=['f8d9f5e13bd5','01465c8a4c70','c924cd13ecd6'];result=subprocess.run(['docker','inspect','-f','{{.State.Status}}',*ids],capture_output=True,text=True,check=True);assert result.stdout.split()==['exited','exited','exited']
