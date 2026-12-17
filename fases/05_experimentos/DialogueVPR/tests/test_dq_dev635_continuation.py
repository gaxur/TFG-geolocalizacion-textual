import importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def source():return (ROOT/'fases/05_experimentos/DialogueVPR/scripts/run_dq_dev635_h28_e0_continuation.py').read_text()
def test_no_qwen_command_or_model_path():
 s=source();assert 'base.qwen_command' not in s and 'run_dialogue_freetext_worker.py' not in s and '--qwen-model' not in s and "'qwen_command_present':False" in s
def test_budget_is_ct2l_one_vlm_one_only():
 s=source();assert "'maximum_calls':2" in s and "'maximum_model_loads':2" in s and "'qwen_text_calls':0" in s and "'ct2l_calls':1" in s and "'qwen3_vl_calls':1" in s
def test_ct2l_failure_returns_before_visual_materialization():
 s=source();failure=s.index("if rc!=0 or not ranking_path.is_file()")
 builder=s.index('VisualContextBuilderV8(');visual=s.index("visual=visual_command")
 assert failure<builder<visual
def test_qwen_reuse_is_persisted_before_attempt():
 s=source();reuse=s.index("atomic(a.output_root/'qwen-reuse-lineage.json'");attempt=s.index("atomic(a.output_root/'attempt.json'");assert reuse<attempt
def test_no_retry_fallback_human_or_e1():
 s=source();assert "'automatic_retries':0" in s and "'human_answers':0" in s and "'e1_executed':False" in s and "'fallback_permitted':False" in s and 'fallback_executed' not in s
def test_output_root_terminal_state_preserves_ranking_and_rejected_raw():
 root=Path('/tmp/opencode/dq-dev635-v8-h28-e0-continuation-run-v1');assert root.is_dir() and (root/'attempt.json').is_file()
 attempt=__import__('json').loads((root/'attempt.json').read_text());assert attempt['authorization_consumed'] is True and attempt['authorization_sha256']=='0b50c34e585809ba7af6ed6245c924abc606d9fd9b7739b0608051b7ec62b032'
 ranking=__import__('json').loads((root/'ct2l/ranking.json').read_text());assert len(ranking['results'])==253
 assert (root/'visual/worker/raw-output.json').is_file() and (root/'visual/worker/failure.json').is_file() and not (root/'visual/worker/commit.json').exists()
