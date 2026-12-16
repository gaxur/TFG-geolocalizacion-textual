#!/usr/bin/env python3
"""One CUDA initialization for the ordinary DQ56 file and PID boundary."""

from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from threading import Event, Thread
from time import monotonic_ns


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.tfg_phase0.dq56_ordinary_boundary import restrict_operation
from src.tfg_phase0.dq56_ordinary_gate import require, verify_worker


CONTRACT = "atlas-dq56-ordinary-driver-probe/v1"
BUDGET = {"cuda_initializations": 1, "model_loads": 0, "tokens": 0, "downloads": 0, "retries": 0,
          "timeout_seconds": 60, "cgroup_memory_max": 32 * 2**30}


def write_once(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def check_import(scope_path, fingerprint, host_pid_namespace, scratch):
    raw = scope_path.read_bytes()
    require(sha256(raw).hexdigest() == fingerprint, "Huella de prueba CPU divergente")
    scope = json.loads(raw)
    require(scope["contract"] == CONTRACT and scope["budget"] == BUDGET and scope["launch_authority"] is False
            and Path(sys.executable) == Path(scope["python"]), "Intérprete de prueba CPU divergente")
    policy = {key: tuple(map(Path, paths)) for key, paths in scope["policy"].items()}
    policy.update(writable=(scratch,), devices=tuple(path for path in policy["devices"] if not path.name.startswith("nvidia")))
    restrict_operation(host_pid_namespace, own_thread_names=scope.get("own_thread_names", False), **policy)
    import torch

    require(not torch.cuda.is_initialized() and torch.__version__ == "2.11.0+cu130"
            and torch.version.cuda == "13.0", "Runtime de prueba CPU divergente")
    stopped = Event()
    thread = Thread(target=stopped.wait)
    thread.start()
    try:
        comm = Path(f"/proc/self/task/{thread.native_id}/comm")
        if scope.get("own_thread_names", False):
            comm.write_text("dq56-own-thread")
            require(comm.read_text().strip() == "dq56-own-thread", "Nombre de hilo propio no acreditado")
    finally:
        stopped.set()
        thread.join()
    write_once(scratch / "import.json", {"torch": torch.__version__, "cuda_initialized": False,
                                       "own_thread_name": scope.get("own_thread_names", False)})


def main(scope_path, fingerprint, host_pid_namespace):
    raw = scope_path.read_bytes()
    require(sha256(raw).hexdigest() == fingerprint, "Huella de sonda divergente")
    scope = json.loads(raw)
    require(scope["contract"] == CONTRACT and scope["budget"] == BUDGET and scope["launch_authority"] is True
            and scope["status"] == "AUTHORIZED_ONE_SHOT" and Path(sys.executable) == Path(scope["python"]),
            "Sonda ordinaria sin alcance de ejecución")
    require(all(os.environ.get(key) == value for key, value in scope["environment"].items())
            and all(key not in os.environ for key in scope["unset_environment"]), "Entorno de sonda divergente")
    folder = scope_path.parent
    control, output = folder / "dq56-control", folder / "execution"
    gate = json.loads((control / "armed").read_bytes())
    claim = json.loads((control / "lease-claim.json").read_bytes())
    operation = scope["operation_sha256"]
    verify_worker(gate, operation)
    require(gate["scope_sha256"] == fingerprint and gate["authorization_sha256"] == claim["authorization_sha256"]
            and claim["operation_sha256"] == operation and claim["operation_id"] == scope["operation_id"]
            and claim["component"] == "cuda_driver_probe" and claim["mode"] == "real",
            "StageLease de otra sonda")
    policy = scope["policy"]
    abi = restrict_operation(host_pid_namespace, own_thread_names=scope.get("own_thread_names", False),
                             **{key: tuple(map(Path, paths)) for key, paths in policy.items()})

    proof = {"operation_sha256": operation, "scope_sha256": fingerprint, "identity": gate, "landlock_abi": abi,
             "model_loads": 0, "tokens": 0, "initialization_calls": 0, "status": "FAILED"}
    write_once(output / "cuda-init.claim.json", {"operation_sha256": operation, "scope_sha256": fingerprint})
    try:
        import torch

        proof.update(torch_version=torch.__version__, cuda_build=torch.version.cuda)
        require(not torch.cuda.is_initialized() and torch.__version__ == "2.11.0+cu130"
                and torch.version.cuda == "13.0", "Runtime CUDA divergente")
        torch.set_num_threads(8)
        torch.set_num_interop_threads(1)
        proof["initialization_calls"] = 1
        start = monotonic_ns()
        try:
            torch.cuda.init()
        finally:
            proof["initialization_ns"] = monotonic_ns() - start
        proof.update(device=torch.cuda.get_device_name(0), capability=list(torch.cuda.get_device_capability(0)))
        require("GB10" in proof["device"] and proof["capability"] == [12, 1], "Capacidad GB10 divergente")
        proof["status"] = "SUCCEEDED"
    except Exception as error:
        proof.update(error_type=type(error).__name__, error=str(error))
    write_once(output / "driver-probe.json", proof)
    return 0 if proof["status"] == "SUCCEEDED" else 1


if __name__ == "__main__":
    if sys.argv[1] == "--check-import":
        check_import(Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5]))
    else:
        raise SystemExit(main(Path(sys.argv[1]), sys.argv[2], sys.argv[3]))
