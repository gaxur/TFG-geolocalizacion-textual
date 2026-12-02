"""Sonda G0 aislada. Los únicos tensores de la prueba son sintéticos."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import platform
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.dq_pilot_generation_transaction_v1 import sha_file
from scripts.prepare_dq_pilot52_visual import digest, native_bytes, publish, read, require

SHAPE = (1, 2, 128, 64)
SCRATCH_LIMIT = 64 * 1024**2
TORCH_VERSION = '2.11.0+cu130'
CUDA_BUILD = '13.0'
CAPABILITY = (12, 1)


def verify_package(root):
    envelope = read(root/'packet/plan.json')
    plan = envelope['plan']
    expected = read(root/'expected.json')
    require(envelope['plan_sha256'] == digest(plan)
            and plan['operation_sha256'] == digest(expected)
            and plan['operation_id'] == expected['operation_id']
            and plan['stage'] == 'G0_SYNTHETIC_SM121_BF16_SDPA'
            and plan['timeout_seconds'] == 30 and plan['maximum_launches'] == 1
            and plan['budget'] == dict(scratch_bytes=SCRATCH_LIMIT, official_loads=0, visual_forwards=0, generations=0)
            and plan['files']['worker'] == sha_file(Path(__file__)),
            'paquete G0 divergente')
    return plan


def require_gate(root, lease_root, plan):
    operation_sha = plan['operation_sha256']
    gate = read(root/'dq56-control/armed')
    owner = read(lease_root/'owner.json')
    binding = read(lease_root/f'{operation_sha}.execution.json')
    intent = read(root/'state'/operation_sha/'intent.json')
    cgroups = [line[3:] for line in Path('/proc/self/cgroup').read_text().splitlines() if line.startswith('0::')]
    require(owner == intent['lease'] and intent['plan'] == plan
            and owner['operation_sha256'] == gate['operation_sha256'] == operation_sha
            and owner['operation_id'] == plan['operation_id']
            and binding == dict(lease_id=owner['lease_id'], execution_id=gate['invocation_id'],
                                cgroup_path=gate['cgroup_path'])
            and gate['pid'] == os.getpid() and cgroups == [gate['cgroup_path']],
            'lease, identidad o armado G0 divergentes')
    return gate


def check_sdpa():
    started = perf_counter()
    import torch

    require(platform.machine() == 'aarch64' and torch.__version__ == TORCH_VERSION
            and torch.version.cuda == CUDA_BUILD and torch.cuda.is_available()
            and torch.cuda.device_count() == 1 and torch.cuda.get_device_capability(0) == CAPABILITY
            and 'GB10' in torch.cuda.get_device_name(0) and torch.cuda.is_bf16_supported(),
            'runtime, dispositivo o BF16 divergente')
    ready = perf_counter()
    torch.cuda.reset_peak_memory_stats(0)
    start, end = (torch.cuda.Event(enable_timing=True) for _ in range(2))
    with torch.inference_mode():
        q = torch.zeros(SHAPE, dtype=torch.bfloat16, device='cuda:0')
        k = torch.zeros_like(q)
        v = torch.ones_like(q)
        start.record()
        y = torch.nn.functional.scaled_dot_product_attention(q, k, v, dropout_p=0.0, is_causal=True)
        end.record()
        torch.cuda.synchronize(0)
        correct = y.dtype == torch.bfloat16 and y.device.index == 0 and tuple(y.shape) == SHAPE and bool((y == 1).all())
        allocated = torch.cuda.max_memory_allocated(0)
        reserved = torch.cuda.max_memory_reserved(0)
        require(correct and 0 < allocated <= SCRATCH_LIMIT, 'SDPA divergente o presupuesto de tensores excedido')
        del q, k, v, y
    kernel_ms = start.elapsed_time(end)
    torch.cuda.empty_cache()
    torch.cuda.synchronize(0)
    return dict(torch=TORCH_VERSION, cuda_build=CUDA_BUILD, capability=list(CAPABILITY),
                gpu=torch.cuda.get_device_name(0), compiled_arches=torch.cuda.get_arch_list(),
                dtype='bfloat16', operation='scaled_dot_product_attention', correct=True, shape=list(SHAPE),
                runtime_setup_ms=(ready-started)*1000, sdpa_cuda_ms=kernel_ms,
                wall_ms=(perf_counter()-started)*1000, cuda_peak_allocated_bytes=allocated,
                cuda_peak_reserved_bytes=reserved, cuda_allocated_after_release_bytes=torch.cuda.memory_allocated(0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--lease-root', type=Path, required=True)
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    plan = verify_package(args.root)
    receipt = dict(operation_id=plan['operation_id'], operation_sha256=plan['operation_sha256'],
                   plan_sha256=digest(plan), checkpoint_loads=0, forwards=0, generations=0)
    if args.validate_only:
        require('torch' not in sys.modules, 'preflight importó PyTorch')
        print(native_bytes(dict(receipt, status='PASS_NO_CUDA')).decode(), end='')
        return
    gate = require_gate(args.root, args.lease_root, plan)
    measurements = check_sdpa()
    publish(args.root/'execution/receipt.json', native_bytes(dict(
        receipt, contract='dq-gb10-g0-receipt-v1', status='PASS', identity=gate, measurements=measurements)))


if __name__ == '__main__':
    main()
