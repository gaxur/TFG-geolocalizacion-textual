import importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def load_module(name):
 path=ROOT/'scripts'/name;spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def test_pending_request_is_not_approval(archivo_dq):
 PREP=archivo_dq("dq-dev613-v6-evaluation-v4")
 request=json.loads((PREP/'authorization.request.json').read_text());assert request['status']=='PENDING_NEW_EXPLICIT_AUTHORIZATION' and request['approved'] is False and request['gpu_authorized'] is False
def test_authorizer_requires_exact_frozen_hashes_and_new_output():
 source=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/authorize_dq_dev614_h27_v6.py').read_text();assert "'manifest.json':'c7a1bd7e" in source and "'protocol.json':'5df805ea" in source and "'cohort.json':'5af39fbd" in source and "a.output_root.exists() or a.run_root.exists()" in source
def test_supervisor_is_one_shot_bounded_and_no_fallback():
 source=(ROOT/'scripts/run_dq_dev614_h27_v6.py').read_text();assert "maximum_physical_calls':1" in source and "automatic_retries':0" in source and "fallback_permitted':False" in source and 'time.perf_counter()-started>240' in source and "authorization_consumed':True" in source
def test_supervisor_reuses_frozen_docker_command():
 source=(ROOT/'scripts/run_dq_dev614_h27_v6.py').read_text();assert 'from scripts.run_dq_dev613_visual_docker import docker_command' in source and "docker_command(mode='execute'" in source
