#!/usr/bin/env python3
"""Mide los menús de selección y verifica su gramática sin cargar el modelo."""

import json
import os
from pathlib import Path
from argparse import ArgumentParser

parser = ArgumentParser(description=__doc__)
parser.add_argument("audit", type=Path, help="Auditoría F5.3 con menús y tokenizador local")
args = parser.parse_args()

if os.environ.get("CUDA_VISIBLE_DEVICES") != "" or os.environ.get("HF_HUB_OFFLINE") != "1":
    raise ValueError("La sonda requiere CUDA oculta y trabajo local")

import torch
from jsonschema import Draft202012Validator
from lmformatenforcer import JsonSchemaParser
from transformers import AutoTokenizer, PreTrainedTokenizerBase, tokenization_utils


tokenization_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
audit = json.loads(args.audit.read_bytes())
tokenizer = AutoTokenizer.from_pretrained(audit["tokenizer_checkpoint"], local_files_only=True, trust_remote_code=False)
assert not torch.cuda.is_available() and not torch.cuda.is_initialized()


def allows(prompt, schema, output):
    from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn

    decoder = build_transformers_prefix_allowed_tokens_fn(tokenizer, JsonSchemaParser(schema))
    prefix = list(prompt)
    for token in tokenizer.encode(output, add_special_tokens=False):
        if token not in decoder(0, torch.tensor(prefix)):
            return False
        prefix.append(token)
    return tokenizer.eos_token_id in decoder(0, torch.tensor(prefix))


results = {}
for name, entry in audit["cases"].items():
    if "C_token_example" not in entry:
        continue
    packet = entry["C_token_example"]
    rendered = tokenizer.apply_chat_template([{"role": "user", "content": packet["prompt"]}],
                                              tokenize=False, add_generation_prompt=True, enable_thinking=False)
    prompt = tokenizer(rendered, truncation=False)["input_ids"]
    schema, answer = packet["schema"], packet["example_choice"]
    assert allows(prompt, schema, answer)
    example = json.loads(answer)
    reject = {name: "999" for name in example}
    assert not allows(prompt, schema, json.dumps(reject, separators=(",", ":")))
    assert not allows(prompt, schema, "{}")
    assert not allows(prompt, schema, json.dumps({"inventado": "1"}, separators=(",", ":")))
    partial = {name: value for name, value in list(example.items())[:-1]}
    assert not allows(prompt, schema, json.dumps(partial, separators=(",", ":")))
    abstain = packet.get("abstention", json.dumps(dict.fromkeys(example, "?"), separators=(",", ":")))
    assert allows(prompt, schema, abstain)
    assert Draft202012Validator(schema).is_valid(example)
    assert not Draft202012Validator(schema).is_valid(reject)
    tokens = len(tokenizer.encode(answer, add_special_tokens=False)) + 1
    results[name] = {"input_tokens": len(prompt), "witness_output_with_eos": tokens, "allowed": True,
                     "out_of_catalog_rejected": True, "empty_rejected": True, "partial_rejected": True,
                     "abstention_allowed": True, "abstention_tokens_with_eos": len(
                         tokenizer.encode(abstain, add_special_tokens=False)) + 1}

assert results and not torch.cuda.is_initialized()
print(json.dumps({"menu_probes": results, "model_loads": 0, "generation_calls": 0}, indent=2))
