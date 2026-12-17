import json
from pathlib import Path
from scripts.dq_dev638_visual_runtime import command
ROOT=Path(__file__).resolve().parents[4];SOURCE=Path('/tmp/opencode/dq-dev637-v9a-readiness-v2')
def fixture(tmp_path):
 for x in ('package','out','cache','model','site'): (tmp_path/x).mkdir()
 for x in ('xgrammar','xgrammar-0.2.1.dist-info','tvm_ffi','apache_tvm_ffi-0.1.9.dist-info'):(tmp_path/'site'/x).mkdir()
 (tmp_path/'auth.json').write_text('{}');return tmp_path
def mounts(c):return [c[i+1] for i,x in enumerate(c) if x=='-v']
def test_validate_execute_share_mounts_and_single_pythonpath(tmp_path):
 p=fixture(tmp_path);kw={'package':p/'package','authorization':p/'auth.json','output_root':p/'out','cache':p/'cache','model':p/'model','xgrammar_site':p/'site'};v=command(mode='validate',**kw);e=command(mode='execute',**kw);assert '--gpus' not in v and e[5:7]==['--gpus','all'];assert mounts(v)==mounts(e);assert '--validate-only' in v and '--validate-only' not in e;assert sum(x.startswith('PYTHONPATH=') for x in v)==1
def test_command_security_and_identity(tmp_path):
 p=fixture(tmp_path);c=command(mode='validate',package=p/'package',authorization=p/'auth.json',output_root=p/'out',cache=p/'cache',model=p/'model',xgrammar_site=p/'site');assert c[:5]==['docker','run','--rm','--user','1000:1000'];assert '--network' in c and c[c.index('--network')+1]=='none' and '--read-only' in c and '--cap-drop' in c;assert '/workspace/code/scripts/run_dq_dev638_visual_container.py' in c
def test_v9a_source_selection_invariants():
 s=json.loads((SOURCE/'adaptive-selection.json').read_text());assert s['selected_window']==50 and len(s['selected'])==4 and len({x['candidate_id'] for x in s['selected']})==len({x['image_sha256'] for x in s['selected']})==len({x['sequence_id'] for x in s['selected']})==4;assert all(x['rank']<=50 and x['review_status']=='accept' and x['geometry_compatibility'] in {'supported','limited'} for x in s['selected'])
def test_prompt_has_description_once():
 r=json.loads((SOURCE/'validate-package/request.json').read_text());c=json.loads((SOURCE/'validate-package/context.json').read_text());assert r['prompt'].count(c['description_original'])==1
def test_supervisor_blocks_execute_and_has_no_qwen_ct2l():
 s=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/run_dq_dev638_v9a_once.py').read_text();assert 'DQ-DEV.6.38 no autoriza inferencias' in s and 'qwen' not in s.casefold().replace('v9a','') and 'ct2l' not in s.casefold()
def test_v8_v10_unchanged():
 import hashlib
 assert hashlib.sha256((ROOT/'research/dialoguevpr_visual_grounding_v8.py').read_bytes()).hexdigest()=='3b259666eb183763b2561290150c566c4607511a0eb128202ed6d024223e4a73';assert hashlib.sha256((ROOT/'scripts/qwen3_vl_visual_question_worker_v10.py').read_bytes()).hexdigest()=='3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546'
