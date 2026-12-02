#!/usr/bin/env python3
"""Launcher DQ-DEV.6.9 derivado de la frontera DQ-DEV.6.8 validada."""
from pathlib import Path

source=Path(__file__).with_name('run_dq_dev68_visual_docker.py').read_text()
replacements=(
 ('run_dq_dev68_visual_container.py','run_dq_dev69_visual_container.py'),
 ('qwen3_vl_visual_question_worker_v3.py','qwen3_vl_visual_question_worker_v4.py'),
 ('dialoguevpr_visual_worker_v3.py','dialoguevpr_visual_worker_v4.py'),
 ('dialoguevpr_visual_semantic_v2.py','dialoguevpr_visual_grounding_v3.py'),
 ('SEMANTIC=','GROUNDING='),('sha(SEMANTIC)','sha(GROUNDING)'),
 ("'semantic_policy_sha256'","'grounding_policy_sha256'"),
 ('dq-dev68-visual-pilot-authorization-v1','dq-dev69-visual-pilot-authorization-v1'),
 ('DQ-DEV.6.8','DQ-DEV.6.9'),('dq-dev68-visual-attempt-v1','dq-dev69-visual-attempt-v1'),
 ('dq-dev68-visual-docker-supervisor-v1','dq-dev69-visual-docker-supervisor-v1'),
)
for old,new in replacements:source=source.replace(old,new)
source=source.replace("'3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61'}","'3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61','89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89'}")
namespace={'__name__':'dq_dev69_launcher_impl','__file__':str(Path(__file__))}
exec(compile(source,str(Path(__file__)),'exec'),namespace)
for name in ('CONSUMED','docker_command','validate_identity','main'):
 globals()[name]=namespace[name]
if __name__=='__main__':raise SystemExit(namespace['main']())
