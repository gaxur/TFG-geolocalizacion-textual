import json,subprocess
from pathlib import Path
from importlib import import_module

preflight_dq_dev53_cvg_git = import_module("fases.05_experimentos.DialogueVPR.scripts.preflight_dq_dev53_cvg_git")
EXPECTED = preflight_dq_dev53_cvg_git.EXPECTED
SAFE = preflight_dq_dev53_cvg_git.SAFE
run_preflight = preflight_dq_dev53_cvg_git.run_preflight
from scripts.run_dq_dev53_ct2l_adapter import docker_command,git_environment

ROOT=Path(__file__).resolve().parents[4]
def test_adapter_injects_exact_safe_directory_without_wildcard_or_global():
 env=git_environment();assert env==['-e','GIT_CONFIG_COUNT=1','-e','GIT_CONFIG_KEY_0=safe.directory','-e',f'GIT_CONFIG_VALUE_0={SAFE}'];assert '*' not in ' '.join(env)
 command=docker_command(integrated_root=ROOT,resource_root=ROOT,output_root=ROOT,request=ROOT/'request.json',clip=ROOT/'ViT-L-14-336px.pt',worker='worker.py',cvg_utils_sha256='a'*64);joined=' '.join(command);assert '--network none' in joined and '--read-only' in command and f'GIT_CONFIG_VALUE_0={SAFE}' in command and '/models/ViT-L-14-336px.pt' in command and '--gpus' in command
def test_git_preflight_accepts_expected_commit_and_rejects_divergence(tmp_path):
 ok=lambda *a,**k:subprocess.CompletedProcess(a[0],0,EXPECTED+'\n','');doc=run_preflight(project_root=tmp_path,output=tmp_path/'ok.json',executor=ok);assert doc['status']=='PASS' and doc['commit_matches'] and doc['stderr']=='' and doc['gpu_requested'] is False
 bad=run_preflight(project_root=tmp_path,output=tmp_path/'bad.json',executor=ok,expected_commit='0'*40);assert bad['status']=='FAIL' and bad['commit_matches'] is False
def test_git_failure_is_observable_and_does_not_start_ct2l(tmp_path):
 fail=lambda *a,**k:subprocess.CompletedProcess(a[0],128,'','fatal: dubious ownership');doc=run_preflight(project_root=tmp_path,output=tmp_path/'fail.json',executor=fail);assert doc['status']=='FAIL' and doc['returncode']==128 and 'dubious ownership' in doc['stderr'] and doc['models_loaded'] is False and doc['gpu_requested'] is False
def test_real_preflight_artifact_passes_without_gpu():
 path=Path('/tmp/opencode/dq-dev53-cvg-git-preflight-v1.json');doc=json.loads(path.read_text());assert doc['status']=='PASS' and doc['observed_commit']==EXPECTED and doc['returncode']==0 and doc['stderr']=='' and doc['gpu_requested'] is False and doc['torch_imported'] is False and doc['cuda_initialized'] is False
