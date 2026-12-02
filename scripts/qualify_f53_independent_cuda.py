#!/usr/bin/env python3
"""Comprueba el ABI de Torch y, en un proceso autorizado, CUDA sin cargar modelos."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import platform
import struct
import sys


def verify_elf(path):
    with path.open("rb") as stream:
        header = stream.read(20)
    if header[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", header, 18)[0] != 183:
        raise ValueError(f"Biblioteca no compatible con Linux AArch64: {path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cuda", action="store_true", help="Inicializa GB10 y prueba tensores BF16")
    args = parser.parse_args()
    import torch

    prefix = Path(sys.prefix).resolve()
    package = Path(torch.__file__).resolve().parent
    if (sys.version_info[:2] != (3, 12) or platform.machine() != "aarch64"
            or not package.is_relative_to(prefix) or torch.version.cuda != "13.0"
            or version("torch") != "2.11.0" or torch.cuda.is_initialized()):
        raise ValueError("Intérprete, plataforma o runtime Torch divergentes")
    binaries = (Path(torch._C.__file__), package / "lib/libtorch_cpu.so", package / "lib/libtorch_cuda.so")
    for path in binaries:
        verify_elf(path)
    report = {"machine": platform.machine(), "python": platform.python_version(), "torch": version("torch"),
              "cuda_build": torch.version.cuda, "elf_aarch64": [path.name for path in binaries],
              "cuda_initialized": False, "model_loads": 0, "inferences": 0}
    if args.cuda:
        torch.cuda.init()
        device = torch.cuda.get_device_name()
        if (torch.cuda.device_count() != 1 or "GB10" not in device
                or torch.cuda.get_device_capability() != (12, 1)
                or not torch.cuda.is_bf16_supported(including_emulation=False)):
            raise ValueError("Se requiere una NVIDIA GB10 compatible con BF16")
        baseline = torch.cuda.memory_allocated()
        with torch.inference_mode():
            qkv = torch.ones((1, 1, 2, 16), device="cuda:0", dtype=torch.bfloat16)
            product = qkv @ qkv.transpose(-1, -2)
            output = torch.nn.functional.scaled_dot_product_attention(qkv, qkv, qkv, is_causal=True)
            if not (product.eq(16).all().item() and output.eq(1).all().item()):
                raise ValueError("Producto matricial o SDPA CUDA divergentes")
            del qkv, product, output
        torch.cuda.synchronize()
        after_tensors = torch.cuda.memory_allocated()
        # Torch fija workspaces de cuBLAS al contexto del proceso de prueba.
        torch._C._cuda_clearCublasWorkspaces()
        torch.cuda.empty_cache()
        after_workspace = torch.cuda.memory_allocated()
        report.update(cuda_initialized=True, device=device, bf16_matmul=True, bf16_sdpa=True,
                      allocator_baseline_bytes=baseline, after_tensors_bytes=after_tensors,
                      after_cublas_workspace_cleanup_bytes=after_workspace,
                      allocator_released=after_workspace == baseline)
    print(json.dumps(report, sort_keys=True))
    if args.cuda and not report["allocator_released"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
