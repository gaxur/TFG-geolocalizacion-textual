#!/usr/bin/env python3
"""Supervisor contenedor DQ-DEV.6.8; reutiliza gates 6.7 y delega a worker V3."""
from __future__ import annotations
import runpy
from pathlib import Path

SOURCE=Path(__file__).with_name('run_dq_dev67_visual_container.py')
text=SOURCE.read_text().replace('DQ_DEV67_CONTAINER_PREFLIGHT_PASS','DQ_DEV68_CONTAINER_PREFLIGHT_PASS').replace("'research.dialoguevpr_visual_worker_v2'","'research.dialoguevpr_visual_worker_v3','research.dialoguevpr_visual_semantic_v2'").replace('qwen3_vl_visual_question_worker_v2.py','qwen3_vl_visual_question_worker_v3.py').replace('worker visual V2 ausente','worker visual V3 ausente')
code=compile(text,str(Path(__file__)),'exec');exec(code,{'__name__':'__main__','__file__':str(Path(__file__))})
