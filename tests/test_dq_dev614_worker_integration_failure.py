from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def test_frozen_worker_v7_replacement_targets_absent_text_in_wrapper_v6():
 v7=(ROOT/'scripts/qwen3_vl_visual_question_worker_v7.py').read_text();v6=(ROOT/'scripts/qwen3_vl_visual_question_worker_v6.py').read_text();base=(ROOT/'scripts/qwen3_vl_visual_question_worker_v3.py').read_text();assert "replace('schema=schema,context=context,aliases=aliases'" in v7;assert 'schema=schema,context=context,aliases=aliases' not in v6;assert 'schema=schema,context=context,aliases=aliases' in base
def test_support_v7_requires_history_not_context():
 source=(ROOT/'research/dialoguevpr_visual_worker_v7.py').read_text();assert 'schema:Mapping[str,Any],history,aliases:' in source and 'context:' not in source
