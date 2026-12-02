#!/usr/bin/env python3
"""Supervisor contenedor DQ-DEV.6.11 sobre F511/Triton congelado."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev610_visual_container.py').read_text().replace('DQ_DEV610_CONTAINER_PREFLIGHT_PASS','DQ_DEV611_CONTAINER_PREFLIGHT_PASS').replace("'research.dialoguevpr_visual_worker_v5','research.dialoguevpr_visual_materialization_v4'","'research.dialoguevpr_visual_worker_v6','research.dialoguevpr_visual_comparative_v5'").replace('qwen3_vl_visual_question_worker_v5.py','qwen3_vl_visual_question_worker_v6.py').replace('worker visual V5 ausente','worker visual V6 ausente')
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
