#!/usr/bin/env python3
"""Entrypoint explícito V11 bajo /workspace/code con permisos host limitados."""
from __future__ import annotations
import runpy,sys
from pathlib import Path
WORKER=Path('/workspace/code/scripts/qwen3_vl_visual_question_worker_v11.py');OUTPUT=Path('/run-output/worker')
def publish_permissions():
 if OUTPUT.is_dir():
  OUTPUT.chmod(0o750)
  for path in OUTPUT.glob('*.json'):
   if path.is_file() and not path.is_symlink():path.chmod(0o640)
def main():
 sys.argv=[str(WORKER),*sys.argv[1:]]
 try:runpy.run_path(str(WORKER),run_name='__main__')
 except SystemExit as error:
  if error.code not in (None,0):raise
 finally:publish_permissions()
 return 0
if __name__=='__main__':raise SystemExit(main())
