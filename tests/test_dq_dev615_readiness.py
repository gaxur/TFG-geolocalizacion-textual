import hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];READY=Path('/tmp/opencode/dq-dev615-h27-v8-readiness-v1')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_prompt_schema_cohort_are_byte_exact():
 parent=Path('/tmp/opencode/dq-dev613-v6-evaluation-v4');assert sha(READY/'request.json')==sha(parent/'request.json') and sha(READY/'decision-schema.json')==sha(parent/'decision-schema.json') and sha(READY/'cohort.json')==sha(parent/'cohort.json')
def test_profile_links_explicit_v8_and_seam():
 p=json.loads((READY/'profile.json').read_text());assert p['contract_version']=='dialoguevpr-qwen3-vl-visual-profile-v8' and p['worker_sha256']==sha(ROOT/'scripts/qwen3_vl_visual_question_worker_v8.py') and p['worker_support_sha256']==sha(ROOT/'research/dialoguevpr_visual_worker_v8.py') and p['post_generation_seam_sha256']==sha(ROOT/'scripts/run_dq_dev615_post_generation_seam.py')
def test_new_authorization_is_pending_and_old_consumed():
 a=json.loads((READY/'authorization.request.json').read_text());assert a['status']=='PENDING_NEW_EXPLICIT_AUTHORIZATION' and a['approved'] is False and a['gpu_authorized'] is False and a['authorization_consumed_dq_dev614']=='e19efef2ae3161a1e5cc1638b718a5089103ef1d1daffd8ffdd851d7258209ff' and a['automatic_retries']==0 and a['fallback_permitted'] is False
def test_manifest_is_ready_without_gpu():
 m=json.loads((READY/'manifest.json').read_text());assert m['status']=='H27_V6_WORKER_READY_FOR_NEW_AUTHORIZATION' and m['prompt_unchanged'] and m['schema_unchanged'] and m['cohort_unchanged'] and m['gpu_inferences']==m['model_loads']==0 and m['approved'] is False
def test_launcher_is_validate_only():
 source=(ROOT/'scripts/run_dq_dev615_visual_docker.py').read_text();assert "solo autoriza validate-only" in source and 'run_dq_dev615_visual_container.py' in source
