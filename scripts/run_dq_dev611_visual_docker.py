#!/usr/bin/env python3
"""Launcher DQ-DEV.6.11 derivado de infraestructura DQ-DEV.6.10."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev610_visual_docker.py').read_text()
for old,new in (('run_dq_dev610_visual_container.py','run_dq_dev611_visual_container.py'),('qwen3_vl_visual_question_worker_v5.py','qwen3_vl_visual_question_worker_v6.py'),('dialoguevpr_visual_worker_v5.py','dialoguevpr_visual_worker_v6.py'),('dialoguevpr_visual_materialization_v4.py','dialoguevpr_visual_comparative_v5.py'),('MATERIALIZATION=','COMPARATIVE='),('sha(MATERIALIZATION)','sha(COMPARATIVE)'),("'materialization_policy_sha256'","'comparative_policy_sha256'"),('dq-dev610-visual-pilot-authorization-v1','dq-dev611-visual-pilot-authorization-v1'),('DQ-DEV.6.10','DQ-DEV.6.11'),('dq-dev610-visual-attempt-v1','dq-dev611-visual-attempt-v1'),('dq-dev610-visual-docker-supervisor-v1','dq-dev611-visual-docker-supervisor-v1')):source=source.replace(old,new)
source=source.replace("'89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89','879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d'}","'89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89','879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d','6b227ad95e0f1c88d2e12ce1ae6ef88dc54e2b15ef7d59c511aae2d4629c77e2'}")
namespace={'__name__':'dq_dev611_launcher_impl','__file__':str(Path(__file__))};exec(compile(source,str(Path(__file__)),'exec'),namespace)
for name in ('CONSUMED','docker_command','validate_identity','main'):globals()[name]=namespace[name]
if __name__=='__main__':raise SystemExit(namespace['main']())
