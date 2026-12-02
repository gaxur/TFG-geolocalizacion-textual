"""G1 carga y libera el checkpoint fijado. La ruta validate-only usa cabeceras."""
from __future__ import annotations

import argparse
from collections import defaultdict
import gc
import json
from pathlib import Path
import platform
import sys
from time import monotonic_ns, perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.dq_pilot_generation_transaction_v1 import sha_file
from scripts.check_dq_pilot53_processor import AUXILIARY, CHECKPOINT_MANIFEST, check_checkpoint_files
from scripts.dq_gb10_g0_worker import CAPABILITY, CUDA_BUILD, TORCH_VERSION, require_gate
from scripts.prepare_dq_gb10_qualification import inspect_shapes
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.dq_gb10_verified_shards import verified_shards

STAGE = 'G1_PINNED_PREVERIFY_BF16_LOAD_ONLY'
CHUNK_BYTES = 8 * 1024**2
TRANSFER = 'reusable_pinned_host_buffer_serial_h2d'
VERIFICATION = 'all_shards_sha256_before_cuda_with_retained_read_leases'
EXPECTED_VALUES = 8_292_166_656
EXPECTED_TENSORS = 729
EXPECTED_RENAMED = 728
EXPECTED_BUFFERS = 3
RENAME_SHA = 'b43b472a043e3cbdee2851db4e65fb2f80c865a13a69003084243ac3d0c63657'


def check_static(checkpoint):
    check_checkpoint_files(checkpoint)
    shapes = inspect_shapes(checkpoint)
    require(len(shapes) == EXPECTED_TENSORS, 'cantidad de pesos divergente')
    return digest(shapes)


def verify_package(root, checkpoint):
    envelope = read(root/'packet/plan.json')
    plan = envelope['plan']
    expected = read(root/'expected.json')
    require(envelope['plan_sha256'] == digest(plan) and plan['operation_sha256'] == digest(expected)
            and plan['operation_id'] == expected['operation_id']
            and plan['stage'] == expected['stage'] == STAGE and plan['checkpoint_root'] == str(checkpoint)
            and plan['budget'] == dict(loads=1, forwards=0, generations=0, chunk_bytes=CHUNK_BYTES)
            and plan['transfer'] == TRANSFER and plan['verification'] == VERIFICATION
            and plan['files']['worker'] == sha_file(Path(__file__))
            and plan['checkpoint_shapes_sha256'] == check_static(checkpoint),
            'paquete o checkpoint G1 divergente')
    return plan


def copy_parameter(torch, model, name, source, target_device, *, chunk_bytes=CHUNK_BYTES,
                   staging=None, stream=None, event=None):
    meta = model.get_parameter(name)
    require(meta.is_meta and source.dtype == torch.bfloat16 and source.device.type == 'cpu'
            and source.is_contiguous() and source.shape == meta.shape and source.numel() > 0
            and chunk_bytes >= source.element_size(), 'tensor incompatible con destino meta')
    is_cuda = torch.device(target_device).type == 'cuda'
    if is_cuda:
        require(staging is not None and staging.is_pinned() and stream is not None,
                'falta el buffer pinned o el stream CUDA')
    unit = source.element_size()
    step = chunk_bytes // unit
    if staging is not None:
        require(staging.device.type == 'cpu' and staging.dtype == source.dtype
                and staging.is_contiguous() and staging.ndim == 1 and staging.numel() == step,
                'buffer de transferencia divergente')
    if event:
        event('allocate_before')
    if is_cuda:
        with torch.cuda.stream(stream):
            target = torch.empty(source.shape, dtype=source.dtype, device=target_device)
    else:
        target = torch.empty(source.shape, dtype=source.dtype, device=target_device)
    if event:
        event('allocate_after')
    src, dst = source.view(-1), target.view(-1)
    for begin in range(0, source.numel(), step):
        end = min(begin+step, source.numel())
        block = dict(offset_bytes=begin*unit, block_bytes=(end-begin)*unit)
        if event:
            event('stage_before', **block)
        source_block = src[begin:end]
        if staging is not None:
            pinned_block = staging[:end-begin]
            pinned_block.copy_(source_block)
            source_block = pinned_block
        if event:
            event('h2d_before', **block)
        if is_cuda:
            with torch.cuda.stream(stream):
                dst[begin:end].copy_(source_block, non_blocking=True)
            stream.synchronize()
        else:
            dst[begin:end].copy_(source_block)
        if event:
            event('h2d_after', **block)
    module_name, attribute = name.rsplit('.', 1)
    module = model.get_submodule(module_name)
    module.register_parameter(attribute, torch.nn.Parameter(target, requires_grad=False))
    require(module.get_parameter(attribute).data_ptr() == target.data_ptr(), 'asignación duplicó el almacenamiento')
    return source.numel()*unit


