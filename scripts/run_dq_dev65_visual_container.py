#!/usr/bin/env python3
"""Preflight de dependencias y delegación al worker visual dentro de F511."""
from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path


def probe_output(path: Path) -> None:
    if not path.is_dir() or path.is_symlink():
        raise SystemExit("parent de output ausente o inseguro")
    descriptor, name = tempfile.mkstemp(prefix=".dq-dev65-probe-", dir=path)
    payload = b"dq-dev65-output-probe-v1"
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if Path(name).read_bytes() != payload:
            raise SystemExit("readback de output incompatible")
    finally:
        Path(name).unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--mode", choices=("validate", "execute"), required=True)
    parser.add_argument("--runtime-output-parent", type=Path, required=True)
    args, remaining = parser.parse_known_args()
    probe_output(args.runtime_output_parent)
    versions = {}
    for module in ("torch", "transformers", "PIL", "jsonschema", "xgrammar", "tvm_ffi"):
        loaded = importlib.import_module(module)
        distribution = "apache-tvm-ffi" if module == "tvm_ffi" else module
        try:
            versions[module] = importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError:
            versions[module] = getattr(loaded, "__version__", "available")
    if versions["xgrammar"] != "0.2.1" or versions["tvm_ffi"] != "0.1.9":
        raise SystemExit("identidad XGrammar/tvm-ffi incompatible")
    xgrammar = importlib.import_module("xgrammar")
    root = Path(xgrammar.__file__).parent
    import hashlib
    if hashlib.sha256((root / "libxgrammar_bindings.so").read_bytes()).hexdigest() != "d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231":
        raise SystemExit("binding XGrammar divergente")
    if hashlib.sha256((root / "contrib/hf.py").read_bytes()).hexdigest() != "f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17":
        raise SystemExit("adaptador HF XGrammar divergente")
    for module in (
        "research.dialoguevpr_qwen3_vl_visual_questions_v1",
        "research.visual_question_telemetry_v1",
        "src.tfg_phase0.xgrammar_guidance",
    ):
        importlib.import_module(module)
    print(json.dumps({
        "status": "DQ_DEV65_CONTAINER_PREFLIGHT_PASS",
        "python_executable": sys.executable,
        "dependencies": versions,
        "cuda_initialized": False,
        "model_loaded": False,
        "physical_inferences": 0,
    }, sort_keys=True), flush=True)
    worker = Path("/workspace/integrated/scripts/qwen3_vl_visual_question_worker_v1.py")
    if not worker.is_file():
        raise SystemExit("worker visual ausente dentro del contenedor")
    sys.argv = [str(worker), *remaining]
    if args.mode == "validate":
        sys.argv.append("--validate-only")
    runpy.run_path(str(worker), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
