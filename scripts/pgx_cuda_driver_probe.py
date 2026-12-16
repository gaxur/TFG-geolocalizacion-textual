#!/usr/bin/env python3
"""Inicializa una vez CUDA y comprueba la capacidad GB10, sin modelos."""

import ctypes
import json
import os
from pathlib import Path
import sys
from time import monotonic_ns
from traceback import format_exc


DISCOVERY = (
    "/proc/driver/nvidia/params",
    "/proc/driver/nvidia/gpus/000f:01:00.0/information",
    "/sys/bus/pci/devices/000f:01:00.0/numa_node",
    "/sys/devices/system/node/node0/meminfo",
    "/sys/devices/system/node/node0/cpumap",
    "/sys/devices/soc0/family",
)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def main(folder, operation_sha256):
    control = folder / "dq56-control"
    identity = json.loads((control / "armed").read_bytes())
    lease = json.loads((control / "lease-claim.json").read_bytes())
    group = Path("/proc/self/cgroup").read_text().strip()
    require(identity["pid"] == os.getpid() and group == "0::" + identity["cgroup_path"]
            and operation_sha256 == identity["operation_sha256"] == lease["operation_sha256"]
            and lease["component"] == "cuda_driver_probe", "Identidad de sonda o StageLease divergente")
    status = dict(line.split(":\t", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":\t" in line)
    require(status["NoNewPrivs"] == "1" and status["Seccomp"] == "2"
            and all(int(status[field], 16) == 0 for field in ("CapEff", "CapPrm", "CapBnd")),
            "Guardas de proceso no acreditadas")
    files = {path: Path(path).is_file() and bool(os.statvfs(path).f_flag & os.ST_RDONLY) for path in DISCOVERY}
    required = {DISCOVERY[i] for i in (0, 2, 3, 4)}
    for item in ("/proc/devices", "/sys/module/nvidia/initstate", "/sys/module/nvidia_uvm/initstate",
                 "/sys/devices/system/cpu/possible", "/sys/devices/system/cpu/present",
                 "/sys/devices/system/cpu/online", "/sys/devices/system/memory/block_size_bytes",
                 "/proc/sys/vm/mmap_min_addr", "/usr/share/nvidia/nvidia-application-profiles-580.196.07-rc"):
        required.add(item)
        files[item] = Path(item).is_file() and bool(os.statvfs(item).f_flag & os.ST_RDONLY)
    require(all(files[name] for name in required)
            and not any(Path(name).exists() for name in set(DISCOVERY) - required)
            and not any(Path(name).exists() for name in ("/proc/1/root", "/dev/nvidia-uvm-tools", "/sys/kernel"))
            and Path("/proc/self/attr/apparmor/current").read_text().strip() == "atlas-tfg-cuda-v1 (enforce)",
            "Vista NVIDIA distinta del montaje mínimo de la sonda")

    proof = {"identity": identity, "operation_sha256": operation_sha256, "model_loads": 0, "tokens": 0,
             "initialization_calls": 0, "driver_notes": files, "seccomp_filters": status["Seccomp_filters"],
             "started_monotonic_ns": monotonic_ns(), "status": "FAILED"}
    try:
        import torch

        proof.update(torch_version=torch.__version__, cuda_build=torch.version.cuda)
        require(not torch.cuda.is_initialized() and torch.version.cuda == "13.0",
                "Runtime CUDA ya inicializado o divergente")
        torch.set_num_threads(8)
        torch.set_num_interop_threads(1)
        proof["initialization_calls"] = 1
        start = monotonic_ns()
        try:
            torch.cuda.init()
        finally:
            proof["initialization_seconds"] = (monotonic_ns() - start) / 1e9
        proof["initialization_returned"] = True
        proof.update(device_count=torch.cuda.device_count(), device=torch.cuda.get_device_name(0),
                     capability=list(torch.cuda.get_device_capability(0)),
                     bf16=torch.cuda.is_bf16_supported(including_emulation=False))
        require(proof["device_count"] == 1 and "GB10" in proof["device"]
                and proof["capability"] == [12, 1] and proof["bf16"] is True, "GB10 BF16 no acreditado")
        driver = ctypes.CDLL("libcuda.so.1")
        attributes = {}
        for attribute in (88, 100):
            value = ctypes.c_int()
            code = driver.cuDeviceGetAttribute(ctypes.byref(value), attribute, 0)
            attributes[str(attribute)] = {"return_code": code, "value": value.value}
        proof["attributes"] = attributes
        require(all(row == {"return_code": 0, "value": 1} for row in attributes.values()),
                "Acceso paginable ATS no acreditado")
        proof["status"] = "SUCCEEDED"
    except Exception as error:
        proof.update(error_type=type(error).__name__, error=str(error), traceback=format_exc())
    proof["driver_libraries"] = sorted({line.split()[-1] for line in Path("/proc/self/maps").read_text().splitlines()
                                       if "/libcuda.so" in line or "/libcudart.so" in line})
    proof["finished_monotonic_ns"] = monotonic_ns()
    with (folder / "execution/driver-probe.json").open("x") as stream:
        json.dump(proof, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    print(proof.get("error", proof["status"]), flush=True)
    return 0 if proof["status"] == "SUCCEEDED" else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), sys.argv[2]))
