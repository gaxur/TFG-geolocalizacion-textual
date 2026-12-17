#!/usr/bin/env python3
"""Supervisor D114.5: prueba output RW antes de importar wrapper/XGrammar/Torch."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def durable_probe(path: Path) -> None:
    descriptor, name = tempfile.mkstemp(prefix=".d1145-output-probe-", dir=path)
    payload = b"d1145-output-parent-write-read-fsync-v1"
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if Path(name).read_bytes() != payload:
            raise SystemExit("readback de output D114.5 incompatible")
    finally:
        Path(name).unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--d1145-authorization", type=Path, required=True)
    parser.add_argument("--d1145-authorization-sha256", required=True)
    parser.add_argument("--runtime-output-parent", type=Path, required=True)
    args, remaining = parser.parse_known_args()
    if "torch" in sys.modules or "xgrammar" in sys.modules:
        raise SystemExit("Torch/XGrammar importado antes del supervisor D114.5")
    authorization = json.loads(args.d1145_authorization.read_text())
    if sha(args.d1145_authorization) != args.d1145_authorization_sha256 or not authorization.get("approved") or not authorization.get("gpu_authorized"):
        raise SystemExit("autorización D114.5 incompatible")
    if authorization.get("supervisor_sha256") != sha(Path(__file__)):
        raise SystemExit("supervisor D114.5 no coincide con autorización")
    if not args.runtime_output_parent.is_dir() or args.runtime_output_parent.is_symlink():
        raise SystemExit("parent de output D114.5 ausente o inseguro")
    durable_probe(args.runtime_output_parent)
    if "torch" in sys.modules or "xgrammar" in sys.modules:
        raise SystemExit("probe de output importó Torch/XGrammar")
    wrapper = Path(__file__).resolve().parents[4] / "scripts/run_d1144_xgrammar_quality_gpu_worker.py"
    if authorization["components"]["wrapper_sha256"] != sha(wrapper):
        raise SystemExit("wrapper D114.4 no coincide con autorización D114.5")
    sys.argv = [str(wrapper), *remaining]
    runpy.run_path(str(wrapper), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
