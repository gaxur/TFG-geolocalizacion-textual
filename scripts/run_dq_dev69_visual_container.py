#!/usr/bin/env python3
"""Supervisor contenedor DQ-DEV.6.9 sobre infraestructura validada."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev68_visual_container.py').read_text().replace('DQ_DEV68_CONTAINER_PREFLIGHT_PASS','DQ_DEV69_CONTAINER_PREFLIGHT_PASS').replace("'research.dialoguevpr_visual_worker_v3','research.dialoguevpr_visual_semantic_v2'","'research.dialoguevpr_visual_worker_v4','research.dialoguevpr_visual_grounding_v3'").replace('qwen3_vl_visual_question_worker_v3.py','qwen3_vl_visual_question_worker_v4.py').replace('worker visual V3 ausente','worker visual V4 ausente')
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
