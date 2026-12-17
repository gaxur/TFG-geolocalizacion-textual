#!/usr/bin/env python3
"""Compara dos prefills sintéticos Qwen2.5-VL sin cargar pesos de producción."""

import argparse
from hashlib import sha256
import json
import resource
from time import perf_counter

import torch
from transformers import Qwen2_5_VLConfig, Qwen2_5_VLForConditionalGeneration


def digest(tensor):
    return sha256(tensor.detach().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()


def capture_probe(*, block, padding, verify_masks):
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    torch.set_default_dtype(torch.bfloat16)
    torch.manual_seed(1201)
    config = Qwen2_5_VLConfig(
        image_token_id=90, video_token_id=91, vision_start_token_id=92, vision_end_token_id=93,
        text_config={
            "hidden_size": 64, "intermediate_size": 128, "head_dim": 16,
            "num_attention_heads": 4, "num_key_value_heads": 2, "num_hidden_layers": 2,
            "vocab_size": 128, "pad_token_id": 0, "bos_token_id": 1, "eos_token_id": 127,
            "rope_scaling": {"rope_type": "default", "mrope_section": [4, 2, 2]},
        },
        vision_config={
            "depth": 2, "fullatt_block_indexes": [1], "hidden_size": 32, "intermediate_size": 48,
            "num_heads": 4, "out_hidden_size": 64, "patch_size": 2, "temporal_patch_size": 2,
            "spatial_merge_size": 2, "window_size": 8, "in_channels": 3,
        },
    )
    config._attn_implementation = "sdpa"
    model = Qwen2_5_VLForConditionalGeneration(config).eval()
    language = model.model.language_model
    assert language.config._attn_implementation == model.model.visual.config._attn_implementation == "sdpa"
    assert all(param.dtype == torch.bfloat16 and param.device.type == "cpu" for param in model.parameters())

    length = 3236
    tokens = torch.randint(5, 85, (1, length))
    tokens[:, :padding] = 0
    # Nueve imágenes. Dos tramos de tokens visuales cruzan fronteras de 512 tokens.
    for start in (127, 510, 777, 1011, 1337, 1780, 2046, 2510, 2750):
        tokens[:, start - 1] = 92
        tokens[:, start:start + 4] = 90
        tokens[:, start + 4] = 93
    attention = tokens.ne(0).long()
    inputs = dict(
        input_ids=tokens, attention_mask=attention, mm_token_type_ids=tokens.eq(90).long(),
        image_grid_thw=torch.tensor([[1, 4, 4]] * 9),
        pixel_values=torch.randn((9 * 16, 24), dtype=torch.float32),
    )
    trace = {"vision": [], "positions": [], "fused_embeddings": [], "decode_cache_lengths": [],
             "prefill_cache_lengths": [], "mask_max_bytes": 0, "mlp_projection_max_bytes": 0,
             "all_masks_exact": True if verify_masks else None, "prefill_seconds": None}
    saved_cache = []
    original = language.forward

    def audit_mask(_module, args, kwargs):
        cache = kwargs["past_key_values"]
        count = args[0].shape[1]
        start = cache.get_seq_length(0)
        end = start + count
        mask = kwargs["attention_mask"]
        if mask is not None:
            trace["mask_max_bytes"] = max(trace["mask_max_bytes"], mask.numel() * mask.element_size())
        if not verify_masks:
            return
        query = torch.arange(start, end)
        keys = torch.arange(end)
        permitted = keys[None, :] <= query[:, None]
        permitted[:, :padding] = False
        if mask is None:
            # SDPA utiliza una máscara causal implícita en el bloque inicial.
            observed = permitted if start == 0 and padding == 0 else torch.ones_like(permitted)
        else:
            observed = mask[0, 0].bool() if mask.dtype == torch.bool else mask[0, 0].eq(0)
        trace["all_masks_exact"] &= torch.equal(observed[query >= padding], permitted[query >= padding])

    def audit_mlp(_module, _args, output):
        trace["mlp_projection_max_bytes"] = max(
            trace["mlp_projection_max_bytes"], output.numel() * output.element_size(),
        )

    def first_or_decode(**kwargs):
        embeddings = kwargs["inputs_embeds"]
        positions = kwargs["position_ids"]
        cache = kwargs["past_key_values"]
        if trace["prefill_seconds"] is not None:
            trace["positions"].append(digest(positions))
            result = original(**kwargs)
            trace["decode_cache_lengths"].append(result.past_key_values.get_seq_length())
            return result
        trace["positions"].append(digest(positions))
        trace["fused_embeddings"].append(digest(embeddings))
        assert embeddings.shape[:2] == tokens.shape and positions.shape == (4, 1, length)
        assert cache.get_seq_length() == 0 and kwargs["use_cache"]
        started = perf_counter()
        for start in range(0, length, block or length):
            end = min(start + (block or length), length)
            assert all(cache.get_seq_length(layer) == start for layer in range(len(language.layers)))
            result = original(**{
                **kwargs, "inputs_embeds": embeddings[:, start:end], "position_ids": positions[..., start:end],
                "attention_mask": kwargs["attention_mask"][:, :end], "past_key_values": cache,
            })
            cache = result.past_key_values
            assert all(cache.get_seq_length(layer) == end for layer in range(len(language.layers)))
            trace["prefill_cache_lengths"].append(end)
        trace["prefill_seconds"] = perf_counter() - started
        # generate pide logits_to_keep=1. Solo el estado final llega a lm_head.
        trace["prefill_past_kv"] = [digest(item) for layer in cache.layers for item in (layer.keys, layer.values)]
        saved_cache.extend(item.detach().float().clone() for layer in cache.layers
                           for item in (layer.keys, layer.values))
        return result

    language.forward = first_or_decode
    handles = [
        model.model.visual.register_forward_hook(lambda _m, _a, out: trace["vision"].append(
            digest(torch.cat(out.pooler_output, dim=0)) if isinstance(out.pooler_output, (tuple, list))
            else digest(out.pooler_output))),
        language.layers[0].register_forward_pre_hook(audit_mask, with_kwargs=True),
        language.layers[0].mlp.gate_proj.register_forward_hook(audit_mlp),
    ]
    rss_before_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    with torch.inference_mode():
        result = model.generate(**inputs, use_cache=True, do_sample=False, max_new_tokens=4,
                                pad_token_id=0, eos_token_id=None, logits_to_keep=1,
                                return_dict_in_generate=True, output_scores=True)
    for handle in handles:
        handle.remove()
    trace.update(
        tokens=result.sequences[:, length:].tolist(), rope_delta=model.model.rope_deltas.tolist(),
        before_rss_kib=rss_before_kib,
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        torch_version=torch.__version__,
        cuda_initialized=torch.cuda.is_initialized(),
    )
    return trace, torch.stack(result.scores).float(), torch.stack(saved_cache)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--block", type=int, choices=(0, 512), required=True)
    parser.add_argument("--padding", type=int, choices=(0, 4), required=True)
    parser.add_argument("--tensors", required=True)
    parser.add_argument("--verify-masks", action="store_true")
    args = parser.parse_args()
    trace, logits, cache = capture_probe(block=args.block, padding=args.padding, verify_masks=args.verify_masks)
    torch.save({"logits": logits, "cache": cache}, args.tensors)
    print(json.dumps(trace, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
