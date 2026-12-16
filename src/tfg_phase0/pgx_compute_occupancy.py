"""Sondea únicamente el número agregado de contextos de cómputo GB10."""

import ctypes

from .dq56_ordinary_gate import require


class ComputeOccupancy:
    """Use the NVML count-only request and never retrieve process identities."""

    def __enter__(self):
        self.library = ctypes.CDLL("libnvidia-ml.so.1")
        require(self.library.nvmlInit_v2() == 0, "NVML no disponible")
        try:
            count = ctypes.c_uint()
            self.device = ctypes.c_void_p()
            require(self.library.nvmlDeviceGetCount_v2(ctypes.byref(count)) == 0 and count.value == 1
                    and self.library.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(self.device)) == 0,
                    "Se esperaba una sola GPU accesible")
            name = ctypes.create_string_buffer(96)
            require(self.library.nvmlDeviceGetName(self.device, name, len(name)) == 0 and b"GB10" in name.value,
                    "La GPU de NVML no corresponde a GB10")
        except BaseException:
            self.library.nvmlShutdown()
            raise
        return self

    def __exit__(self, *exc):
        self.library.nvmlShutdown()

    def count(self):
        count = ctypes.c_uint()
        result = self.library.nvmlDeviceGetComputeRunningProcesses_v3(self.device, ctypes.byref(count), None)
        require((result == 0 and count.value == 0) or (result == 7 and count.value > 0),
                f"Ocupación agregada no acreditada por NVML ({result})")
        return count.value
