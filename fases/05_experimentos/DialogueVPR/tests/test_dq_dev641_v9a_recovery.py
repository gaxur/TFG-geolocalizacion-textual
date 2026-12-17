import ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def supervisor():return (ROOT/'scripts/run_dq_dev641_v9a_once.py').read_text()
def authorizer():return (ROOT/'fases/05_experimentos/DialogueVPR/scripts/authorize_dq_dev641_v9a.py').read_text()
def test_supervisor_has_one_vlm_and_no_qwen_ct2l():
 s=supervisor();assert "'qwen_text_calls':0" in s and "'ct2l_calls':0" in s and "'qwen3_vl_calls':1" in s;assert 'qwen_command' not in s and 'ct2l_command' not in s
def test_shared_gate_precedes_attempt_and_subprocess():
 s=supervisor();assert s.index('validate_authorization_v9a(')<s.index("atomic(a.output_root/'attempt.json'")<s.index('rc,out,err,duration,snaps=run(cmd)')
def test_authorizer_derives_profile_request_hashes():
 s=authorizer();assert "'profile_sha256':sha(profile)" in s and "'request_sha256':sha(request)" in s and 'authorization_id(auth)' in s
def test_fixture_is_not_operational_authority():assert "'authorization_source':'cpu_seam_fixture_not_execution_authority'" in authorizer()
def test_all_outcomes_terminal_without_retry():
 s=supervisor();assert "{'PUBLISHED_ASK','STOP','ABSTAIN','VALIDATION_REJECTED'}" in s and 'automatic_retries' in s and 'retry' not in s.casefold().replace('automatic_retries','')
def test_previous_consumed_authorization_not_reused():assert 'a64ec0a920b8f2b36619d43a7d07770a0f818ebf6f2ff48d2cd75d4e8e3792be' in authorizer()

def test_consumed_output_is_rejected_before_authorization():
    tree = ast.parse(supervisor())
    validate, = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "validate"]
    guard, = [node for node in validate.body if isinstance(node, ast.If) and "iterdir" in ast.unparse(node.test)]
    assert ast.unparse(guard.test) == "list(a.output_root.iterdir()) or (a.output_root / 'attempt.json').exists()"
    assert isinstance(guard.body[0], ast.Raise) and "consumido" in ast.unparse(guard.body[0])
    assert guard.lineno < next(node.lineno for node in ast.walk(validate)
                              if isinstance(node, ast.Call) and ast.unparse(node.func) == "validate_authorization_v9a")
