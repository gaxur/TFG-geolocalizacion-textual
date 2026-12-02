import importlib.util
from pathlib import Path
PROJECT=Path(__file__).resolve().parents[1];LAUNCHER=PROJECT/'scripts/run_dq_dev68_visual_docker.py'
def module():spec=importlib.util.spec_from_file_location('dq68',LAUNCHER);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def command(tmp_path,mode='validate'):
 for name in ('pilot','images','model','run'):(tmp_path/name).mkdir()
 auth=tmp_path/'auth.json';auth.write_text('{}');site=Path('/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages');return module().docker_command(mode=mode,pilot=tmp_path/'pilot',authorization=auth,images=tmp_path/'images',model=tmp_path/'model',xgrammar_site=site,run_root=tmp_path/'run')
def test_docker_boundary_unchanged_from_dq67(tmp_path):
 values=command(tmp_path);assert '/tmp:rw,noexec,nosuid,nodev,size=4g' in values and '/run/dq66-triton:rw,exec,nosuid,nodev,size=256m' in values and 'TRITON_CACHE_DIR=/run/dq66-triton/cache' in values;assert '--network' in values and values[values.index('--network')+1]=='none' and '--read-only' in values and values[values.index('--cap-drop')+1]=='ALL' and '--gpus' not in values
def test_worker_v3_and_single_writable_mount(tmp_path):
 values=command(tmp_path);assert '/workspace/integrated/scripts/run_dq_dev68_visual_container.py' in values;mounts=[values[i+1] for i,x in enumerate(values) if x=='-v'];assert len(mounts)==10 and sum(x.endswith(':rw') for x in mounts)==1
def test_dq67_authorization_consumed():assert '3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61' in module().CONSUMED