class TransferTrace:
    def __init__(self, stream, cuda, operation_sha256):
        self.stream, self.cuda, self.operation_sha256 = stream, cuda, operation_sha256
        self.transferred = 0

    def write(self, phase, **fields):
        if phase == 'h2d_after':
            self.transferred += fields['block_bytes']
        counters = (dict(cuda_allocated_bytes=self.cuda.memory_allocated(0),
                         cuda_reserved_bytes=self.cuda.memory_reserved(0),
                         cuda_peak_allocated_bytes=self.cuda.max_memory_allocated(0),
                         cuda_peak_reserved_bytes=self.cuda.max_memory_reserved(0))
                    if self.cuda is not None else {})
        payload = native_bytes(dict(phase=phase, operation_sha256=self.operation_sha256, monotonic_ns=monotonic_ns(),
                                    bytes_transferred=self.transferred, **fields, **counters))
        require(self.stream.write(payload) == len(payload), 'registro parcial del bloque')


def rebuild_rotary(torch, model, config, *, target_device):
    vision, text = model.model.visual, model.model.language_model
    with torch.device('cpu'):
        vision_rope = type(vision.rotary_pos_emb)(vision.rotary_pos_emb.dim, theta=vision.rotary_pos_emb.theta)
        text_rope = type(text.rotary_emb)(config.text_config, device='cpu')
    for container, name, module in ((vision,'rotary_pos_emb',vision_rope), (text,'rotary_emb',text_rope)):
        old = getattr(container,name)
        shapes = {key:value.shape for key,value in old.named_buffers()}
        require(shapes == {key:value.shape for key,value in module.named_buffers()}
                and all(value.dtype == torch.float32 and bool(value.isfinite().all()) for value in module.buffers()),
                'buffer RoPE divergente')
        setattr(container,name,module.to(device=target_device))


def sealed_json(path, expected):
    payload = path.read_bytes()
    require(file_digest(payload) == expected, f'archivo de configuración divergente: {path.name}')
    return json.loads(payload)


def load_progressive(checkpoint, trace, shapes_sha256):
    manifest = sealed_json(checkpoint/'atlas-checkpoint-manifest.json', CHECKPOINT_MANIFEST)
    index = sealed_json(checkpoint/'model.safetensors.index.json', AUXILIARY['model.safetensors.index.json'])['weight_map']
    config = sealed_json(checkpoint/'config.json', AUXILIARY['config.json'])
    before_sha = perf_counter()
    with verified_shards(checkpoint, manifest, trace=trace) as shards:
        shapes = {}
        for name, record in shards.items():
            for key, tensor in record.header().items():
                if key == '__metadata__':
                    continue
                require(key not in shapes and index[key] == name and tensor['dtype'] == 'BF16',
                        'cabecera y mapa de pesos divergentes')
                shapes[key] = tensor['shape']
        require(len(shapes) == EXPECTED_TENSORS and digest(shapes) == shapes_sha256
                and shapes.keys() == index.keys(), 'formas de pesos divergentes')
        preverify_wall_ms = (perf_counter()-before_sha)*1000
        trace.write('all_shards_preverified', shards=len(shards), preverify_wall_ms=preverify_wall_ms)
        torch, model, metrics = materialize_verified(manifest, index, config, shapes, shards, trace)
    return torch, model, dict(metrics, verification=VERIFICATION, preverify_wall_ms=preverify_wall_ms)


