import importlib.util
from pathlib import Path
PROJECT=Path(__file__).resolve().parents[1];L=PROJECT/'scripts/run_dq_dev611_visual_docker.py'
def module():s=importlib.util.spec_from_file_location('dq611',L);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def command(tmp_path,mode='validate'):
 for n in ('pilot','images','model','run'):(tmp_path/n).mkdir()
 a=tmp_path/'a.json';a.write_text('{}');site=Path('/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages');return module().docker_command(mode=mode,pilot=tmp_path/'pilot',authorization=a,images=tmp_path/'images',model=tmp_path/'model',xgrammar_site=site,run_root=tmp_path/'run')
def test_infrastructure_unchanged(tmp_path):
 v=command(tmp_path);assert '/tmp:rw,noexec,nosuid,nodev,size=4g' in v and '/run/dq66-triton:rw,exec,nosuid,nodev,size=256m' in v and '--gpus' not in v and v[v.index('--cap-drop')+1]=='ALL'
def test_worker_v6_and_mounts(tmp_path):
 v=command(tmp_path);assert '/workspace/integrated/scripts/run_dq_dev611_visual_container.py' in v;mounts=[v[i+1] for i,x in enumerate(v) if x=='-v'];assert len(mounts)==10 and sum(x.endswith(':rw') for x in mounts)==1
def test_dq610_authorization_consumed():assert '6b227ad95e0f1c88d2e12ce1ae6ef88dc54e2b15ef7d59c511aae2d4629c77e2' in module().CONSUMED
