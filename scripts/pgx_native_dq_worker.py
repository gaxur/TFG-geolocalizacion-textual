#!/usr/bin/env python3
"""Proyección del worker DQ17 al montaje de una operación autorizada."""

from hashlib import sha256
from pathlib import Path
import sys


REPLACEMENTS = (
    ("owner=json.loads(StageLease.for_host().owner.read_bytes())",
     "owner=json.loads((a.authorization.parent/'lease-claim.json').read_bytes())"),
    ('if a.output_root.exists():raise SystemExit("output-root preexistente")',
     'if not a.output_root.is_dir() or any(a.output_root.iterdir()):raise SystemExit("output-root no vacío")'),
    ("trace_path=a.authorization.parent/'phase-resources.jsonl'",
     "trace_path=a.output_root/'phase-resources.jsonl'"),
    ("LinuxGB10ResourceProbe(disk_path=a.output_root.parent,ollama_observer=observer)",
     "LinuxGB10ResourceProbe(disk_path=a.output_root,ollama_observer=observer)"),
)


def projected_source(path, fingerprint):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != fingerprint or path.name != "run_dq_pilot17_generic_worker.py":
        raise ValueError("Worker DQ17 divergente")
    text = raw.decode("utf-8")
    for previous, projected in REPLACEMENTS:
        if text.count(previous) != 1:
            raise ValueError("No se pudo proyectar exactamente el worker DQ17")
        text = text.replace(previous, projected, 1)
    return text


if __name__ == "__main__":
    worker, identity = Path(sys.argv[1]), sys.argv[2]
    source = projected_source(worker, identity)
    sys.argv = [str(worker), *sys.argv[3:]]
    exec(compile(source, str(worker), "exec"), {"__name__": "__main__", "__file__": str(worker)})
