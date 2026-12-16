"""Carga CPU con pesos sintéticos; no usa el checkpoint DQ-Pilot ni genera."""
from concurrent.futures import Future
import os
from unittest.mock import patch

import pytest

from research.dq_pilot_gb10_runtime_v1 import (
    DQPilotRuntimeError, _load_pretrained_weights, _transfer_cpu_mapped_weights,
    _verify_cpu_mapped_weights,
)


SWITCH = 'HF_DEACTIVATE_ASYNC_LOAD'


@pytest.mark.parametrize('previous', [None, '0'])
def test_restores_loader_environment_after_failure(monkeypatch, tmp_path, previous):
    monkeypatch.delenv(SWITCH, raising=False)
    if previous is not None:
        monkeypatch.setenv(SWITCH, previous)

    def load(root, **kwargs):
        assert root == tmp_path
        assert kwargs == {'device_map': {'': 'cuda:0'}, 'use_safetensors': True}
        assert os.environ[SWITCH] == '1'
        raise RuntimeError('loader failed')

    with pytest.raises(RuntimeError, match='loader failed'):
        _load_pretrained_weights(load, tmp_path, sequential=True, device_map={'': 'cuda:0'}, use_safetensors=True)
    assert os.environ.get(SWITCH) == previous


def test_qwen_vl_shards_use_same_tensors_without_futures(monkeypatch, tmp_path):
    import torch
    import transformers
    from transformers import core_model_loading as loader

    assert transformers.__version__ == '5.9.0'
    model_type = transformers.Qwen2_5_VLForConditionalGeneration
    config = transformers.Qwen2_5_VLConfig(
        text_config=dict(vocab_size=64, hidden_size=32, intermediate_size=64, num_hidden_layers=1,
                         num_attention_heads=4, num_key_value_heads=2, bos_token_id=1, eos_token_id=2),
        vision_config=dict(depth=1, hidden_size=32, intermediate_size=64, num_heads=4, out_hidden_size=32,
                           patch_size=2, temporal_patch_size=2, window_size=8, fullatt_block_indexes=[0]),
        image_token_id=60, video_token_id=61, vision_start_token_id=62, vision_end_token_id=63,
        tie_word_embeddings=False,
    )
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(7)
        source = model_type(config).to(dtype=torch.bfloat16)
    source.save_pretrained(tmp_path, max_shard_size='4KB', safe_serialization=True)
    assert len(list(tmp_path.glob('model-*.safetensors'))) > 1
    monkeypatch.delenv(SWITCH, raising=False)
    spawn = loader.spawn_materialize

    def load(sequential, device_map):
        calls = []

        def traced(*args, **kwargs):
            job = spawn(*args, **kwargs)
            calls.append((isinstance(job, Future), callable(job)))
            return job

        with patch.object(loader, 'spawn_materialize', side_effect=traced):
            model = _load_pretrained_weights(model_type.from_pretrained, tmp_path, sequential=sequential,
                                             dtype=torch.bfloat16, device_map=device_map, attn_implementation='sdpa',
                                             use_safetensors=True, local_files_only=True)
        assert len(calls) > 1 and set(calls) == {(not sequential, sequential)}
        assert SWITCH not in os.environ
        return model

    baseline, sequential = load(False, {'': 'cpu'}), load(True, None)
    assert baseline.generation_config.to_dict() == sequential.generation_config.to_dict()
    a, b, expected = baseline.state_dict(), sequential.state_dict(), source.state_dict()
    assert a.keys() == b.keys() == expected.keys()
    for name, tensor in a.items():
        assert tensor.device.type == b[name].device.type == 'cpu'
        assert tensor.dtype == b[name].dtype == expected[name].dtype
        assert torch.equal(tensor, b[name]) and torch.equal(tensor, expected[name]), name
    assert getattr(sequential, 'hf_device_map', None) is None
    assert sequential.config._attn_implementation == 'sdpa'
    count = _verify_cpu_mapped_weights(sequential, tmp_path, torch.bfloat16)
    assert count == sum(1 for _ in sequential.parameters())
    with patch.object(sequential, 'to', return_value=sequential) as move:
        assert _transfer_cpu_mapped_weights(sequential, tmp_path, torch.bfloat16, 'cuda:0') == count
        move.assert_called_once_with('cuda:0', non_blocking=False)
    with patch.object(source, 'to') as move, pytest.raises(DQPilotRuntimeError, match='no respaldado'):
        _transfer_cpu_mapped_weights(source, tmp_path, torch.bfloat16, 'cuda:0')
    move.assert_not_called()
