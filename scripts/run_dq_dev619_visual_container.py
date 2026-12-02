#!/usr/bin/env python3
"""Validate-only F511 para Worker V9 y answerability V7."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev615_visual_container.py').read_text().replace('DQ_DEV615_CONTAINER_PREFLIGHT_PASS','DQ_DEV619_CONTAINER_PREFLIGHT_PASS').replace("'research.dialoguevpr_visual_worker_v8','research.dialoguevpr_visual_contract_v6'","'research.dialoguevpr_visual_worker_v9','research.dialoguevpr_visual_contract_v6','research.dialoguevpr_visual_answerability_v7'").replace('qwen3_vl_visual_question_worker_v8.py','qwen3_vl_visual_question_worker_v9.py').replace('worker visual V8 ausente','worker visual V9 ausente')
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
