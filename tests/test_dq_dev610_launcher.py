import importlib.util
from pathlib import Path
PROJECT=Path(__file__).resolve().parents[1];LAUNCHER=PROJECT/'scripts/run_dq_dev610_visual_docker.py'
def module():spec=importlib.util.spec_from_file_location('dq610',LAUNCHER);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def command(tmp_path,mode='validate'):
 for name in ('pilot','images','model','run'):(tmp_path/name).mkdir()
 auth=tmp_path/'auth.json';auth.write_text('{}');site=Path('/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages');return module().docker_command(mode=mode,pilot=tmp_path/'pilot',authorization=auth,images=tmp_path/'images',model=tmp_path/'model',xgrammar_site=site,run_root=tmp_path/'run')
def test_infrastructure_unchanged(tmp_path):
 v=command(tmp_path);assert '/tmp:rw,noexec,nosuid,nodev,size=4g' in v and '/run/dq66-triton:rw,exec,nosuid,nodev,size=256m' in v and '--gpus' not in v and v[v.index('--cap-drop')+1]=='ALL'
def test_worker_v5_and_single_writable_mount(tmp_path):
 v=command(tmp_path);assert '/workspace/integrated/scripts/run_dq_dev610_visual_container.py' in v;mounts=[v[i+1] for i,x in enumerate(v) if x=='-v'];assert len(mounts)==10 and sum(x.endswith(':rw') for x in mounts)==1
def test_dq69_authorization_consumed():assert '879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d' in module().CONSUMED
