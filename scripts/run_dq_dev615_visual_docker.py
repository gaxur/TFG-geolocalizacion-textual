#!/usr/bin/env python3
"""Launcher validate-only V8; ejecución GPU requiere autorización futura."""
from pathlib import Path
source=Path(__file__).with_name('run_dq_dev613_visual_docker.py').read_text()
for old,new in (('run_dq_dev613_visual_container.py','run_dq_dev615_visual_container.py'),('qwen3_vl_visual_question_worker_v7.py','qwen3_vl_visual_question_worker_v8.py'),('dialoguevpr_visual_worker_v7.py','dialoguevpr_visual_worker_v8.py'),('DQ-DEV.6.13','DQ-DEV.6.15'),('dq-dev613-visual','dq-dev615-visual')):source=source.replace(old,new)
namespace={'__name__':'dq_dev615_launcher_impl','__file__':str(Path(__file__))};exec(compile(source,str(Path(__file__)),'exec'),namespace)
for name in ('CONSUMED','docker_command','validate_identity'):globals()[name]=namespace[name]
def main():
 import sys
 if '--mode' in sys.argv and sys.argv[sys.argv.index('--mode')+1]!='validate':raise SystemExit('DQ-DEV.6.15 solo autoriza validate-only')
 return namespace['main']()
if __name__=='__main__':raise SystemExit(main())
