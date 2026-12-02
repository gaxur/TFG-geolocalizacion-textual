from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_worker_v9_is_explicit_and_calls_v9_finalizer():
 source=(ROOT/'scripts/qwen3_vl_visual_question_worker_v9.py').read_text();assert 'source.replace' not in source and 'exec(compile' not in source and 'finalize_generated_v9(' in source and "history=context.get('history',[])" in source
def test_finalizer_persists_before_answerability():
 source=(ROOT/'research/dialoguevpr_visual_worker_v9.py').read_text();assert source.index('persist_raw_v8(')<source.index('validate_answerability_v7(')<source.index('materialize_v6(')
def test_launcher_is_validate_only():
 source=(ROOT/'scripts/run_dq_dev619_visual_docker.py').read_text();assert 'solo autoriza validate-only' in source
