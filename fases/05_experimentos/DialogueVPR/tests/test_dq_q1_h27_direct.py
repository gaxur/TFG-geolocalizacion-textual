"""Selección sellada y cableado de H27; sin CUDA ni checkpoint completo."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from research import dq_pilot_gb10_runtime_v1 as runtime
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
from research.dq_pilot_supervised_visual_v1 import ContractError, digest, file_digest, native_bytes
from scripts import prepare_dq_pilot53_worker as packetizer
from scripts import run_dq_pilot17_generic_worker as worker
from importlib import import_module

diagnostic = import_module("fases.05_experimentos.DialogueVPR.scripts.run_dq_q1_diagnostic")
operation = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot53_supervisor").operation


def test_direct_is_sealed_and_scoped_without_enabling_inference(tmp_path, monkeypatch):
    _, service, sid, expected = operation(tmp_path)
    panel = service.load(sid)['supervised']['visual']['E0']['approved_panel']
    context = {**service.supervisor.visual_context(sid), 'mode': 'real'}
    expected.update(mode='real', configuration_sha256=file_digest(packetizer.RUNTIME.read_bytes()))
    monkeypatch.setattr(packetizer, 'processor_check', lambda *_, **__: {'cpu_fixture': True})
    packet = tmp_path/'packet'
    checkpoint = load_runtime_manifest(packetizer.RUNTIME).checkpoint_root
    manifest = packetizer.prepare(expected, context, panel, media=tmp_path/'inbox'/'visual-media',
                                 checkpoint=Path(checkpoint), packet=packet, image_id=None, host_runtime={'fixture':True},
                                 host_output=tmp_path/'output', extra_assets={'diagnostic_launcher': diagnostic.CODE},
                                 weight_load_variant=worker.DIRECT_H27)
    op = digest(expected)
    plan = manifest['plan']
    request, prior = (json.loads((packet/name).read_bytes()) for name in ('request.json', 'prior-run.json'))
    sha = file_digest(native_bytes(prior))
    assert sha == plan['files']['prior'] and manifest['plan_sha256'] == digest(plan)
    assert plan['files']['worker'] == file_digest(packetizer.WORKER.read_bytes())
    assert plan['files']['diagnostic_launcher'] == file_digest(diagnostic.CODE.read_bytes())
    assert worker.select_weight_load(request, op, prior, manifest, sha) == (worker.DIRECT_H27, False, False)
    assert worker.select_weight_load(request, op, {}, manifest, sha) == ('cpu_safetensors_mmap_then_cuda', True, True)
    assert worker.select_weight_load(request, None, {}, {}, sha) == ('default_direct_cuda', False, False)
    for args in [({**request, 'round_index': 1}, op, prior, manifest, sha),
                 (request, None, prior, manifest, sha), (request, op, prior, manifest, '0'*64),
                 (request, op, {**prior, 'weight_load_variant': 'invalid'}, manifest, sha),
                 (request, op, prior, {**manifest, 'plan_sha256': '0'*64}, sha)]:
        with pytest.raises(SystemExit, match='sin sello'):
            worker.select_weight_load(*args)
    port = diagnostic.DiagnosticPort(plan=plan, packet=packet, checkpoint=Path(checkpoint), control=tmp_path/'dq56-control',
                                     output=tmp_path/'output', fetch_expected=lambda: expected, lease=None)
    (packet/'prior-run.json').write_bytes(native_bytes({k:v for k,v in prior.items() if k != 'weight_load_variant'}))
    with pytest.raises(ContractError, match='archivos del plan divergentes'):
        port.verify_packet()
    assert not manifest['approved'] and not manifest['gpu_authorized']
    assert not (tmp_path/'output').exists() and not (packet/'authorization.json').exists()


def test_h27_backend_requests_cuda_directly_without_transfer_or_override(monkeypatch):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from transformers import AutoConfig, AutoProcessor, Qwen2_5_VLForConditionalGeneration

    spec = load_runtime_manifest(packetizer.RUNTIME)
    _, seq, cpu_move = worker.select_weight_load({'session_id': 'historical'}, None, {}, {}, '')
    cuda = {'is_available': True, 'device_count': 1, 'empty_cache': None, 'reset_peak_memory_stats': None,
            'synchronize': None, 'memory_allocated': 0, 'memory_reserved': 0, 'get_device_name': 'fixture',
            'get_device_capability': (12, 1)}
    for name, value in cuda.items():
        monkeypatch.setattr(torch.cuda, name, Mock(return_value=value))
    monkeypatch.delenv('HF_DEACTIVATE_ASYNC_LOAD', raising=False)
    config = SimpleNamespace()
    monkeypatch.setattr(AutoConfig, 'from_pretrained', Mock(return_value=config))
    monkeypatch.setattr(AutoProcessor, 'from_pretrained', Mock(return_value=SimpleNamespace(
        tokenizer=SimpleNamespace(pad_token_id=runtime.GENERATION['pad_token_id']))))
    model = SimpleNamespace(eval=Mock(), to=Mock(side_effect=AssertionError('traslado global inesperado')),
                            generation_config=SimpleNamespace(eos_token_id=runtime.GENERATION['eos_token_ids']),
                            parameters=lambda: [SimpleNamespace(numel=lambda: spec.parameter_count,
                                                                 dtype=torch.bfloat16, device='cuda:0')])
    loader = Mock(return_value=model)
    monkeypatch.setattr(Qwen2_5_VLForConditionalGeneration, 'from_pretrained', loader)
    monkeypatch.setattr(runtime, '_transfer_cpu_mapped_weights', Mock(side_effect=AssertionError('traslado inesperado')))
    backend = runtime.TransformersGB10Backend(model_root=Path(spec.checkpoint_root), runtime_manifest=spec,
                                              sequential_weight_load=seq, cpu_mmap_then_cuda=cpu_move)
    metrics = backend.load()
    loader.assert_called_once_with(backend.model_root, config=config, local_files_only=True, dtype=torch.bfloat16,
                                   attn_implementation='sdpa', device_map={'': 'cuda:0'}, low_cpu_mem_usage=True,
                                   use_safetensors=True)
    model.to.assert_not_called()
    assert 'cuda_transfer_ms' not in metrics and 'sequential_weight_load_requested' not in metrics
