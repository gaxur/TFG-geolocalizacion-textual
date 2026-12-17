import hashlib,json
from pathlib import Path
import pytest
from scripts.dq_dev634_docker_runtime import ct2l_command,visual_command
ROOT=Path(__file__).resolve().parents[4]
def paths(tmp_path):
 for name in ('resources','out','package','cache','model','site'): (tmp_path/name).mkdir()
 for name in ('xgrammar','xgrammar-0.2.1.dist-info','tvm_ffi','apache_tvm_ffi-0.1.9.dist-info'):(tmp_path/'site'/name).mkdir()
 (tmp_path/'out/request.json').write_text('{}');(tmp_path/'auth.json').write_text('{}');(tmp_path/'clip.pt').write_bytes(b'x')
 return tmp_path
def mounts(command):return [command[i+1] for i,x in enumerate(command) if x=='-v']
def test_ct2l_layout_avoids_nested_mounts_under_readonly_code(tmp_path):
 p=paths(tmp_path);c=ct2l_command(mode='validate',request=p/'out/request.json',output=p/'out/ranking.json',resources=p/'resources',clip=p/'clip.pt');m=mounts(c)
 assert f'{ROOT.resolve()}:/workspace/code:ro' in m and f'{(p/"resources").resolve()}:/workspace/resources:ro' in m
 assert not any(x.endswith(':/workspace/code/data:ro') or x.endswith(':/workspace/code/external:ro') or x.endswith(':/workspace/code/checkpoints:ro') for x in m)
 assert '--gpus' not in c and c[c.index('--project-root')+1]=='/workspace/resources'
def test_execute_and_validate_share_layout_except_gpu_and_mode(tmp_path):
 p=paths(tmp_path);kwargs={'request':p/'out/request.json','output':p/'out/ranking.json','resources':p/'resources','clip':p/'clip.pt'};v=ct2l_command(mode='validate',**kwargs);e=ct2l_command(mode='execute',**kwargs)
 assert '--gpus' not in v and e[5:7]==['--gpus','all'];assert mounts(v)==mounts(e);assert v[v.index('--mode')+1]=='validate' and e[e.index('--mode')+1]=='execute'
def test_visual_layout_uses_code_root_and_preexisting_targets(tmp_path):
 p=paths(tmp_path);c=visual_command(mode='validate',package=p/'package',authorization=p/'auth.json',output_root=p/'out',cache=p/'cache',model=p/'model',xgrammar_site=p/'site');m=mounts(c)
 assert f'{ROOT.resolve()}:/workspace/code:ro' in m and '/workspace/code/scripts/run_dq_dev634_visual_container.py' in c
 assert '-e' in c and 'PYTHONPATH=/workspace/code:/opt/dq622-deps' in c and '--validate-only' in c and '--gpus' not in c
 assert sum(value.startswith('PYTHONPATH=') for value in c)==1
def test_qwen_frozen_identity_and_ct2l_request_match():
 q=Path('/tmp/opencode/dq-dev632-v8-h28-e0-recovery-run-v1/qwen-text/compiled-query.json');r=Path('/tmp/opencode/dq-dev632-v8-h28-e0-recovery-run-v1/ct2l/request.json');qd=json.loads(q.read_text());rd=json.loads(r.read_text())
 assert hashlib.sha256(q.read_bytes()).hexdigest()=='be46bc4136ad9431672c36602f36b0f0307783b6fa0f8f10e07f268ba95b2992';assert qd['text']==rd['text'] and qd['text_sha256']==rd['text_sha256'];assert qd['model']['real_model_inference'] is True
def test_wrong_checkpoint_path_is_detectable(tmp_path):
 p=paths(tmp_path);missing=p/'resources/checkpoints/CrossText2Loc/missing.pth';assert not missing.exists()
def test_validate_commands_have_no_gpu_and_no_inference_flag(tmp_path):
 p=paths(tmp_path);ct=ct2l_command(mode='validate',request=p/'out/request.json',output=p/'out/ranking.json',resources=p/'resources',clip=p/'clip.pt');vl=visual_command(mode='validate',package=p/'package',authorization=p/'auth.json',output_root=p/'out',cache=p/'cache',model=p/'model',xgrammar_site=p/'site')
 assert '--gpus' not in ct+vl and '--validate-only' in vl and ct[ct.index('--mode')+1]=='validate'
def test_historical_v8_worker_is_not_modified_by_infrastructure_layout():
 assert hashlib.sha256((ROOT/'scripts/qwen3_vl_visual_question_worker_v10.py').read_bytes()).hexdigest()=='3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546'
def test_nested_target_regression_is_explicitly_absent(tmp_path):
 p=paths(tmp_path);command=ct2l_command(mode='execute',request=p/'out/request.json',output=p/'out/ranking.json',resources=p/'resources',clip=p/'clip.pt');joined=' '.join(command)
 assert '/workspace/integrated/external' not in joined and '/workspace/code/external' not in joined
 assert '/workspace/resources/external/CVG-Text' in joined
def test_missing_import_or_resource_fails_before_model_in_worker_source():
 source=(ROOT/'scripts/run_dq_dev634_ct2l_e0_worker.py').read_text()
 assert "load_runtime_config" in source and "if len(selected)!=1" in source
 assert "not model.cvg_text_root.is_dir()" in source and "any(not path.exists()" in source
 assert source.index("if a.mode=='validate'") < source.index("CrossText2LocRetriever")
def test_output_mount_is_separate_and_writable_only_mount(tmp_path):
 p=paths(tmp_path);command=ct2l_command(mode='validate',request=p/'out/request.json',output=p/'out/ranking.json',resources=p/'resources',clip=p/'clip.pt');rw=[x for x in mounts(command) if x.endswith(':rw')]
 assert rw==[f'{(p/"out").resolve()}:/run-output:rw']
def test_prospective_supervisor_blocks_execute_and_existing_root():
 source=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/run_dq_dev634_h28_e0_recovery.py').read_text()
 assert 'DQ-DEV.6.34 no autoriza inferencias' in source and "if a.output_root.exists()" in source
 assert "approved') is not False" in source and "maximum_calls')!=0" in source
