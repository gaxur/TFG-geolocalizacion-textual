"""Motor CPU nativo; no inicia trabajos ni consulta dispositivos CUDA."""
from pathlib import Path
import ctypes as C
import errno
import gc
import os
import platform
import shutil
import time

from research.dq_pilot_gb10_runtime_v1 import (
    DQPilotRuntime, GENERATION, RuntimePolicy, TransformersGB10Backend,
    _load_pretrained_weights, _verify_cpu_mapped_weights,
)

VARIANT = 'cpu_resident'


def verify_sandbox():
    if (os.environ.get('CUDA_VISIBLE_DEVICES') != '' or os.environ.get('HF_HUB_OFFLINE') != '1'
            or os.environ.get('TRANSFORMERS_OFFLINE') != '1'
            or any(Path('/dev').glob('nvidia*')) or Path('/dev/dri').exists()):
        raise RuntimeError('el worker requiere el sandbox CPU offline')
    interfaces = Path('/proc/net/dev').read_text().splitlines()[2:]
    if [row.split(':')[0].strip() for row in interfaces] != ['lo']:
        raise RuntimeError('interfaces no aisladas')


def deny_sockets():
    """La red está aislada; denegar también sockets Unix del filesystem visible."""
    sc = C.CDLL('libseccomp.so.2')
    sc.seccomp_init.restype = C.c_void_p
    sc.seccomp_init.argtypes = [C.c_uint32]
    sc.seccomp_rule_add.argtypes = [C.c_void_p, C.c_uint32, C.c_int, C.c_uint]
    sc.seccomp_load.argtypes = sc.seccomp_release.argtypes = [C.c_void_p]
    ctx = sc.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW
    if not ctx:
        raise RuntimeError('seccomp no disponible')
    try:
        for syscall in (b'socket', b'socketpair', b'io_uring_setup', b'pidfd_getfd'):
            number = sc.seccomp_syscall_resolve_name(syscall)
            if number < 0 or sc.seccomp_rule_add(ctx, 0x00050000 | errno.EPERM, number, 0) != 0:
                raise RuntimeError('no se pudo aislar sockets')
        if sc.seccomp_load(ctx) != 0:
            raise RuntimeError('filtro CPU no aplicado')
    finally:
        sc.seccomp_release(ctx)


def forbid_cuda_init(torch):
    def rejected(*args, **kwargs):
        raise RuntimeError('inicialización CUDA prohibida en cpu_resident')
    # Segunda barrera: el namespace de /dev sigue siendo el control físico.
    torch.cuda._lazy_init = rejected
    torch.cuda.is_available = lambda: False
    torch.cuda.device_count = lambda: 0


class TransformersCPUResident(TransformersGB10Backend):
    execution_device = 'cpu'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._identity = {**self._identity, 'backend': VARIANT, 'device_map': None, 'device': 'cpu'}

    def load(self):
        started = time.perf_counter()
        verify_sandbox()
        import torch
        forbid_cuda_init(torch)
        import transformers
        from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration

        spec = self.runtime_manifest
        if (platform.machine(), torch.__version__, transformers.__version__) != (
                spec.architecture, spec.versions.torch, spec.versions.transformers):
            raise RuntimeError('versiones de runtime CPU divergentes')
        self.processor = AutoProcessor.from_pretrained(self.model_root, local_files_only=True, trust_remote_code=False)
        self.model, info = _load_pretrained_weights(
            Qwen2_5_VLForConditionalGeneration.from_pretrained, self.model_root, sequential=True,
            local_files_only=True, dtype=torch.bfloat16, attn_implementation='sdpa', device_map=None,
            low_cpu_mem_usage=True, use_safetensors=True, output_loading_info=True,
        )
        if any(info.get(key) for key in ('missing_keys', 'unexpected_keys', 'mismatched_keys', 'error_msgs')):
            raise RuntimeError('pesos incompletos o inesperados')
        count = _verify_cpu_mapped_weights(self.model, self.model_root, torch.bfloat16)
        if (sum(p.numel() for p in self.model.parameters()) != spec.parameter_count
                or any(b.device.type != 'cpu' for b in self.model.buffers())
                or self.model.config._attn_implementation != 'sdpa'
                or self.model.generation_config.eos_token_id != GENERATION['eos_token_ids']
                or self.processor.tokenizer.pad_token_id != GENERATION['pad_token_id']):
            raise RuntimeError('placement, atención o identidad generativa divergentes')
        self.model.eval()
        self.torch = torch
        return {'cache_hit': False, 'load_ms': (time.perf_counter()-started)*1000,
                'weight_load_variant': VARIANT, 'cpu_mapped_parameters': count, 'device': 'cpu'}

    def resource_snapshot(self):
        return {'model_resident': self.model is not None, 'device': 'cpu'}

    def release(self, *, reason):
        self.model = self.processor = self.torch = None
        gc.collect()
        # Campos exigidos por el recibo DQ53; no son consultas al allocator.
        return {'status': 'IN_PROCESS_RELEASE_COMPLETE', 'cuda_allocated_after_release_bytes': 0,
                'cuda_reserved_after_release_bytes': 0, 'device': 'cpu'}


class CPUAdmission:
    """El supervisor externo impone límites físicos y monitoriza deltas y cgroup."""
    def __init__(self, path):
        self.path = path

    def snapshot(self):
        mem = dict(row.split(':', 1) for row in Path('/proc/meminfo').read_text().splitlines())
        psi = max(float(row.split()[1].split('=')[1]) for row in Path('/proc/pressure/memory').read_text().splitlines())
        return {'host_available_bytes': int(mem['MemAvailable'].split()[0])*1024,
                'memory_psi_avg10': psi, 'disk_free_bytes': shutil.disk_usage(self.path).free}


def cpu_runtime(*, backend, probe, outcome_schema, stage_sink=None, keep_resident=True):
    return DQPilotRuntime(backend=backend, probe=probe, outcome_schema=outcome_schema, stage_sink=stage_sink,
                          cpu_only=True, policy=RuntimePolicy(mode='resident' if keep_resident else 'one_shot',
                          maximum_requests_per_session=3 if keep_resident else 1, maximum_model_loads_per_session=1))
