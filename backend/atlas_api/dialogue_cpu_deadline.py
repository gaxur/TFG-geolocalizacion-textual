"""Vincula la política CPU archivada al watchdog del plan supervisado."""

from types import FunctionType


def operation_memory_policy(legacy, timeout_seconds, *, closing_sample):
    if type(timeout_seconds) is not int or timeout_seconds <= 0:
        raise ValueError("Plazo CPU inválido")
    check = legacy._check
    # La política histórica está sellada junto con E0. Se conserva la función
    # original y se sustituye únicamente su límite en un espacio local.
    scope = {**check.__globals__, "LIMITS": {
        **check.__globals__["LIMITS"], "timeout_seconds": timeout_seconds,
    }}
    check_bound = FunctionType(check.__code__, scope, closure=check.__closure__)

    class OperationMemoryPolicy(legacy):
        def evaluate(self, raw, *, postflight=False):
            if not postflight and not self.stopped and self.previous is not None:
                final = closing_sample(raw, self.previous)
                if final is not None:
                    return super().evaluate(final, postflight=True)
            return super().evaluate(raw, postflight=postflight)

        def _check(self, point, raw, *, postflight=False):
            if not postflight and point["ns"] - self.start_ns >= timeout_seconds * 10**9:
                # El supervisor registra TIMED_OUT y realiza stop y postflight.
                raise TimeoutError("watchdog CPU de la operación")
            return check_bound(self, point, raw, postflight=postflight)

    return OperationMemoryPolicy
