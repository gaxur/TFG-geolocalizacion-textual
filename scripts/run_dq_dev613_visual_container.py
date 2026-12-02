#!/usr/bin/env python3
"""Validate-only Docker V6; misma frontera F511/Triton, sin inferencia."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev611_visual_container.py').read_text().replace('DQ_DEV611_CONTAINER_PREFLIGHT_PASS','DQ_DEV613_CONTAINER_PREFLIGHT_PASS').replace("'research.dialoguevpr_visual_worker_v6','research.dialoguevpr_visual_comparative_v5'","'research.dialoguevpr_visual_worker_v7','research.dialoguevpr_visual_contract_v6'").replace('qwen3_vl_visual_question_worker_v6.py','qwen3_vl_visual_question_worker_v7.py').replace('worker visual V6 ausente','worker visual V7 ausente')
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
