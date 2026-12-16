import copy,hashlib,json,stat,subprocess
from pathlib import Path
import pytest
from research.dialogue_transition_runner_dqdev2 import AuthorizedCall,DialogueTransitionError
from importlib import import_module

qwen_compile_supervisor_v1 = import_module("fases.04_integracion_ia.Qwen.research.qwen_compile_supervisor_v1")
run_once = qwen_compile_supervisor_v1.run_once
run_dq_dev61_qwen_adapter = import_module("fases.05_experimentos.DialogueVPR.scripts.run_dq_dev61_qwen_adapter")
MANIFEST = run_dq_dev61_qwen_adapter.MANIFEST
MODEL_ID = run_dq_dev61_qwen_adapter.MODEL_ID
REV = run_dq_dev61_qwen_adapter.REV
historical_artifact_id = run_dq_dev61_qwen_adapter.historical_artifact_id
project_compiled_call = run_dq_dev61_qwen_adapter.project_compiled_call
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
ROOT=Path('/tmp/opencode/dq-dev61-h27-qwen-v1');DRY=Path('/tmp/opencode/dq-dev61-h27-qwen-dry-run-v1')
def call():return AuthorizedCall('call-1','transition','compile_en','A3','H27',0,'8e1a474dee0a6cb48af934f6eea5554d0e5abfffe5ef0b4764fcbc2f0c1e37ba','w'*64,MODEL_ID,REV,MANIFEST)
def source():return json.loads((ROOT/'spanish-source.json').read_text())
def raw():
 s=source();text='I am on an urban street beside buildings and a pedestrian crossing.';compiled={'query_id':'H27-E0','round_index':0,'variant':'en_cartographic','text':text,'language':'en','text_sha256':hashlib.sha256(text.encode()).hexdigest(),'source_spanish_sha256':s['spanish_text_sha256'],'transformer':{'transformer':{'model_id':MODEL_ID,'revision':REV,'artifact_manifest_sha256':MANIFEST,'real_model_inference':True}},'validation':{'structurally_valid':True}}
 doc={'schema_version':'1.0','contract_version':'dialogue-development-compiled-query-v1','artifact_id':'','status':'compiled_qwen_worker_complete','query_id':'H27','round':0,'spanish_source':s,'compiled_query':compiled,'provenance':{'worker_sha256':'w'*64,'container_image_id':'image','model_loads':1,'model_calls':1,'automatic_retries':0,'network_used':False,'ground_truth_used':False,'references_used':False,'vlm_used':False}};doc['artifact_id']=historical_artifact_id(doc);return doc
def test_plan_request_source_and_generation_contract():
 p=json.loads((ROOT/'plan.json').read_text());r=json.loads((ROOT/'authorization-qwen.request.json').read_text());s=source();m=json.loads((ROOT/'manifest.json').read_text())
 assert p['mode']=='paired' and p['calls'][0]['stage']=='compile_en' and p['calls'][0]['arm']=='A3' and p['target_round']==0 and s['available_turns']==[] and s['spanish_text_sha256']==p['calls'][0]['input_sha256']
 assert p['generation']=={'task':'translate_en_cartographic','prompt_version':'f52-text-transform-v1','max_new_tokens':256,'seed':0,'do_sample':False,'temperature':0.0,'enable_thinking':False,'maximum_calls':1,'automatic_retries':0}
 assert p['model']['model_id']==MODEL_ID and p['model']['revision']==REV and p['model']['manifest_sha256']==MANIFEST and r['status']=='PENDING_OPERATOR_AUTHORIZATION' and r['approved'] is False and r['ct2l_authorized'] is False and m['qwen_inferences']==m['ct2l_inferences']==0
 assert p['target_round']==0 and p['restrictions']['r3_e3'] is False and p['restrictions']['ct2l_automatic'] is False and all(x['stage']!='retrieve_en' for x in p['calls'])
def test_projection_is_flat_compiler_port_shape_and_public(tmp_path):
 p=project_compiled_call(raw=raw(),call=call(),source=source(),worker_sha='w'*64,raw_sha256='a'*64);assert p['contract_version']=='dq-dev61-compiled-query-call-v1' and p['query_id']=='H27-E0' and p['text'] and p['variant']=='en_cartographic' and p['language']=='en' and p['source_spanish_sha256']==source()['spanish_text_sha256'] and 'compiled_query' not in p
 path=tmp_path/'call.json';finalize_public_json_atomic(output_path=path,document=p);assert stat.S_IMODE(path.stat().st_mode)==0o644 and json.loads(path.read_text())==p
def test_invalid_identity_provenance_gt_and_round_rejected():
 for mutate in ('model','gt','round','variant','hash','artifact'):
  d=raw()
  if mutate=='model':d['compiled_query']['transformer']['transformer']['revision']='bad'
  if mutate=='gt':d['provenance']['ground_truth_used']=True
  if mutate=='round':d['round']=3
  if mutate=='variant':d['compiled_query']['variant']='other'
  if mutate=='hash':d['compiled_query']['text_sha256']='0'*64
  if mutate=='artifact':d['artifact_id']='bad'
  if mutate!='artifact':d['artifact_id']=historical_artifact_id(d)
  with pytest.raises(DialogueTransitionError):project_compiled_call(raw=d,call=call(),source=source(),worker_sha='w'*64,raw_sha256='a'*64)
def test_supervisor_success_failure_and_idempotency(tmp_path):
 request=tmp_path/'request.json';request.write_text('{}');raw_path=tmp_path/'compiled-query.json';raw_path.write_text('{}');attempt={'attempt_id':'a','call_id':'c','authorization_sha256':'a'*64,'request_sha256':hashlib.sha256(request.read_bytes()).hexdigest()};ok=lambda *a,**k:subprocess.CompletedProcess(a[0],0,'ok','');first=run_once(root=tmp_path,attempt=attempt,command=['worker'],raw_path=raw_path,executor=ok);second=run_once(root=tmp_path,attempt=attempt,command=['never'],raw_path=raw_path,executor=lambda *a,**k:(_ for _ in()).throw(RuntimeError()));assert first==second and first['status']=='WORKER_COMPLETED'
def test_dry_run_is_cpu_only_no_ct2l():
 d=json.loads((DRY/'dry-run.json').read_text());assert d['status']=='DRY_RUN_PASS' and d['authorization_consumed'] is False and d['subprocess_started'] is False and d['models_loaded'] is False and d['torch_imported'] is False and d['cuda_initialized'] is False and d['ct2l_started'] is False and not (ROOT/'run').exists()
