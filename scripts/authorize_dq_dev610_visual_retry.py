#!/usr/bin/env python3
"""Autoriza una llamada DQ-DEV.6.10 ligada a materialización directa V3."""
from pathlib import Path
source=Path(__file__).with_name('authorize_dq_dev69_visual_retry.py').read_text()
for old,new in (('dq-dev69','dq-dev610'),('DQ-DEV.6.9','DQ-DEV.6.10'),('DQ_DEV69','DQ_DEV610'),("'grounding_policy_sha256'","'materialization_policy_sha256'")):source=source.replace(old,new)
source=source.replace("'89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89']","'89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89','879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d']")
source=source.replace("request['prompt_version']=='dialoguevpr-qwen3-vl-visual-question-v3'","request['prompt_version']=='dialoguevpr-qwen3-vl-visual-question-v4'")
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
