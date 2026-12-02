#!/usr/bin/env python3
"""Launcher V6 preparado solo para validate-only; ejecución no autorizada."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev611_visual_docker.py').read_text()
for old,new in (('run_dq_dev611_visual_container.py','run_dq_dev613_visual_container.py'),('qwen3_vl_visual_question_worker_v6.py','qwen3_vl_visual_question_worker_v7.py'),('dialoguevpr_visual_worker_v6.py','dialoguevpr_visual_worker_v7.py'),('dialoguevpr_visual_comparative_v5.py','dialoguevpr_visual_contract_v6.py'),('COMPARATIVE=','CONTRACT_POLICY='),('sha(COMPARATIVE)','sha(CONTRACT_POLICY)'),("'comparative_policy_sha256'","'contract_policy_sha256'"),('dq-dev611-visual-pilot-authorization-v1','dq-dev613-visual-pilot-authorization-v1'),('DQ-DEV.6.11','DQ-DEV.6.13'),('dq-dev611-visual-attempt-v1','dq-dev613-visual-attempt-v1'),('dq-dev611-visual-docker-supervisor-v1','dq-dev613-visual-docker-supervisor-v1')):source=source.replace(old,new)
source=source.replace("'89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89','879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d','6b227ad95e0f1c88d2e12ce1ae6ef88dc54e2b15ef7d59c511aae2d4629c77e2'}","'89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89','879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d','6b227ad95e0f1c88d2e12ce1ae6ef88dc54e2b15ef7d59c511aae2d4629c77e2','655574a350966921b151e998f21d706ac55a86e14dfe3306082716ab237f3d34'}")
namespace={'__name__':'dq_dev613_launcher_impl','__file__':str(Path(__file__))};exec(compile(source,str(Path(__file__)),'exec'),namespace)
for name in ('CONSUMED','docker_command','validate_identity'):globals()[name]=namespace[name]
def main():
 import sys
 if '--mode' in sys.argv and sys.argv[sys.argv.index('--mode')+1]!='validate':raise SystemExit('DQ-DEV.6.13 solo autoriza validate-only')
 return namespace['main']()
if __name__=='__main__':raise SystemExit(main())
