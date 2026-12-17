"""Cierre explícito del contexto CUDA primario del proceso de inferencia."""

import json
import os
from time import monotonic_ns, sleep


def wait_for_close_sample(monitor, operation_sha256):
    """Iniciar el reset al principio del intervalo entre dos sondeos del supervisor."""
    deadline = monotonic_ns() + 3_000_000_000
    with monitor.open("rb") as stream:
        while monotonic_ns() < deadline:
            # La última línea puede estar en escritura. Nunca recuperar una
            # muestra antigua si el supervisor acaba de advertir o vetar.
            size = os.fstat(stream.fileno()).st_size
            stream.seek(max(0, size - 65536))
            tail = stream.read(65536)
            if tail.endswith(b"\n"):
                row = json.loads(tail.splitlines()[-1])
                now = monotonic_ns()
                stamp = row["monotonic_ns"]
                if (row["operation_sha256"] != operation_sha256 or type(stamp) is not int or stamp > now
                        or row.get("memory_guard") not in {"OK", "WARNING"}
                        or row.get("cuda") != [] or row.get("ollama") != []):
                    raise ValueError("Muestra no admisible para el cierre CUDA")
                if row["memory_guard"] == "OK" and now - stamp <= 200_000_000 and now < deadline:
                    return
            sleep(0.02)
    raise ValueError("Sin muestra reciente para el cierre CUDA")


def reset_own_cuda_context(*, monitor=None, operation_sha256=None):
    """Libera el contexto primario de este proceso tras su última operación CUDA."""
    from ctypes import CDLL, c_int

    import torch

    if not torch.cuda.is_initialized() or torch.cuda.current_device() != 0:
        raise ValueError("No se puede acreditar el contexto CUDA propio")
    # Usar el runtime ya cargado por el proceso evita resolver otra instalación.
    library = CDLL("libcudart.so.13", mode=os.RTLD_NOLOAD | os.RTLD_LOCAL)
    reset = library.cudaDeviceReset
    reset.argtypes = []
    reset.restype = c_int
    torch.cuda.synchronize()
    torch.cuda.empty_cache()
    if monitor is not None or operation_sha256 is not None:
        if monitor is None or not operation_sha256:
            raise ValueError("Falta identificar la operación supervisada")
        wait_for_close_sample(monitor, operation_sha256)
    before = monotonic_ns()
    status = reset()
    after = monotonic_ns()
    if status != 0:
        raise ValueError(f"cudaDeviceReset del proceso propio devolvió {status}")
    return {"device_reset_return_code": status, "before_ns": before, "after_ns": after}
