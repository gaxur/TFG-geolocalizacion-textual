#!/usr/bin/env python3
"""Autoriza una llamada final H26 DQ-DEV.6.11 comparativa V5."""
from pathlib import Path
source=Path(__file__).with_name('authorize_dq_dev610_visual_retry.py').read_text()
for old,new in (('dq-dev610','dq-dev611'),('DQ-DEV.6.10','DQ-DEV.6.11'),('DQ_DEV610','DQ_DEV611'),("'materialization_policy_sha256'","'comparative_policy_sha256'")):source=source.replace(old,new)
source=source.replace("'879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d']","'879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d','6b227ad95e0f1c88d2e12ce1ae6ef88dc54e2b15ef7d59c511aae2d4629c77e2']")
source=source.replace("request['prompt_version']=='dialoguevpr-qwen3-vl-visual-question-v4'","request['prompt_version']=='dialoguevpr-qwen3-vl-visual-question-v5'")
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
