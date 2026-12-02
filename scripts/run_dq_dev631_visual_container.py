#!/usr/bin/env python3
"""Entrypoint explícito H28/E0 que ejecuta V10 y publica permisos host."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

WORKER = Path("/workspace/integrated/scripts/qwen3_vl_visual_question_worker_v10.py")
OUTPUT = Path("/run-output/worker")


def publish_permissions() -> None:
    if not OUTPUT.is_dir():
        return
    OUTPUT.chmod(0o755)
    for path in OUTPUT.glob("*.json"):
        if path.is_file() and not path.is_symlink():
            path.chmod(0o644)


def main() -> int:
    sys.argv = [str(WORKER), *sys.argv[1:]]
    try:
        runpy.run_path(str(WORKER), run_name="__main__")
    except SystemExit as error:
        if error.code not in (None, 0):
            raise
    finally:
        publish_permissions()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
