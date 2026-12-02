"""Sella el preflight CPU y el plan de calificación GB10, sin entrada de ejecución."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from uuid import uuid4

from research import dq_pilot56_host as host, dq_pilot56_isolation as isolation
from research.dq_pilot53_supervisor import POLICY_SHA256, _snapshot_ok
from research.dq_pilot_flexible_v1 import CONCISE_SYSTEM_PROMPT
from research.dq_pilot_generation_transaction_v1 import sha_file
from research.dq_pilot_gb10_runtime_v1 import load_and_validate_request
from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
from scripts.check_dq_pilot53_processor import check_checkpoint_files, processor_check
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME

QUALIFICATION = "DQ-GB10-QUAL-E1-01"
REQUEST_SHA = "7d3a4b482de2ede207bd97dada9b6f33bb55ead80eb78b8d5917499541fd31dc"


def inspect_shapes(checkpoint):
    """Lee índice y cabeceras sin mapear tensores del checkpoint oficial."""
    index = read(checkpoint/'model.safetensors.index.json')
    manifest = read(checkpoint/'atlas-checkpoint-manifest.json')
    weights = {}
    for shard in manifest['shards']:
        path = checkpoint/shard['filename']
        require(path.stat().st_size == shard['size_bytes'], 'tamaño de shard divergente')
        with path.open('rb') as fp:
            header_bytes = int.from_bytes(fp.read(8), 'little')
            require(0 < header_bytes < 1024**2, 'cabecera safetensors inesperada')
            header = json.loads(fp.read(header_bytes))
        for name, tensor in header.items():
            if name != '__metadata__':
                require(name not in weights and index['weight_map'][name] == shard['filename']
                        and tensor['dtype'] == 'BF16', 'índice, shard o dtype divergente')
                weights[name] = tensor['shape']
    require(weights.keys() == index['weight_map'].keys(), 'faltan pesos en índice o cabeceras')
    return weights


def meta_check(checkpoint):
    import torch
    import transformers
    from safetensors import safe_open
    from safetensors.torch import save_file
    from transformers import AutoConfig, Qwen2_5_VLForConditionalGeneration
    from transformers.conversion_mapping import get_model_conversion_mapping
    from transformers.core_model_loading import WeightRenaming, rename_source_key

    config = AutoConfig.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    config._attn_implementation = 'sdpa'
    config.vision_config._attn_implementation = 'sdpa'
    config.text_config._attn_implementation = 'sdpa'
    with torch.device('meta'):
        model = Qwen2_5_VLForConditionalGeneration(config)
    headers = inspect_shapes(checkpoint)
    transforms = get_model_conversion_mapping(model)
    require(bool(transforms) and all(isinstance(t, WeightRenaming) for t in transforms),
            'conversión no apta para una transferencia por tensor')
    name_map = {source:rename_source_key(source, transforms, [])[0] for source in headers}
    weights = {target:headers[source] for source,target in name_map.items()}
    require(len(weights) == len(headers), 'colisión después del renombrado oficial')
    parameters = dict(model.named_parameters())
    aliases = len(list(model.named_parameters(remove_duplicate=False))) - len(parameters)
    state_keys = set(model.state_dict())
    require(aliases == 0 and state_keys == set(weights) == set(parameters)
            and all(p.is_meta and list(p.shape) == weights[name] for name,p in parameters.items()),
            'parámetros meta incompatibles con las cabeceras oficiales')
    buffers = {name:dict(shape=list(p.shape), dtype=str(p.dtype),
                         persistent=name in state_keys, device=p.device.type)
               for name,p in model.named_buffers()}
    visual = model.model.visual
    text_rope = model.model.language_model.rotary_emb
    vision_rope_cls = type(visual.rotary_pos_emb)
    text_rope_cls = type(text_rope)
    with torch.device('cpu'):
        vision_rope = vision_rope_cls(config.vision_config.hidden_size // config.vision_config.num_heads // 2)
        language_rope = text_rope_cls(config.text_config, device='cpu')
    regenerated = {
        'model.visual.rotary_pos_emb.inv_freq':vision_rope.inv_freq,
        'model.language_model.rotary_emb.inv_freq':language_rope.inv_freq,
        'model.language_model.rotary_emb.original_inv_freq':language_rope.original_inv_freq,
    }
    require(regenerated.keys() == buffers.keys()
            and all(list(p.shape) == buffers[k]['shape'] and str(p.dtype) == buffers[k]['dtype']
                    and bool(torch.isfinite(p).all()) for k,p in regenerated.items()),
            'buffers RoPE no reconstruibles offline')

    with tempfile.TemporaryDirectory(prefix='dq-assign-fixture-') as scratch:
        fixture = Path(scratch)/'fixture.safetensors'
        save_file({'weight':torch.arange(6, dtype=torch.bfloat16).reshape(2,3)}, fixture)
        with safe_open(fixture, framework='pt', device='cpu') as mapped:
            weight = mapped.get_tensor('weight')
            target = torch.nn.Linear(3, 2, bias=False, device='meta')
            target.load_state_dict({'weight':weight}, assign=True, strict=True)
            require(target.weight.data_ptr() == weight.data_ptr()
                    and torch.equal(target.weight, weight), 'assign no conserva storage en el fixture')
    require(not torch.cuda.is_initialized(), 'la prueba offline inicializó CUDA')
    return dict(torch=torch.__version__, cuda_build=torch.version.cuda, transformers=transformers.__version__,
                parameter_tensors=len(parameters), parameter_values=sum(p.numel() for p in parameters.values()),
                parameter_aliases=aliases, parameter_meta_dtypes=dict(Counter(str(p.dtype) for p in parameters.values())),
                renamed_parameters=sum(source != target for source,target in name_map.items()),
                official_rename_map_sha256=digest(name_map), checkpoint_dtype='BF16', rotary_buffers=buffers, rotary_cpu_reconstruction=True,
                mmap_assign_storage_fixture=True, official_weight_payload_read=False, cuda_initialized=False)


def host_check(lease, output):
    require(not lease.owner.exists(), 'StageLease ocupado')
    host.command('systemd-run','--user','--quiet','--wait','--collect','--expand-environment=no',
                 '--property=StandardInput=null','--property=StandardOutput=null','--property=StandardError=null',
                 *isolation.PROPERTIES,'--',*isolation.launch(host.PYTHON),timeout=30)
    snapshot = host._stable(output)
    require(not lease.owner.exists(), 'StageLease ocupado al concluir la muestra')
    pipes_absent = host._other_pipeline_absent()
    ready = _snapshot_ok(snapshot) and pipes_absent
    inventory = host.command('nvidia-smi','--query-gpu=name,driver_version,compute_cap','--format=csv,noheader').strip()
    require(inventory.split(', ')[0] == 'NVIDIA GB10' and inventory.split(', ')[-1] == '12.1', 'GB10 inesperada')
    return dict(snapshot=snapshot, systemd_isolation_probe='PASS', cuda_nvml_inventory=inventory,
                exclusive_pipeline_checked=pipes_absent, hardware_admission_snapshot=ready,
                lease_observed_free=True, lease_claimed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(os.environ.get('CUDA_VISIBLE_DEVICES') == '' and os.environ.get('HF_HUB_OFFLINE') == '1'
            and os.environ.get('TRANSFORMERS_OFFLINE') == '1', 'preflight únicamente CPU y local')
    lease = StageLease.for_host()
    e1 = lease.root.parent/'dq-flexible-concise-01/E1/packet'
    checkpoint = Path(read(e1/'host-target.json')['checkpoint'])
    request, request_sha = load_and_validate_request(e1/'request.json')
    require(request_sha == REQUEST_SHA and request['constraints']['ground_truth_used'] is False,
            'panel E1 conciso divergente')
    auxiliary = check_checkpoint_files(checkpoint)
    observed = processor_check(e1/'request.json', checkpoint, sha256=request_sha)
    meta = meta_check(checkpoint)
    receipt = host.runtime_receipt(host.PYTHON, RUNTIME)
    require(meta['torch'] == '2.11.0+cu130' and meta['cuda_build'] == '13.0'
            and meta['transformers'] == receipt['versions']['transformers'] == '5.9.0', 'runtime divergente')
    host_receipt = host_check(lease, args.output.parent)
    operation_id = str(uuid4())
    preflight = dict(contract='dq-gb10-offline-preflight-v1', operation_id=operation_id,
                     status='PASS_OFFLINE' if host_receipt['hardware_admission_snapshot'] else 'BLOCKED_HOST_SNAPSHOT',
                     checked_at_utc=datetime.now(timezone.utc).isoformat(), runtime=receipt, **host_receipt,
                     processor=observed, meta=meta, official_weights_loaded=False, inferences=0)
    plan = dict(contract='dq-gb10-qualification-plan-v1', qualification=QUALIFICATION, operation_id=operation_id,
                stage='G0_SYNTHETIC_SM121_BF16_SDPA', next_panel_profile='A', same_e1_request_sha256=request_sha,
                e1_panel_sha256=request['source_panel_sha256'], e1_ordered_jpeg_sha256=[r['sha256'] for r in request['images']],
                checkpoint_manifest_sha256=observed['checkpoint_manifest_sha256'], checkpoint_auxiliary=auxiliary,
                generation_profile_unchanged=request['generation'], approved=False, runnable=False,
                proposed_budget=dict(processes=1, max_runtime_seconds=30, scratch_tensor_bytes_max=64*1024**2,
                                     official_model_loads=0, visual_forwards=0, generations=0, retries=0),
                preflight_sha256=file_digest(native_bytes(preflight)), ground_truth_used=False,
                policy_sha256=POLICY_SHA256, memory_monitor=host.MEMORY_MONITOR,
                resources=dict(stagelease_sha256=sha_file(LEASE_CODE), dq56_sha256=sha_file(host.HOST_CODE),
                               isolation_sha256=sha_file(isolation.CODE), runtime_sha256=sha_file(RUNTIME)),
                run_conditions=['dedicated sealed worker and DQ56 equivalent release attestation',
                                'single explicit authorization with expiry and exact runnable plan hash',
                                'fresh supervisor preflight under StageLease before arming',
                                'exit and cgroup removal before next stage'])
    new_prompt = CONCISE_SYSTEM_PROMPT.replace(
        "in the witness's language", "entirely in Spanish, even when candidate headings are in English"
    )
    require(new_prompt != CONCISE_SYSTEM_PROMPT, 'variante ES vacía')
    args.output.mkdir(mode=0o700)
    publish(args.output/'preflight.json', native_bytes(preflight))
    publish(args.output/'plan.pending.json', native_bytes(plan))
    publish(args.output/'spanish-prompt.proposal.json', native_bytes(dict(
        variant='FLEX-ES-CONCISE-01', approved=False, system_prompt=new_prompt,
        system_prompt_sha256=file_digest(new_prompt.encode()), baseline_system_sha256=request['native_prompt_identity']['system_prompt_sha256'])))
    print(json.dumps(dict(operation_id=operation_id, plan_sha256=sha_file(args.output/'plan.pending.json'),
                          plan_canonical_sha256=digest(plan), preflight_sha256=plan['preflight_sha256'],
                          status=preflight['status']), indent=2))


if __name__ == '__main__':
    main()
