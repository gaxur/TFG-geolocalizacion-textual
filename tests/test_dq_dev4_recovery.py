import hashlib,json
from pathlib import Path

ROOT=Path('/tmp/opencode/dq-dev4-a0-recovery-v1');DRY=Path('/tmp/opencode/dq-dev4-a0-dry-run-v1')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_new_a0_request_is_pending_specific_and_not_consumed():
 manifest=json.loads((ROOT/'manifest.json').read_text());plan=json.loads((ROOT/'plan.json').read_text());request=json.loads((ROOT/'authorization-ct2l.request.json').read_text())
 assert manifest['status']=='PENDING_OPERATOR_AUTHORIZATION' and manifest['approved'] is False and request['status']=='PENDING_OPERATOR_AUTHORIZATION' and request['approved'] is False
 assert manifest['plan_sha256']==sha(ROOT/'plan.json') and manifest['request_sha256']==sha(ROOT/'authorization-ct2l.request.json') and request['call']['call_id']==manifest['call_id']
 assert request['call']['maximum_calls']==1 and request['call']['automatic_retries']==0 and request['supervisor_required'] is True and request['stable_swap_v2_required'] is True
 assert '58ceb0d49c6ebd9b90020607359a70646f96a1b114e16c84278e928a4487a1a2' in request['consumed_authorizations_forbidden'] and manifest['a2_authorizations_reused'] is False
 assert plan['runtime']['network'] is False and plan['runtime']['image_id'].startswith('sha256:') and plan['candidate_universe']['candidate_count']==253
def test_dry_run_does_not_consume_or_create_real_run():
 value=json.loads((DRY/'dry-run.json').read_text());assert value['status']=='DRY_RUN_PASS' and value['authorization_consumed'] is False and value['subprocess_started'] is False and value['models_loaded'] is False and value['torch_imported'] is False and value['cuda_initialized'] is False
 assert not (ROOT/'run').exists() and '--network' in value['command'] and 'none' in value['command'] and '/models/ViT-L-14-336px.pt' in value['command']
