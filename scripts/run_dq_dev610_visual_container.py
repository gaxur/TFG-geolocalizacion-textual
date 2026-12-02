#!/usr/bin/env python3
"""Supervisor contenedor DQ-DEV.6.10 sobre F511/Triton congelado."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev69_visual_container.py').read_text().replace('DQ_DEV69_CONTAINER_PREFLIGHT_PASS','DQ_DEV610_CONTAINER_PREFLIGHT_PASS').replace("'research.dialoguevpr_visual_worker_v4','research.dialoguevpr_visual_grounding_v3'","'research.dialoguevpr_visual_worker_v5','research.dialoguevpr_visual_materialization_v4'").replace('qwen3_vl_visual_question_worker_v4.py','qwen3_vl_visual_question_worker_v5.py').replace('worker visual V4 ausente','worker visual V5 ausente')
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
