#!/usr/bin/env python3
"""Proyección del worker DQ17 al montaje de una operación autorizada."""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic, monotonic_ns, sleep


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
CLOSE_VERSION = "atlas-dq56-supervised-close-v1"


def wait_for_supervised_release(output, control, operation_sha256, status):
    """Mantiene el cgroup vivo hasta la muestra final del supervisor."""
    finished = output / "worker-exited.json"
    temporary = output / "worker-exited.tmp"
    receipt = {"contract": CLOSE_VERSION, "operation_sha256": operation_sha256,
               "pid": os.getpid(), "exit_code": status, "monotonic_ns": monotonic_ns()}
    descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        json.dump(receipt, file, sort_keys=True)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, finished)
    fingerprint = sha256(finished.read_bytes()).hexdigest()
    deadline = monotonic() + 10
    while monotonic() < deadline:
        try:
            data = (control / "close-ack.json").read_bytes()
        except FileNotFoundError:
            sleep(0.05)
            continue
        ack = json.loads(data)
        if (isinstance(ack, dict) and ack.get("contract") == CLOSE_VERSION
                and ack.get("worker_exited_sha256") == fingerprint
                and type(ack.get("monotonic_ns")) is int and ack["monotonic_ns"] >= receipt["monotonic_ns"]
                and isinstance(ack.get("sample_sha256"), str) and re.fullmatch(r"[a-f0-9]{64}", ack["sample_sha256"])):
            return status
        break
    return 125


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
    arguments = sys.argv
    manifest = json.loads(Path(arguments[arguments.index("--source-package-manifest") + 1]).read_bytes())
    proof_sha = manifest["plan"]["files"].get("cuda_context_close")
    supervised_close = manifest["plan"]["files"].get("dq_supervised_close")
    if supervised_close is not None and (proof_sha is None or sha256(Path(__file__).read_bytes()).hexdigest() != supervised_close):
        raise ValueError("El cierre supervisado de DQ-Pilot no coincide con el plan")
    # El UID aislado carece de entrada en passwd. Usar el tmpfs de esta operación
    # antes de que el backend importe Torch, igual que en el puerto de Qwen.
    os.environ["TORCHINDUCTOR_CACHE_DIR"] = "/tmp/atlas-torchinductor"
    try:
        exec(compile(source, str(worker), "exec"), {"__name__": "__main__", "__file__": str(worker)})
    except SystemExit as result:
        if proof_sha is None or result.code not in (0, 2) or "--validate-only" in arguments:
            raise

        import torch

        if not torch.cuda.is_initialized():
            raise
        close_path = Path(__file__).with_name("pgx_cuda_context_close.py")
        if sha256(close_path.read_bytes()).hexdigest() != proof_sha:
            raise ValueError("El cierre propio difiere del plan de DQ-Pilot")
        spec = spec_from_file_location("atlas_pgx_cuda_context_close", close_path)
        close = module_from_spec(spec)
        spec.loader.exec_module(close)
        key = manifest["plan"]["operation_sha256"]
        if supervised_close is not None:
            control = Path(arguments[arguments.index("--authorization") + 1]).parent
            proof = close.reset_own_cuda_context(monitor=control/"monitor.jsonl", operation_sha256=key)
        else:
            proof = close.reset_own_cuda_context()
        proof["operation_sha256"] = key
        output = Path(arguments[arguments.index("--output-root") + 1])
        with (output/"cuda-close.json").open("x", encoding="utf-8") as file:
            json.dump(proof, file, sort_keys=True)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        if supervised_close is not None:
            os._exit(wait_for_supervised_release(output, control, key, result.code))
        sleep(1.2)
        os._exit(result.code)
