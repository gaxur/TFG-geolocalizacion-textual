import json,math,subprocess,sys,tempfile
from pathlib import Path
import pytest
from src.tfg_phase0.three_variants_ledger import MatrixLedger
from src.tfg_phase0.three_variants_three_lengths import reject_forbidden,validate_ranking,validate_schedule
from scripts.run_three_variants_three_lengths_matrix import auth_ok
SCHEDULE=Path('/tmp/opencode/TASK_SCHEDULE.json')
def load():
 value=json.loads(SCHEDULE.read_text());validate_schedule(value);return value
def test_schedule_exact_counts_ids_dependencies_and_scope():
 s=load();assert len(s['tasks'])==138;assert s['counts']=={'tasks':138,'baseline':24,'freetext_v1':57,'freetext_v2':57,'terminal_conditions':66,'qwen_new':132,'qwen_cache_reuse':6};assert len({x['task_id'] for x in s['tasks']})==138
 assert [len(x['task_ids']) for x in s['load_groups']]==[24,54,54,138]
 assert all(x['query_id']!='H26' for x in s['tasks'] if x['arm'].startswith('freetext'))
 assert sum(bool(x['dependencies']) for x in s['tasks'])==72
def test_six_cache_hits_are_verified_and_identity_complete():
 s=load();assert [x['classification'] for x in s['cache_audit']]==['VERIFIED_REUSABLE']*6
 for row in s['cache_audit']:assert all(row['checks'].values()) and len(row['raw_output_sha256'])==64
def test_transcripts_are_chronological_and_answers_not_invented():
 s=load();rows=[x for x in s['tasks'] if x['arm']=='freetext_v1' and x['query_id']=='H28' and x['length']=='short'];assert [x['stage'] for x in rows]==['E0','E1','E2'];assert '[TURNO 1 — PREGUNTA]' not in rows[0]['input_text'];assert rows[1]['input_text'].count('RESPUESTA LITERAL')==1;assert rows[2]['input_text'].count('RESPUESTA LITERAL')==2
def test_ledger_atomic_chain_recovery_and_no_retry():
 with tempfile.TemporaryDirectory() as tmp:
  s=load();ledger=MatrixLedger(Path(tmp),schedule=s);ledger.initialize();task=s['tasks'][0]['task_id'];assert ledger.state('qwen',task)=='PLANNED';ledger.transition('qwen',task,'RESERVED',record={});ledger.preserve_raw('qwen',task,raw_output='raw',metadata={});ledger.transition('qwen',task,'COMPLETED',record={'text':'raw'});assert ledger.recover_completed('qwen',task)=={'text':'raw'}
  with pytest.raises(RuntimeError):ledger.transition('qwen',task,'RESERVED',record={})
def test_ledger_failed_and_uncertain_are_terminal():
 with tempfile.TemporaryDirectory() as tmp:
  s=load();ledger=MatrixLedger(Path(tmp),schedule=s);ledger.initialize()
  for task,target in zip([x['task_id'] for x in s['tasks'][:2]],['FAILED','UNCERTAIN']):
   ledger.transition('qwen',task,'RESERVED',record={});ledger.transition('qwen',task,target,record={});assert ledger.state('qwen',task)==target
   with pytest.raises(RuntimeError):ledger.transition('qwen',task,'RESERVED',record={})
def test_raw_survives_uncertain_without_permitting_retry():
 with tempfile.TemporaryDirectory() as tmp:
  s=load();ledger=MatrixLedger(Path(tmp),schedule=s);ledger.initialize();task=s['tasks'][0]['task_id'];ledger.transition('qwen',task,'RESERVED',record={});raw=ledger.preserve_raw('qwen',task,raw_output='generated',metadata={'duration_ms':1});ledger.transition('qwen',task,'UNCERTAIN',record={'reason':'crash after raw'});assert raw['raw_output_sha256'];assert ledger.state('qwen',task)=='UNCERTAIN'
  with pytest.raises(RuntimeError):ledger.transition('qwen',task,'RESERVED',record={})
