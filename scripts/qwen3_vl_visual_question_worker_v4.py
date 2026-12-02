#!/usr/bin/env python3
"""Worker visual V4 para contrato de grounding anidado V3."""
from __future__ import annotations
from pathlib import Path

source=Path(__file__).with_name('qwen3_vl_visual_question_worker_v3.py').read_text()
source=source.replace('from research.dialoguevpr_visual_worker_v3 import process_raw_output_v3','from research.dialoguevpr_visual_worker_v4 import process_raw_output_v4')
source=source.replace("'dialoguevpr-qwen3-vl-visual-profile-v3'","'dialoguevpr-qwen3-vl-visual-profile-v4'")
source=source.replace("'worker_support_sha256':ROOT/'research/dialoguevpr_visual_worker_v3.py'","'worker_support_sha256':ROOT/'research/dialoguevpr_visual_worker_v4.py'")
source=source.replace("'semantic_policy_sha256':ROOT/'research/dialoguevpr_visual_semantic_v2.py'","'grounding_policy_sha256':ROOT/'research/dialoguevpr_visual_grounding_v3.py'")
source=source.replace("request.get('prompt_version')!='dialoguevpr-qwen3-vl-visual-question-v2'","request.get('prompt_version')!='dialoguevpr-qwen3-vl-visual-question-v3'")
source=source.replace('process_raw_output_v3(','process_raw_output_v4(')
source=source.replace("'dialoguevpr-qwen3-vl-visual-worker-response-v3'","'dialoguevpr-qwen3-vl-visual-worker-response-v4'")
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