def materialize_verified(manifest, index, config, shapes, shards, trace):
    started = perf_counter()
    trace.write('cuda_init_before')
    from safetensors import safe_open
    import torch
    import transformers
    from transformers import Qwen2_5_VLConfig, Qwen2_5_VLForConditionalGeneration
    from transformers.conversion_mapping import get_model_conversion_mapping
    from transformers.core_model_loading import WeightRenaming, rename_source_key

    require(platform.machine() == 'aarch64' and torch.__version__ == TORCH_VERSION
            and torch.version.cuda == CUDA_BUILD and transformers.__version__ == '5.9.0'
            and torch.cuda.is_available() and torch.cuda.device_count() == 1
            and torch.cuda.get_device_capability(0) == CAPABILITY and 'GB10' in torch.cuda.get_device_name(0)
            and torch.cuda.is_bf16_supported(), 'runtime efectivo GB10 divergente')
    cuda_init_ms = (perf_counter()-started)*1000
    trace.cuda = torch.cuda
    torch.cuda.reset_peak_memory_stats(0)
    trace.write('cuda_init_after')
    started = perf_counter()
    staging = torch.empty(CHUNK_BYTES//2, dtype=torch.bfloat16, device='cpu', pin_memory=True)
    stream = torch.cuda.Stream(device=0)
    staging_setup_ms = (perf_counter()-started)*1000
    trace.write('staging_ready', staging_bytes=CHUNK_BYTES)
    cfg = Qwen2_5_VLConfig.from_dict(config)
    cfg._attn_implementation = cfg.vision_config._attn_implementation = cfg.text_config._attn_implementation = 'sdpa'
    started = perf_counter()
    with torch.device('meta'):
        model = Qwen2_5_VLForConditionalGeneration(cfg)
    transforms = get_model_conversion_mapping(model)
    require(bool(transforms) and all(isinstance(t,WeightRenaming) for t in transforms),
            'el checkpoint requiere conversiones adicionales')
    key_map = {key:rename_source_key(key,transforms,[])[0] for key in index}
    params = dict(model.named_parameters())
    require(len(key_map) == len(params) == len(set(key_map.values())) == EXPECTED_TENSORS
            and digest(key_map) == RENAME_SHA and sum(k!=v for k,v in key_map.items()) == EXPECTED_RENAMED
            and set(key_map.values()) == params.keys()
            and len(list(model.named_parameters(remove_duplicate=False))) == len(params)
            and all(params[new].is_meta and list(params[new].shape)==shapes[old] for old,new in key_map.items()),
            'formas, alias o renombrado no corresponden al checkpoint')
    meta_ms = (perf_counter()-started)*1000

    by_shard = defaultdict(list)
    for name, shard_name in index.items():
        by_shard[shard_name].append(name)
    reports, copied, total = [], 0, 0
    with torch.no_grad():
        for shard in manifest['shards']:
            name = shard['filename']
            record = shards[name]
            record.check()
            started = perf_counter()
            shard_bytes = 0
            trace.write('map_shard_before', shard=name)
            with safe_open(record.fd_path, framework='pt', device='cpu') as mapped:
                require(set(mapped.keys()) == set(by_shard[name]), 'claves del shard divergentes')
                for key in by_shard[name]:
                    tag = dict(shard=name, ordinal=copied+1, checkpoint_key=key, parameter=key_map[key])
                    record.check_lease()
                    trace.write('map_tensor_before', **tag)
                    tensor = mapped.get_tensor(key)
                    def event(phase, **fields):
                        record.check_lease()
                        trace.write(phase, **tag, **fields)
                    shard_bytes += copy_parameter(torch, model, key_map[key], tensor, 'cuda:0',
                                                  staging=staging, stream=stream, event=event)
                    del tensor
                    copied += 1
                    trace.write('parameter_assigned', **tag)
                    if copied % 32 == 0:
                        print(f'G1 cargado {copied}/{EXPECTED_TENSORS}', flush=True)
            torch.cuda.synchronize(0)
            record.check()
            total += shard_bytes
            reports.append(dict(name=name,tensors=len(by_shard[name]),bytes=shard_bytes,
                                sha256=shard['sha256'],verify_ms=record.verify_ms,copy_ms=(perf_counter()-started)*1000))
            record.close()
            trace.write('shard_transferred_and_closed', shard=name)
        require(trace.transferred == total, 'suma de transferencias divergente')
        del staging, stream
        trace.write('rope_before')
        buffer_started = perf_counter()
        rebuild_rotary(torch,model,cfg,target_device='cuda:0')
        model.eval()
        torch.cuda.synchronize(0)
        params = list(model.parameters())
        buffers = list(model.buffers())
        require(len(params)==copied==EXPECTED_TENSORS and all(
            p.device == torch.device('cuda:0') and p.dtype==torch.bfloat16 and not p.is_meta for p in params)
            and sum(p.numel() for p in params)==EXPECTED_VALUES and total==2*EXPECTED_VALUES
            and len(buffers)==EXPECTED_BUFFERS and all(
                b.device==torch.device('cuda:0') and b.dtype==torch.float32 and not b.is_meta for b in buffers),
            'estado final de pesos o RoPE divergente')
        del params, buffers
        trace.write('rope_after')
    return torch, model, dict(
        parameter_tensors=copied, parameter_values=EXPECTED_VALUES, weights_bytes=total, shards=reports,
        transfer=TRANSFER, cuda_init_ms=cuda_init_ms, staging_setup_ms=staging_setup_ms,
        meta_construction_ms=meta_ms, rope_ms=(perf_counter()-buffer_started)*1000, rotary_buffers=EXPECTED_BUFFERS,
        renamed_keys=EXPECTED_RENAMED, torch=TORCH_VERSION, cuda_build=CUDA_BUILD, transformers=transformers.__version__,
        dtype='bfloat16', rotary_dtype='float32', attention='sdpa', device='cuda:0',
        gpu=torch.cuda.get_device_name(), capability=list(CAPABILITY),
        cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated(0),
        cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved(0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('root','lease-root','checkpoint'):
        parser.add_argument('--'+field,type=Path,required=True)
    parser.add_argument('--validate-only',action='store_true')
    args = parser.parse_args()
    plan = verify_package(args.root,args.checkpoint)
    identity = dict(operation_id=plan['operation_id'], operation_sha256=plan['operation_sha256'], plan_sha256=digest(plan))
    if args.validate_only:
        require('torch' not in sys.modules,'preflight importó PyTorch')
        manifest = sealed_json(args.checkpoint/'atlas-checkpoint-manifest.json', CHECKPOINT_MANIFEST)
        with verified_shards(args.checkpoint, manifest, probe_only=True) as shards:
            count = len(shards)
        print(native_bytes(dict(identity,status='PASS_NO_CUDA',checkpoint_loads=0,forwards=0,generations=0,
                                shard_read_leases=count, checkpoint_shapes_sha256=plan['checkpoint_shapes_sha256'])).decode(),end='')
        return
    gate = require_gate(args.root,args.lease_root,plan)
    trace_file = args.root/'dq56-control/transfer.jsonl'
    with trace_file.open('xb', buffering=0) as raw_trace:
        trace = TransferTrace(raw_trace, None, plan['operation_sha256'])
        started = perf_counter()
        torch,model,metrics = load_progressive(args.checkpoint, trace, plan['checkpoint_shapes_sha256'])
        metrics['load_wall_ms'] = (perf_counter()-started)*1000
        release_started = perf_counter()
        del model
        gc.collect()
        torch.cuda.empty_cache()
        torch.cuda.synchronize(0)
        metrics['release_ms'] = (perf_counter()-release_started)*1000
        metrics['cuda_allocated_after_release_bytes'] = torch.cuda.memory_allocated(0)
        require(metrics['cuda_allocated_after_release_bytes'] == 0, 'asignaciones retenidas tras liberar pesos')
        trace.write('released')
    metrics['transfer_trace_sha256'] = sha_file(trace_file)
    publish(args.root/'execution/receipt.json',native_bytes(dict(
        identity,contract='dq-gb10-g1-receipt-v1',status='PASS',identity=gate,
        checkpoint_loads=1,forwards=0,generations=0,measurements=metrics)))


if __name__ == '__main__':
    main()
