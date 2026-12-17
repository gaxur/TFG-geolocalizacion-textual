#!/usr/bin/env python3
"""Reproduce máscaras LMFE y caché del worker F5.3 con CUDA oculta y sin pesos."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from time import perf_counter


ROOT = Path(__file__).resolve().parents[4]


def main(path):
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "" or os.environ.get("HF_HUB_OFFLINE") != "1":
        raise ValueError("La sonda requiere CUDA oculta y HF_HUB_OFFLINE=1")
    contents = path.read_bytes()
    packet = json.loads(contents)
    sys.path[:0] = [packet["native_root"], str(ROOT)]
    from src import tfg_phase0

    tfg_phase0.__path__.extend((str(ROOT / "src/tfg_phase0"), str(Path(packet["pgx_root"]) / "src/tfg_phase0")))
    import torch
    from transformers import AutoConfig, AutoTokenizer, GenerationMixin, StaticCache
    from scripts.dq_pilot32_e0_contract import GEN
    from scripts.qwen_gb10_ats_text import (
        f53_constraint, f53_json_status, f53_parser_state, f53_static_cache_spec, f53_tokenization,
    )
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
    from src.tfg_phase0 import f53_budgeted_contract as contract

    assert not torch.cuda.is_available() and not torch.cuda.is_initialized()
    tokenizer = AutoTokenizer.from_pretrained(packet["checkpoint"], local_files_only=True, trust_remote_code=False)
    eos = tokenizer.eos_token_id
    forbidden = {tokenizer.convert_tokens_to_ids(tag) for tag in ("<think>", "</think>")}
    assert eos == 151645 and eos in GEN["eos_token_id"]
    assert forbidden == {151667, 151668}

    def context(prompt, maximum=768):
        return tokenize(tokenizer, {"prompt": prompt, "generation": {**GEN, "max_new_tokens": maximum}})

    def check_next(decoder, ids):
        allowed = decoder(0, torch.tensor(ids))
        assert not forbidden.intersection(allowed)
        return allowed

    def replay(plan, raw):
        before = perf_counter()
        decoder = f53_constraint(tokenizer, plan)
        inputs, _ = context(plan["prompt"])
        prompt = inputs["input_ids"][0].tolist()
        ids = tokenizer.encode(raw, add_special_tokens=False)
        prefix = list(prompt)
        for token in ids:
            if token not in check_next(decoder, prefix):
                break
            prefix.append(token)
        seen = prefix[len(prompt):]
        state = f53_parser_state(decoder.token_enforcer, prompt, seen + [eos], eos, GEN["eos_token_id"])
        return {**state, "tokens": len(ids), "accepted_tokens": len(seen),
                "all_tokens_allowed": len(seen) == len(ids), "offline_replay_seconds": perf_counter() - before}

    controls = packet["controls"]
    valid = {}
    comparison = {}
    for name, row in controls.items():
        plan = row["plan"]
        replayed = replay(plan, row["wire"])
        assert replayed["all_tokens_allowed"] and replayed["observed_eos_allowed"], (name, replayed)
        assert f53_json_status(row["wire"], plan["native_schema"], inp=plan)["json_validation"] == "valid", name
        valid[name] = replayed
        comparison[name] = {
            format_name: {"input_tokens": context(variant["prompt"])[1],
                      "output_tokens_with_eos": 1 + len(tokenizer.encode(variant["wire"], add_special_tokens=False)),
                      "cross_references": variant["cross_references"]}
            for format_name, variant in row["variants"].items()
        }

    e3 = controls["e3"]
    plan = e3["plan"]
    maximum = plan["generation"]["max_new_tokens"]
    inputs, size = context(plan["prompt"], maximum)
    prompt = inputs["input_ids"][0].tolist()
    decoder = f53_constraint(tokenizer, plan)
    assert eos not in check_next(decoder, prompt)
    rejected = {"premature_eos": True}
    checks = ("missing_negation", "missing_uncertainty", "missing_participant", "legacy_v7",
              "legacy_v6", "legacy_v5", "empty", "incomplete", "invented_predicate")
    for name in checks:
        case = packet["rejected"][name]
        observed = replay(controls[case["case"]]["plan"], case["wire"])
        assert not (observed["all_tokens_allowed"] and observed["observed_eos_allowed"]), (name, observed)
        rejected[name] = True
    rejected.update(missing_n=rejected["missing_negation"], empty_n=rejected["missing_negation"],
                    missing_a=rejected["missing_uncertainty"], empty_a=rejected["missing_uncertainty"])
    aborted = replay(plan, packet["rejected"]["unresolved"]["wire"])
    assert aborted["observed_eos_allowed"] and aborted["all_tokens_allowed"]
    assert f53_json_status(packet["rejected"]["unresolved"]["wire"], plan["native_schema"],
                           inp=plan)["json_error_code"] == "unresolved_negation"

    char_ids = {}
    for char in '0123456789abcdefghijklmnopqrstuvwxyz!"-,:[]{}_@':
        (token,) = tokenizer.encode(char, add_special_tokens=False)
        assert tokenizer.decode([token]) == char
        char_ids[char] = token
    prefix = list(prompt)

    def emit(value):
        for char in value:
            token = char_ids[char]
            assert token in check_next(decoder, prefix), (char, tokenizer.decode(prefix[len(prompt):]))
            prefix.append(token)

    document = json.loads(e3["wire"])
    lead = {field: document[field] for field in ("n", "a")}
    emit(json.dumps(lead, separators=(",", ":"))[:-1] + ',"e":[')
    count = 0
    while char_ids["," if count else '"'] in check_next(decoder, prefix):
        emit(("," if count else "") + f'"f@{count + 1}"')
        count += 1
    emit('],"t":[],"r":[],"o":[],"z":"')
    allowed = check_next(decoder, prefix)
    assert char_ids["x"] in allowed and char_ids["c"] not in allowed
    emit('x"}')
    dense = tokenizer.decode(prefix[len(prompt):])
    assert len(prefix) - len(prompt) + 1 <= maximum and eos in check_next(decoder, prefix)
    assert f53_json_status(dense, plan["native_schema"], inp=plan)["json_error_code"] == "budget_overflow"
    overflow = {"forced": True, "eos_allowed": True, "tokens_with_eos": len(prefix) - len(prompt) + 1, "rows": count}

    cache = f53_static_cache_spec(size, maximum)
    budgets = {}
    for limit in (128, 192, 256, 512, maximum):
        trial = {**plan, "generation": {**plan["generation"], "max_new_tokens": limit},
                 "native_schema": contract.schema_for(plan["native_base_schema"], plan["native_observations"],
                                                      limit, native_format=plan["native_format"])}
        try:
            observed = replay(trial, e3["wire"])
        except ValueError as error:
            assert str(error) == "Las obligaciones literales no caben en el presupuesto F5.3"
            accepted = False
        else:
            accepted = observed["all_tokens_allowed"] and observed["observed_eos_allowed"]
            if accepted:
                assert observed["tokens"] + 1 <= limit
        budgets[limit] = {"witness_allowed": accepted, "kv_positions": size + limit}
    assert not budgets[128]["witness_allowed"] and budgets[maximum]["witness_allowed"]

    config = AutoConfig.from_pretrained(packet["checkpoint"], local_files_only=True, trust_remote_code=False,
                                        attn_implementation="sdpa")
    capacity = cache["max_cache_len"]
    static = StaticCache(config=config, max_cache_len=capacity)

    class Preparation(GenerationMixin):
        main_input_name = "input_ids"
        dtype = torch.bfloat16

        def is_remote_code(self):
            return False

    preparation = Preparation()
    preparation.config = config
    ids, mask = inputs["input_ids"], inputs["attention_mask"]
    first = preparation.prepare_inputs_for_generation(
        ids, past_key_values=static, attention_mask=mask, position_ids=mask.long().cumsum(-1) - 1,
        is_first_iteration=True)
    assert first["attention_mask"]["full_attention"].shape == (1, 1, size, capacity)
    key = torch.zeros((1, config.num_key_value_heads, size, config.head_dim), dtype=torch.bfloat16)
    static.update(key, key, 0)
    ids = torch.cat((ids, torch.tensor([[char_ids["{"]]])), dim=1)
    mask = torch.ones_like(ids)
    step = preparation.prepare_inputs_for_generation(
        ids, next_sequence_length=1, past_key_values=static, attention_mask=mask,
        position_ids=mask.long().cumsum(-1) - 1, is_first_iteration=False)
    assert step["position_ids"].item() == size and static.get_seq_length() == size
    assert step["attention_mask"]["full_attention"].shape == (1, 1, 1, capacity)
    assert step["attention_mask"]["full_attention"].sum() == size + 1
    assert not torch.cuda.is_initialized()
    return {
        "contract": "atlas-f53-self-contained-decoder-probe/v1",
        "controls_sha256": sha256(contents).hexdigest(),
        "prompt_sha256": plan["prompt_sha256"], "native_schema_sha256": plan["native_schema_sha256"],
        "max_new_tokens": maximum, "cache": cache, "input_ids_sha256": f53_tokenization(inputs, size),
        "valid": valid["e3"], "valid_controls": valid, "rejected": rejected, "abort": aborted,
        "comparison": comparison, "overflow": overflow, "budget_checks": budgets, "decoder_eos_token_id": eos,
        "environment": sys.executable,
        "versions": {name: version(name) for name in ("torch", "transformers", "lm-format-enforcer")},
        "cuda_initialized": False, "model_loads": 0, "generation_calls": 0,
    }


if __name__ == "__main__":
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("controls", type=Path)
    print(json.dumps(main(arguments.parse_args().controls), ensure_ascii=False))
