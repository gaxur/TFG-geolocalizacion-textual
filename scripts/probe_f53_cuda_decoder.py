#!/usr/bin/env python3
"""Prueba el decodificador y la caché F5.3 con CUDA oculta y sin inferencia."""

import argparse
import json
from pathlib import Path
import sys


def probe(native, checkpoint, packet):
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root), str(native)]
    from src import tfg_phase0

    tfg_phase0.__path__.append(str(native / "src/tfg_phase0"))
    import torch
    from transformers import AutoConfig, AutoTokenizer, GenerationMixin, PreTrainedTokenizerBase, StaticCache
    import transformers.tokenization_utils as tokenizer_utils
    from scripts.dq_pilot32_e0_contract import GEN
    from scripts.qwen_gb10_ats_text import decoder_module, f53_parser_state, f53_static_cache_spec, f53_tokenization
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize

    if not hasattr(tokenizer_utils, "PreTrainedTokenizerBase"):
        tokenizer_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
    assert not torch.cuda.is_initialized() and not torch.cuda.is_available()
    inp = packet["extraction"]
    maximum = inp["generation"]["max_new_tokens"]
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    config = {**GEN, "max_new_tokens": maximum}
    inputs, size = tokenize(tokenizer, {"prompt": inp["prompt"], "generation": config})
    prompt = inputs["input_ids"][0].tolist()
    spec = f53_static_cache_spec(size, maximum)
    assert spec["max_cache_len"] <= 2139
    constraint = decoder_module().compact_prefix(tokenizer, inp["native_schema"])
    eos = constraint.token_enforcer.eos_token_id
    assert eos == 151645 and eos in config["eos_token_id"]

    def replay(raw):
        prefix = list(prompt)
        accepted = []
        ids = tokenizer.encode(raw, add_special_tokens=False)
        for token in ids:
            if token not in constraint(0, torch.tensor(prefix)):
                break
            accepted.append(token)
            prefix.append(token)
        completed = len(accepted) == len(ids)
        state = f53_parser_state(constraint.token_enforcer, prompt, accepted + [eos], eos, config["eos_token_id"])
        return {**state, "all_tokens_allowed": completed, "accepted_tokens": len(accepted), "tokens": len(ids)}

    valid = replay(packet["cases"]["valid"])
    assert valid["all_tokens_allowed"] and valid["parser_can_end"] and valid["observed_eos_allowed"]
    assert valid["tokens"] + 1 <= maximum
    rejected = {key: replay(raw) for key, raw in packet["cases"].items() if key != "valid"}
    assert not rejected["incomplete"]["parser_can_end"] and not rejected["incomplete"]["observed_eos_allowed"]
    assert all(not (v["all_tokens_allowed"] and v["observed_eos_allowed"]) for v in rejected.values())
    assert not f53_parser_state(constraint.token_enforcer, prompt, [], None, config["eos_token_id"])["parser_can_end"]

    model_config = AutoConfig.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False,
                                              attn_implementation="sdpa")
    cache = StaticCache(config=model_config, max_cache_len=spec["max_cache_len"])

    class Preparation(GenerationMixin):
        main_input_name = "input_ids"
        config = model_config
        dtype = torch.bfloat16

        def is_remote_code(self):
            return False

    def prepare(ids, mask, step=None):
        return Preparation().prepare_inputs_for_generation(
            ids, next_sequence_length=step, past_key_values=cache, attention_mask=mask,
            position_ids=mask.long().cumsum(-1) - 1, is_first_iteration=step is None,
        )

    prefill = prepare(inputs["input_ids"], inputs["attention_mask"])
    capacity = spec["max_cache_len"]
    assert prefill["attention_mask"]["full_attention"].shape == (1, 1, size, capacity)
    assert prefill["attention_mask"]["full_attention"][0, 0, -1].sum() == size
    k = torch.zeros((1, model_config.num_key_value_heads, size, model_config.head_dim), dtype=torch.bfloat16)
    cache.update(k, k, 0)
    next_ids = torch.cat((inputs["input_ids"], torch.tensor([[tokenizer.encode("{", add_special_tokens=False)[0]]])), dim=1)
    step = prepare(next_ids, torch.ones_like(next_ids), 1)
    assert step["position_ids"].item() == size and cache.get_seq_length() == size
    assert step["attention_mask"]["full_attention"].shape == (1, 1, 1, capacity)
    assert step["attention_mask"]["full_attention"].sum() == size + 1
    return {"contract": "atlas-f53-cuda-decoder-probe/v1", "prompt_sha256": inp["prompt_sha256"],
            "native_schema_sha256": inp["native_schema_sha256"], "max_new_tokens": maximum,
            "cache": spec, "input_ids_sha256": f53_tokenization(inputs, size), "decode_position": size,
            "decoder_eos_token_id": eos, "transformers_eos_ids": config["eos_token_id"],
            "worker_forbidden_token_ids": [tokenizer.convert_tokens_to_ids(token) for token in ("<think>", "</think>")],
            "valid": valid, "rejected": {name: True for name in rejected}, "rejection_detail": rejected,
            "python": sys.executable, "cuda_initialized": torch.cuda.is_initialized(), "model_loads": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("native", "checkpoint", "packet"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    print(json.dumps(probe(args.native, args.checkpoint, json.loads(args.packet.read_bytes())), ensure_ascii=False))
