import json,subprocess,sys,tempfile
from pathlib import Path
import pytest
from src.tfg_phase0.dialogue_freetext_semantic_runtime import SemanticAttemptLedger,run_lock,supervise_group,validate_operational_authorization
from src.tfg_phase0.dialogue_freetext_semantic_pilot import validate_package

def test_ledger_reservation_duplicate_raw_complete_and_recovery_states():
 with tempfile.TemporaryDirectory() as tmp:
  ledger=SemanticAttemptLedger(Path(tmp),plan_id='p',maximum=2,kind='generation');p=ledger.reserve('a',{'arm':'v1'});assert ledger.state('a')=='reserved'
  with pytest.raises(RuntimeError):ledger.reserve('a',{'arm':'v1'})
  ledger.raw('a','raw',{'duration':1});assert ledger.state('a')=='raw';ledger.complete('a',{'ok':True});assert ledger.state('a')=='completed'
  with pytest.raises(RuntimeError):ledger.raw('a','again',{})
def test_ledger_uncertain_and_failed_never_return_to_pending():
 with tempfile.TemporaryDirectory() as tmp:
  ledger=SemanticAttemptLedger(Path(tmp),plan_id='p',maximum=2,kind='generation');ledger.reserve('a',{});ledger.uncertain('a','crash');assert ledger.state('a')=='uncertain'
  with pytest.raises(RuntimeError):ledger.reserve('a',{})
  ledger.reserve('b',{});ledger.fail('b','generation',RuntimeError('x'));assert ledger.state('b')=='failed'
  with pytest.raises(RuntimeError):ledger.reserve('c',{})
def test_supervisor_records_success_and_timeout():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);ok=supervise_group([sys.executable,'-c','print("ok")'],timeout=5,output=root/'ok',identity={'load':1});assert ok['returncode']==0 and not ok['timed_out']
  slow=supervise_group([sys.executable,'-c','import time;time.sleep(5)'],timeout=1,output=root/'slow',identity={'load':2});assert slow['timed_out'];assert (root/'slow'/'started.json').is_file() and (root/'slow'/'result.json').is_file()
def test_validate_only_creates_no_ledger_or_attempts():
 with tempfile.TemporaryDirectory() as tmp:
  out=Path(tmp)/'validate';subprocess.run([sys.executable,'scripts/run_dialogue_freetext_v2_semantic_pilot.py','--mode','validate-only','--preparation-root','results/generated/dialogue-vpr-freetext-v2-semantic-pilot-preparation-v1','--output',str(out)],check=True);assert not (out/'ledger').exists();report=json.loads((out/'validate_only_report.json').read_text());assert not report['models_executed'] and not report['attempts_reserved']
def test_execute_pending_rejected_before_output_creation():
 with tempfile.TemporaryDirectory() as tmp:
  out=Path(tmp)/'run';model=Path(tmp)/'model';model.mkdir();result=subprocess.run([sys.executable,'scripts/run_dialogue_freetext_v2_semantic_pilot.py','--mode','execute','--preparation-root','results/generated/dialogue-vpr-freetext-v2-semantic-pilot-preparation-v1','--authorization','results/generated/dialogue-vpr-freetext-v2-semantic-pilot-v1/AUTHORIZATION_REQUEST.json','--model-dir',str(model),'--output',str(out)],capture_output=True,text=True);assert result.returncode!=0;assert not out.exists()
def test_execute_without_authorization_is_rejected_before_output_creation():
 with tempfile.TemporaryDirectory() as tmp:
  out=Path(tmp)/'run';model=Path(tmp)/'model';model.mkdir();result=subprocess.run([sys.executable,'scripts/run_dialogue_freetext_v2_semantic_pilot.py','--mode','execute','--preparation-root','results/generated/dialogue-vpr-freetext-v2-semantic-pilot-preparation-v1','--model-dir',str(model),'--output',str(out)],capture_output=True,text=True);assert result.returncode!=0;assert not out.exists()
def test_campaign_lock_prevents_concurrent_writer():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)
  with run_lock(root):
   with pytest.raises(BlockingIOError):
    with run_lock(root):pass
def test_authorization_rejects_absent_approval_consumption_and_modified_hashes():
 base={'status':'OPERATOR_AUTHORIZED','approved':True,'approved_by':'fixture','approved_at_utc':'fixture','blocking_requirements':[],'automatic_retries':0,'authorization_reusable':False,'consumption_record_path':'consume.json','worker_sha256':'a','schedule_sha256':'b'};expected={'worker_sha256':'a','schedule_sha256':'b'}
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);assert validate_operational_authorization(base,expected=expected,root=root)==root/'consume.json'
  (root/'consume.json').write_text('{}')
  with pytest.raises(RuntimeError,match='consumida'):validate_operational_authorization(base,expected=expected,root=root)
  (root/'consume.json').unlink()
  with pytest.raises(RuntimeError,match='incompatible'):validate_operational_authorization({**base,'worker_sha256':'changed'},expected=expected,root=root)
  with pytest.raises(RuntimeError,match='incompatible'):validate_operational_authorization({**base,'schedule_sha256':'changed'},expected=expected,root=root)
  with pytest.raises(RuntimeError,match='pending'):validate_operational_authorization({**base,'approved':False},expected=expected,root=root)
def test_schedule_preserves_synthetic_separation_and_blind_integrity():
 package=validate_package(Path('results/generated/dialogue-vpr-freetext-v2-semantic-pilot-preparation-v1'));synthetic={x['input_id'] for x in package['dataset']['records'] if x['source_kind'].startswith('synthetic')};assert len(synthetic)==2
 scheduled={x['input_id'] for x in package['schedule']['attempts'] if x['source_kind'].startswith('synthetic')};assert scheduled==synthetic
 blind=json.loads(Path('results/generated/dialogue-vpr-freetext-v2-semantic-pilot-v1/blind_review_package.template.json').read_text());serialized=json.dumps(blind);assert 'freetext_v1' not in serialized and 'freetext_v2' not in serialized and all(set(x)=={'opaque_case_id','output_A','output_B','review_status','source_sha256','source_spanish'} for x in blind['cases'])
