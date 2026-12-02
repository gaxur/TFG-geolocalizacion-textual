#!/usr/bin/env python3
"""Autoriza una llamada DQ-DEV.6.9 ligada al contrato grounding V3."""
from pathlib import Path
source=Path(__file__).with_name('authorize_dq_dev68_visual_retry.py').read_text()
for old,new in (('dq-dev68','dq-dev69'),('DQ-DEV.6.8','DQ-DEV.6.9'),('DQ_DEV68','DQ_DEV69'),("'semantic_policy_sha256'","'grounding_policy_sha256'"),('semantic policy      v2','grounding contract   v3')):source=source.replace(old,new)
source=source.replace("'3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61']","'3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61','89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89']")
source=source.replace("request['prompt_version']=='dialoguevpr-qwen3-vl-visual-question-v2'","request['prompt_version']=='dialoguevpr-qwen3-vl-visual-question-v3'")
source=source.replace("'\"semantic_policy\": \"v2\"' in out","'\"maximum_new_tokens\": 512' in out")
exec(compile(source,str(Path(__file__)),'exec'),{'__name__':'__main__','__file__':str(Path(__file__))})
