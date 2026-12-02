#!/usr/bin/env python3
"""Wrapper fail-fast XGrammar D114.3 antes de cargar pesos."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import runpy
import sys
from pathlib import Path

EXPECTED = {"xgrammar": "0.2.1", "apache-tvm-ffi": "0.1.9", "bindings": "d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231", "hf": "f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17", "preflight_id": "d1141-preflight-sha256-9d3fa6bc6a89cdf13e936d8d7c6df0a04dbe0bf7b041619453ca760aafafa3f1"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--environment-preflight", type=Path, required=True)
    parser.add_argument("--environment-preflight-sha256", required=True)
    args, remaining = parser.parse_known_args()
    import xgrammar

    root = Path(xgrammar.__file__).parent
    actual = {"xgrammar": importlib.metadata.version("xgrammar"), "apache-tvm-ffi": importlib.metadata.version("apache-tvm-ffi"), "bindings": sha(root / "libxgrammar_bindings.so"), "hf": sha(root / "contrib/hf.py")}
    document = json.loads(args.environment_preflight.read_text())
    if actual != {key: EXPECTED[key] for key in actual}:
        raise SystemExit("entorno XGrammar D114.3 incompatible")
    if sha(args.environment_preflight) != args.environment_preflight_sha256 or document.get("preflight_id") != EXPECTED["preflight_id"] or document.get("status") != "PASS" or document.get("summary", {}).get("xgrammar_completed") != 985 or document.get("summary", {}).get("cuda_initialized") is not False or document.get("protocol", {}).get("lmfe_fallback") is not False:
        raise SystemExit("preflight XGrammar D114.3 incompatible")
    worker = Path(__file__).with_name("run_d1143_quality_gpu_worker.py")
    sys.argv = [str(worker), *remaining]
    runpy.run_path(str(worker), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
