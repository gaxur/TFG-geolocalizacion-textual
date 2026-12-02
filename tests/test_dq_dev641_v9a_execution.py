from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def source():return (ROOT/'scripts/run_dq_dev641_v9a_once.py').read_text()
def test_single_vlm_budget_and_no_other_models():
 s=source();assert "'qwen_text_calls':0" in s and "'ct2l_calls':0" in s and "'qwen3_vl_calls':1" in s and 'qwen_command' not in s and 'ct2l_command' not in s
def test_shared_validator_before_attempt_and_subprocess():
 s=source();assert s.index('validate_authorization_v9a(')<s.index("atomic(a.output_root/'attempt.json'")<s.index('rc,out,err,duration,snaps=run(cmd)')
def test_all_outcomes_terminal_and_no_retry():
 s=source();assert "{'PUBLISHED_ASK','STOP','ABSTAIN','VALIDATION_REJECTED'}" in s and 'automatic_retries' in s and 'retry' not in s.casefold().replace('automatic_retries','')
def test_future_root_currently_empty():
 root=Path('/tmp/opencode/dq-dev640-v9a-h28-e0-recovery-run-v4');assert root.is_dir() and not list(root.iterdir()) and not (root/'attempt.json').exists()
