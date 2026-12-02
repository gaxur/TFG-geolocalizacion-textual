import importlib.util
from pathlib import Path
PROJECT=Path(__file__).resolve().parents[1];LAUNCHER=PROJECT/'scripts/run_dq_dev67_visual_docker.py'
def module():spec=importlib.util.spec_from_file_location('dq67launch',LAUNCHER);loaded=importlib.util.module_from_spec(spec);spec.loader.exec_module(loaded);return loaded
def command(tmp_path,mode='validate'):
 for name in ('pilot','images','model','run'):(tmp_path/name).mkdir()
 auth=tmp_path/'auth.json';auth.write_text('{}');site=Path('/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages');return module().docker_command(mode=mode,pilot=tmp_path/'pilot',authorization=auth,images=tmp_path/'images',model=tmp_path/'model',xgrammar_site=site,run_root=tmp_path/'run')
def test_launcher_preserves_dq66_security_and_triton(tmp_path):
 values=command(tmp_path);assert '/tmp:rw,noexec,nosuid,nodev,size=4g' in values and '/run/dq66-triton:rw,exec,nosuid,nodev,size=256m' in values and 'TRITON_CACHE_DIR=/run/dq66-triton/cache' in values;assert '--network' in values and values[values.index('--network')+1]=='none' and '--read-only' in values and values[values.index('--cap-drop')+1]=='ALL' and '--gpus' not in values
def test_only_execute_adds_gpu_and_worker_v2_is_used(tmp_path):
 validate=command(tmp_path);root=tmp_path/'run2';root.mkdir();site=Path('/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages');execute=module().docker_command(mode='execute',pilot=tmp_path/'pilot',authorization=tmp_path/'auth.json',images=tmp_path/'images',model=tmp_path/'model',xgrammar_site=site,run_root=root);assert execute[3:5]==['--gpus','all'] and '--gpus' not in validate and '/workspace/integrated/scripts/run_dq_dev67_visual_container.py' in execute
def test_mounts_keep_inputs_read_only(tmp_path):
 values=command(tmp_path);mounts=[values[i+1] for i,x in enumerate(values) if x=='-v'];assert len(mounts)==10 and sum(x.endswith(':rw') for x in mounts)==1 and all(x.endswith((':ro',':rw')) for x in mounts)
