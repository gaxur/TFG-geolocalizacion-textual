"""Cierre explícito del contexto CUDA primario del proceso de inferencia."""

import os
from time import monotonic_ns


def reset_own_cuda_context():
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
    before = monotonic_ns()
    status = reset()
    after = monotonic_ns()
    if status != 0:
        raise ValueError(f"cudaDeviceReset del proceso propio devolvió {status}")
    return {"device_reset_return_code": status, "before_ns": before, "after_ns": after}
