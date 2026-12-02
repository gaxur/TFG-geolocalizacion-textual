#!/usr/bin/env python3
"""Validate-only F511 para worker explícito V8."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev613_visual_container.py').read_text().replace('DQ_DEV613_CONTAINER_PREFLIGHT_PASS','DQ_DEV615_CONTAINER_PREFLIGHT_PASS').replace("'research.dialoguevpr_visual_worker_v7','research.dialoguevpr_visual_contract_v6'","'research.dialoguevpr_visual_worker_v8','research.dialoguevpr_visual_contract_v6'").replace('qwen3_vl_visual_question_worker_v7.py','qwen3_vl_visual_question_worker_v8.py').replace('worker visual V7 ausente','worker visual V8 ausente')
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