def ranking():
 rows=[{'rank':i+1,'candidate_id':f'c{i:03d}','latitude':40.0,'longitude':-3.0,'cosine_similarity':1-i/1000} for i in range(253)];return{'gallery_id':'madrid-50m','results':rows}
def test_ranking_integrity_and_universe():
 first=ranking();universe=validate_ranking(first);assert len(universe)==253;second=ranking();second['results'][-1]['candidate_id']='other'
 with pytest.raises(ValueError,match='universo'):validate_ranking(second,universe)
 bad=ranking();bad['results'][2]['cosine_similarity']=2
 with pytest.raises(ValueError,match='scores'):validate_ranking(bad)
def test_gt_signals_are_rejected_but_false_control_allowed():
 reject_forbidden({'ground_truth_used':False,'query_id':'H26'})
 with pytest.raises(ValueError):reject_forbidden({'ground_truth_used':True})
 with pytest.raises(ValueError):reject_forbidden({'reference_latitude':40.0})
def test_workers_validate_only_and_pending_execute_rejection():
 s=load();group=Path('/tmp/opencode/test-three-variants-group.json');group.write_text(json.dumps(s['load_groups'][0]));pending=Path('/tmp/opencode/test-three-variants-pending.json');pending.write_text(json.dumps({'status':'PENDING_OPERATOR_AUTHORIZATION','approved':False}));
 q=subprocess.run([sys.executable,'scripts/run_three_variants_qwen_batch_worker.py','--mode','validate-only','--schedule',str(SCHEDULE),'--group',str(group)],capture_output=True,text=True);assert q.returncode==0 and 'NO_MODEL' in q.stdout
 cgroup=Path('/tmp/opencode/test-three-variants-ct2l-group.json');cgroup.write_text(json.dumps(s['load_groups'][3]));c=subprocess.run([sys.executable,'scripts/run_three_variants_ct2l_batch_worker.py','--mode','validate-only','--schedule',str(SCHEDULE),'--group',str(cgroup)],capture_output=True,text=True);assert c.returncode==0 and 'NO_MODEL' in c.stdout
 with tempfile.TemporaryDirectory() as tmp:
  out=Path(tmp)/'run';run=subprocess.run([sys.executable,'scripts/run_three_variants_three_lengths_matrix.py','--mode','execute','--schedule',str(SCHEDULE),'--authorization',str(pending),'--run-root',str(out)],capture_output=True,text=True);assert run.returncode!=0 and not out.exists()
def test_authorization_binds_schedule_and_all_operational_code():
 s=load();root=Path('.');from src.tfg_phase0.three_variants_three_lengths import sha_file
 auth={'authorization_id':'atlas-three-variants-three-lengths-01','experiment_id':s['plan_id'],'schedule_sha256':sha_file(SCHEDULE),'maximum_new_qwen_calls':132,'maximum_ct2l_calls':138,'maximum_model_loads':4,'automatic_retries':0,'authorization_reusable':False,'qwen_worker_sha256':sha_file(root/'scripts/run_three_variants_qwen_batch_worker.py'),'ct2l_worker_sha256':sha_file(root/'scripts/run_three_variants_ct2l_batch_worker.py'),'execution_runner_sha256':sha_file(root/'scripts/run_three_variants_three_lengths_matrix.py'),'runtime_core_sha256':sha_file(root/'src/tfg_phase0/three_variants_three_lengths.py'),'ledger_sha256':sha_file(root/'src/tfg_phase0/three_variants_ledger.py'),'resource_runtime_sha256':sha_file(root/'src/tfg_phase0/dialogue_freetext_semantic_runtime.py'),'status':'OPERATOR_AUTHORIZED','approved':True,'blocking_requirements':[]};assert auth_ok(auth,SCHEDULE,s);assert not auth_ok({**auth,'qwen_worker_sha256':'0'*64},SCHEDULE,s);assert not auth_ok({**auth,'schedule_sha256':'0'*64},SCHEDULE,s)
