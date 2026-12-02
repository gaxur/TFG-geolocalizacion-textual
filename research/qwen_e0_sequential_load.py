"""Experimento DQ-PILOT.40: mismo worker E0, materialización secuencial.

Sin CLI ni integración operativa. El entorno es global al proceso: usar solo
en un worker dedicado, no en un servidor que cargue modelos concurrentemente.
"""
from contextlib import contextmanager
import os


ASYNC_LOAD_SWITCH = 'HF_DEACTIVATE_ASYNC_LOAD'


@contextmanager
def sequential_materialization():
    previous = os.environ.get(ASYNC_LOAD_SWITCH)
    os.environ[ASYNC_LOAD_SWITCH] = '1'
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop(ASYNC_LOAD_SWITCH, None)
        else:
            os.environ[ASYNC_LOAD_SWITCH] = previous


def generate_sequential(request, model_path, output):
    """Misma generación, con el flag upstream; no sustituye la autorización."""
    from scripts.run_dq_pilot32_qwen_e0_worker import generate

    with sequential_materialization():
        return generate(request, model_path, output)
