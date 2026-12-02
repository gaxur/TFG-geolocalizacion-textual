#!/usr/bin/env python3
"""Ejecuta el gate DQ-DEV.6.22 y una única llamada Worker V9 aprobada."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path("/workspace/integrated")
GATE = ROOT / "scripts/run_dq_dev622_visual_container.py"
WORKER = ROOT / "scripts/qwen3_vl_visual_question_worker_v9.py"


def publish_permissions() -> None:
    output = Path("/run-output/worker")
    if output.is_dir():
        output.chmod(0o755)
        for path in output.glob("*.json"):
            if path.is_file() and not path.is_symlink():
                path.chmod(0o644)


def main() -> int:
    arguments = sys.argv[1:]
    validate_only = "--dq623-validate-only" in arguments
    arguments = [value for value in arguments if value != "--dq623-validate-only"]
    gate = subprocess.run([sys.executable, str(GATE), *arguments], text=True)
    if gate.returncode != 0:
        raise SystemExit("gate DQ-DEV.6.22 no superado")
    if validate_only:
        return 0
    worker_arguments = []
    skip = {"--cache-policy", "--runtime-output-parent", "--campaign-manifest", "--visual-protocol", "--cohort", "--rankings-manifest"}
    index = 0
    while index < len(arguments):
        if arguments[index] in skip:
            index += 2
            continue
        worker_arguments.append(arguments[index])
        index += 1
    sys.argv = [str(WORKER), *worker_arguments]
    namespace = {"__name__": "__main__", "__file__": str(WORKER)}
    try:
        exec(compile(WORKER.read_bytes(), str(WORKER), "exec"), namespace)
    finally:
        publish_permissions()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
