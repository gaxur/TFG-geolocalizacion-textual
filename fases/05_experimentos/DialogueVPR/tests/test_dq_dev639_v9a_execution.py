from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def source():return (ROOT/'fases/05_experimentos/DialogueVPR/scripts/run_dq_dev639_v9a_once.py').read_text()
def test_one_vlm_only_budget():
 s=source();assert "'maximum_calls':1" in s and "'maximum_model_loads':1" in s and "'qwen_text_calls':0" in s and "'ct2l_calls':0" in s and "'qwen3_vl_calls':1" in s
def test_no_qwen_or_ct2l_command_paths():
 s=source();assert 'qwen_command' not in s and 'ct2l_command' not in s and 'run_dialogue_freetext_worker' not in s
def test_all_terminal_outcomes_stop_without_retry():
 s=source();assert "{'PUBLISHED_ASK','STOP','ABSTAIN','VALIDATION_REJECTED'}" in s and 'automatic_retries' in s and 'retry' not in s.casefold().replace('automatic_retries','')
def test_run_root_terminal_pre_model_failure_is_preserved():
 import json
 r=Path('/tmp/opencode/dq-dev638-v9a-h28-e0-run-v1');assert r.is_dir() and (r/'attempt.json').is_file() and (r/'supervisor.json').is_file()
 attempt=json.loads((r/'attempt.json').read_text());supervisor=json.loads((r/'supervisor.json').read_text());assert attempt['authorization_consumed'] is True and supervisor['final_outcome']=='TECHNICAL_FAILURE' and supervisor['raw_preserved'] is False and not (r/'worker').exists()
