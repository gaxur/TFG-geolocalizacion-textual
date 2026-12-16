import json,subprocess,sys,tempfile
from pathlib import Path
import pytest
from scripts.run_three_variants_three_lengths_successor import expected
from src.tfg_phase0.three_variants_dual_runtime import validate_qwen_environment
ROOT=Path('.');QWEN=Path('/home/dataai/Projects/vllm-docker/.venv/bin/python');CT2L=ROOT/'.venv-cvgtext/bin/python';MODEL=Path('/home/dataai/models/hf/Qwen3-8B-b968826d9c46');SCHEDULE=ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-operational-v1/TASK_SCHEDULE.json'
def test_qwen_static_environment_and_snapshot_pass_without_loading():
 report=validate_qwen_environment(python=QWEN,model_dir=MODEL,requirements=ROOT/'requirements-f52-qwen.txt');assert report['status']=='QWEN_ENVIRONMENT_STATIC_PASS_TOKENIZER_NOT_LOADED';assert report['versions']['transformers']=='5.9.0';assert report['versions']['tokenizers']=='0.22.2';assert not report['tokenizer_loaded'] and not report['model_loaded']
def test_ct2l_environment_is_rejected_as_qwen_runtime():
 with pytest.raises(ValueError,match='versiones Qwen'):validate_qwen_environment(python=CT2L,model_dir=MODEL,requirements=ROOT/'requirements-f52-qwen.txt')
def test_successor_identity_binds_distinct_interpreters_and_predecessor():
 schedule=json.loads(SCHEDULE.read_text());values=expected(SCHEDULE,schedule,QWEN,CT2L);assert values['qwen_python']==str(QWEN.absolute());assert values['ct2l_python']==str(CT2L.absolute());assert values['predecessor_execution_manifest_sha256']=='8585276df76d4d595789cc4fd485837ca1eccdd6a703a59141e4160d77144f01';assert values['automatic_retries']==0
def test_validate_only_rejects_consumed_old_authorization_and_execute_rejects_pending():
 old=ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-authorization-approved-v1.json'
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);pending=root/'pending.json';pending.write_text(json.dumps({'status':'PENDING_OPERATOR_AUTHORIZATION','approved':False}));run=root/'run';base=[sys.executable,'scripts/run_three_variants_three_lengths_successor.py','--schedule',str(SCHEDULE),'--run-root',str(run),'--qwen-python',str(QWEN),'--ct2l-python',str(CT2L),'--model-dir',str(MODEL)]
  prior=subprocess.run([*base,'--mode','validate-only','--authorization',str(old)],capture_output=True,text=True);assert prior.returncode!=0 and not run.exists()
  execute=subprocess.run([*base,'--mode','execute','--authorization',str(pending)],capture_output=True,text=True);assert execute.returncode!=0 and not run.exists()
def test_original_schedule_and_failed_bundle_are_immutable():
 import hashlib
 digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert digest(SCHEDULE)=='65df6d46901a4929dc7c26abd8bdf5aefa50844205b89cd2fc05f6d4e3cafa72';assert digest(ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-execution-v1/manifest.json')=='8585276df76d4d595789cc4fd485837ca1eccdd6a703a59141e4160d77144f01'
