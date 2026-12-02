"""Sonda sintética BF16/SDPA: jamás carga pesos oficiales ni responde al caso Q1."""
import argparse
import json
from pathlib import Path
import tempfile

from research.dq_pilot_cpu_resident import deny_sockets, forbid_cuda_init, verify_sandbox
from research.dq_pilot_gb10_runtime_v1 import GENERATION, _load_pretrained_weights
from scripts.check_dq_pilot53_processor import check_checkpoint_files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkpoint', type=Path, required=True)
    args = parser.parse_args()
    verify_sandbox()
    deny_sockets()
    check_checkpoint_files(args.checkpoint)
    import torch
    forbid_cuda_init(torch)
    from PIL import Image
    from transformers import AutoProcessor, Qwen2_5_VLConfig, Qwen2_5_VLForConditionalGeneration

    processor = AutoProcessor.from_pretrained(args.checkpoint, local_files_only=True)
    config = Qwen2_5_VLConfig(
        text_config=dict(vocab_size=152064, hidden_size=64, intermediate_size=128, num_attention_heads=2,
                         num_key_value_heads=1, num_hidden_layers=2, rope_scaling={'mrope_section':[4,6,6], 'rope_type':'default'}),
        vision_config=dict(depth=2, hidden_size=64, intermediate_size=128, num_heads=2, out_hidden_size=64,
                           fullatt_block_indexes=[1], window_size=112, patch_size=14, temporal_patch_size=2, spatial_merge_size=2),
        image_token_id=151655, video_token_id=151656, vision_start_token_id=151652, vision_end_token_id=151653,
        tie_word_embeddings=False,
    )
    # Mismos tokens especiales del config superior oficial, no una suposición del fixture.
    official = json.loads((args.checkpoint/'config.json').read_bytes())
    for name in ('image_token_id', 'video_token_id', 'vision_start_token_id', 'vision_end_token_id'):
        setattr(config, name, official[name])
    torch.set_num_threads(2)
    torch.manual_seed(1)
    with tempfile.TemporaryDirectory() as fixture:
        model = Qwen2_5_VLForConditionalGeneration(config).to(dtype=torch.bfloat16).eval()
        model.save_pretrained(fixture)
        del model
        model, info = _load_pretrained_weights(Qwen2_5_VLForConditionalGeneration.from_pretrained, fixture,
            sequential=True, device_map=None, dtype=torch.bfloat16, attn_implementation='sdpa',
            local_files_only=True, use_safetensors=True, output_loading_info=True)
        assert not any(info.get(key) for key in ('missing_keys', 'unexpected_keys', 'mismatched_keys', 'error_msgs'))
        assert all(p.dtype == torch.bfloat16 and p.device.type == 'cpu' for p in model.parameters())
        pictures = [Image.new('RGB', (56, 56), (n*40, 0, 255)) for n in range(4)]
        inputs = processor.apply_chat_template([{'role':'user', 'content':[
            *({'type':'image', 'image':image} for image in pictures), {'type':'text', 'text':'Synthetic test'}]}],
            tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors='pt')
        for picture in pictures:
            picture.close()
        assert inputs.image_grid_thw.shape == (4, 3) and all(t.device.type == 'cpu' for t in inputs.values())
        from torch.utils._python_dispatch import TorchDispatchMode
        operators = set()
        class Ops(TorchDispatchMode):
            def __torch_dispatch__(self, func, types, args=(), kwargs=None):
                name = str(func)
                if any(term in name for term in ('conv', 'scaled_dot_product', 'index', 'mm', 'cat', 'norm', 'masked_scatter')):
                    operators.add(name)
                return func(*args, **(kwargs or {}))

        for _ in range(3):
            with torch.inference_mode(), Ops():
                out = model.generate(**inputs, max_new_tokens=3, min_new_tokens=3, do_sample=False,
                    num_beams=1, repetition_penalty=1.05, eos_token_id=GENERATION['eos_token_ids'],
                    pad_token_id=GENERATION['pad_token_id'], use_cache=True, return_dict_in_generate=True)
            assert out.sequences.device.type == 'cpu' and out.sequences.shape[1] == inputs.input_ids.shape[1]+3
            cached = [tensor for layer in out.past_key_values.layers for tensor in (layer.keys,layer.values)]
            assert cached and all(t.device.type == 'cpu' and t.dtype == torch.bfloat16 for t in cached)
            del out, cached
        assert any('scaled_dot_product' in name for name in operators) and any('conv' in name for name in operators), sorted(operators)
        print(json.dumps(dict(status='SYNTHETIC_PASS', torch=torch.__version__, cpu_features=torch.backends.cpu.get_cpu_capability(),
            operators=sorted(operators), cache_dtype='torch.bfloat16', image_grid=inputs.image_grid_thw.tolist(),
            generate_calls=3, generated_tokens_per_call=3, cuda_initialized=torch.cuda.is_initialized(), official_weights_loaded=False)))


if __name__ == '__main__':
    main()
