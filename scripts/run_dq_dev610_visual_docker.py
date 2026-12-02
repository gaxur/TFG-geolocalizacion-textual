#!/usr/bin/env python3
"""Launcher DQ-DEV.6.10 derivado de infraestructura DQ-DEV.6.9."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev69_visual_docker.py').read_text()
for old,new in (('run_dq_dev69_visual_container.py','run_dq_dev610_visual_container.py'),('qwen3_vl_visual_question_worker_v4.py','qwen3_vl_visual_question_worker_v5.py'),('dialoguevpr_visual_worker_v4.py','dialoguevpr_visual_worker_v5.py'),('dialoguevpr_visual_grounding_v3.py','dialoguevpr_visual_materialization_v4.py'),('GROUNDING=','MATERIALIZATION='),('sha(GROUNDING)','sha(MATERIALIZATION)'),("'grounding_policy_sha256'","'materialization_policy_sha256'"),('dq-dev69-visual-pilot-authorization-v1','dq-dev610-visual-pilot-authorization-v1'),('DQ-DEV.6.9','DQ-DEV.6.10'),('dq-dev69-visual-attempt-v1','dq-dev610-visual-attempt-v1'),('dq-dev69-visual-docker-supervisor-v1','dq-dev610-visual-docker-supervisor-v1')):source=source.replace(old,new)
source=source.replace("'3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61','89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89'}","'3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61','89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89','879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d'}")
namespace={'__name__':'dq_dev610_launcher_impl','__file__':str(Path(__file__))};exec(compile(source,str(Path(__file__)),'exec'),namespace)
for name in ('CONSUMED','docker_command','validate_identity','main'):globals()[name]=namespace[name]
if __name__=='__main__':raise SystemExit(namespace['main']())
