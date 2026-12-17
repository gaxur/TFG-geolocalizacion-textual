import ast,hashlib,json
from pathlib import Path

ROOT=Path('/tmp/opencode/dq-dev51-a0-recovery-v1');DRY=Path('/tmp/opencode/dq-dev51-a0-dry-run-v1');PROJECT=Path(__file__).resolve().parents[4]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_pending_a0_is_hash_bound_and_does_not_reuse_authorizations():
 manifest=json.loads((ROOT/'manifest.json').read_text());plan=json.loads((ROOT/'plan.json').read_text());request=json.loads((ROOT/'authorization-ct2l.request.json').read_text())
 assert manifest['status']=='PENDING_OPERATOR_AUTHORIZATION' and manifest['approved'] is False and request['status']=='PENDING_OPERATOR_AUTHORIZATION' and request['approved'] is False
 assert manifest['plan_sha256']==sha(ROOT/'plan.json') and manifest['request_sha256']==sha(ROOT/'authorization-ct2l.request.json') and manifest['call_id']==request['call']['call_id']
 assert manifest['a2_authorizations_reused'] is False and request['call']['maximum_calls']==1 and request['call']['automatic_retries']==0
 assert plan['candidate_universe']['candidate_count']==253 and {'candidate_id_set_sha256','canonical_storage_order_sha256'}<=set(plan['candidate_universe'])
 assert plan['runtime']['validator_contract']=='dq-dev51-ct2l-supervisor-v3' and plan['runtime']['image_id'].startswith('sha256:')
def test_dry_run_is_cpu_only_and_command_is_frozen():
 value=json.loads((DRY/'dry-run.json').read_text());assert value['status']=='DRY_RUN_PASS' and value['authorization_consumed'] is False and value['subprocess_started'] is False and value['models_loaded'] is False and value['torch_imported'] is False and value['cuda_initialized'] is False
 assert not (DRY/'attempt.json').exists() and not (DRY/'supervisor.json').exists() and '--network' in value['command'] and 'none' in value['command'] and '/models/ViT-L-14-336px.pt' in value['command']
 if (ROOT/'run').exists():assert (ROOT/'run/attempt.json').is_file() and (ROOT/'run/supervisor.json').is_file() and not (ROOT/'run/ranking.json').exists()
def test_adapter_does_not_import_model_runtime():
 source=(PROJECT/'fases/05_experimentos/CT2L/scripts/run_dq_dev51_ct2l_adapter.py').read_text();tree=ast.parse(source);imports={(x.module or '') for x in ast.walk(tree) if isinstance(x,ast.ImportFrom)};assert not any(x.startswith(('torch','clip','src.tfg_phase0.crosstext2loc_runtime')) for x in imports)
