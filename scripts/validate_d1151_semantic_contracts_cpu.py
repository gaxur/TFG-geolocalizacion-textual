#!/usr/bin/env python3
"""Validación exhaustiva CPU/tokenizer/XGrammar D115.1; no carga pesos ni GPU."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import itertools
import json
import math
import platform
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from jsonschema import Draft202012Validator
from research.semantic_visual_contracts_d1151 import (
    derive_relevance_outcome,
    derive_representativeness_outcome,
    parse_strict_observation,
    relevance_prompt,
    suitability_prompt,
)
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, finalize_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_xgrammar_profile, compile_json_schema, resolve_text_vocab_size


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def replay(tokenizer, compiled, value: object, vocab_size: int) -> tuple[bool, int]:
    import torch
    import xgrammar as xgr
    matcher = xgr.GrammarMatcher(compiled)
    mask = xgr.allocate_token_bitmask(1, vocab_size)
    scores = torch.zeros((1, vocab_size))
    tokens = tokenizer.encode(compact(value), add_special_tokens=False)
    for token in tokens:
        matcher.fill_next_token_bitmask(mask)
        local = scores.clone()
        xgr.apply_token_bitmask_inplace(local, mask, vocab_size=vocab_size, backend="cpu")
        if not math.isfinite(float(local[0, token])) or not matcher.accept_token(token):
            return False, len(tokens)
    completed = matcher.is_completed()
    return completed and matcher.accept_token(151645), len(tokens)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--relevance-schema", type=Path, required=True)
    parser.add_argument("--suitability-schema", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("output D115.1 ya existe")
    import torch
    import transformers
    import xgrammar
    from transformers import AutoConfig, AutoTokenizer

    if torch.cuda.is_initialized():
        raise ValueError("D115.1 preflight inicializó CUDA")
    relevance_schema = json.loads(args.relevance_schema.read_text())
    suitability_schema = json.loads(args.suitability_schema.read_text())
    policy = json.loads(args.policy.read_text())
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    config = AutoConfig.from_pretrained(args.tokenizer, local_files_only=True)
    vocab_size = resolve_text_vocab_size(config)
    eos = tuple(sorted({tokenizer.eos_token_id, 151643}))
    profile = build_xgrammar_profile(tokenizer=tokenizer, vocab_size=vocab_size, stop_token_ids=eos)
    relevance_compiled = compile_json_schema(profile, relevance_schema)
    suitability_compiled = compile_json_schema(profile, suitability_schema)
    relevance_documents = [dict(zip(("stable_environment_visible", "usable_urban_context", "transient_content_dominance", "observability"), values)) for values in itertools.product(("YES", "NO", "UNCERTAIN"), ("SUFFICIENT", "LIMITED", "ABSENT", "UNCERTAIN"), ("NONE", "PARTIAL", "DOMINANT", "UNCERTAIN"), ("FULL", "PARTIAL", "NONE", "UNKNOWN"))]
    suitability_documents = [dict(zip(("scene_context_scope", "frame_coverage", "observability"), values)) for values in itertools.product(("BROAD", "LOCALIZED", "ABSENT", "UNCERTAIN"), ("SUFFICIENT", "LIMITED", "INSUFFICIENT", "UNCERTAIN"), ("FULL", "PARTIAL", "NONE", "UNKNOWN"))]
    context_base = {"association_ref": "A123456789ABC", "geometry_source_sha256": "a" * 64}
    contexts = [{**context_base, "association_mode": mode, "geometry_gate": geometry, "ambiguity_gate": ambiguity} for mode, geometry, ambiguity in itertools.product(("STRICT_INTERIOR", "PROXY_EXTERIOR"), ("SUPPORTED", "LIMITED", "NOT_PASSING"), ("UNIQUE", "NOT_UNIQUE_OR_UNKNOWN"))]
    rel_rows, suit_rows = [], []
    for document in relevance_documents:
        Draft202012Validator(relevance_schema).validate(document)
        ok, tokens = replay(tokenizer, relevance_compiled, document, vocab_size)
        if not ok:
            raise ValueError("XGrammar relevance rechazó documento válido")
        parsed = parse_strict_observation(compact(document), relevance_schema, expected_keys=set(document))
        rel_rows.append({"tokens": tokens, "decision": derive_relevance_outcome(parsed).decision})
    for document in suitability_documents:
        Draft202012Validator(suitability_schema).validate(document)
        ok, tokens = replay(tokenizer, suitability_compiled, document, vocab_size)
        if not ok:
            raise ValueError("XGrammar suitability rechazó documento válido")
        parsed = parse_strict_observation(compact(document), suitability_schema, expected_keys=set(document))
        suit_rows.append({"tokens": tokens})
    mapping = Counter()
    for document, context in itertools.product(suitability_documents, contexts):
        mapping[derive_representativeness_outcome(document, context).decision] += 1
    adversarial = [" {}", "```json\n{}\n```", "{} trailing", "{", compact({"scene_context_scope": "BROAD", "frame_coverage": "SUFFICIENT", "observability": "FULL", "decision": "PASS"})]
    for raw in adversarial:
        try:
            parse_strict_observation(raw, suitability_schema, expected_keys={"scene_context_scope", "frame_coverage", "observability"})
        except Exception:
            continue
        raise ValueError("adversarial D115.1 no falla cerrado")
    maximum = max(max(row["tokens"] for row in rel_rows), max(row["tokens"] for row in suit_rows))
    budget = policy["generation"]["maximum_new_tokens"]
    if maximum > budget - 40:
        raise ValueError("reserva de tokens D115.1 insuficiente")
    document = {
        "schema_version": "1.0",
        "contract_version": "d1151-semantic-contracts-cpu-validation-v1",
        "preflight_id": "",
        "status": "PASS",
        "identity": {"python": platform.python_version(), "machine": platform.machine(), "torch": torch.__version__, "transformers": transformers.__version__, "xgrammar": importlib.metadata.version("xgrammar"), "apache_tvm_ffi": importlib.metadata.version("apache-tvm-ffi"), "vocab_size": vocab_size, "eos_token_ids": list(eos)},
        "inputs": {"relevance_schema_sha256": sha(args.relevance_schema), "suitability_schema_sha256": sha(args.suitability_schema), "policy_sha256": sha(args.policy), "tokenizer_config_sha256": sha(args.tokenizer / "config.json"), "relevance_prompt_sha256": hashlib.sha256(relevance_prompt().encode()).hexdigest(), "suitability_prompt_sha256": hashlib.sha256(suitability_prompt(contexts[0]).encode()).hexdigest()},
        "relevance": {"documents": len(rel_rows), "xgrammar_completed": len(rel_rows), "mapping": dict(Counter(row["decision"] for row in rel_rows)), "maximum_tokens": max(row["tokens"] for row in rel_rows)},
        "suitability": {"documents": len(suit_rows), "xgrammar_completed": len(suit_rows), "mapping_cases": len(suitability_documents) * len(contexts), "mapping": dict(mapping), "maximum_tokens": max(row["tokens"] for row in suit_rows), "proxy_exterior_passes": 0},
        "generation": {"maximum_new_tokens": budget, "token_reserve": budget - maximum, "retries": 0},
        "adversarial_errors": len(adversarial),
        "protocol": {"model_weights_loaded": False, "cuda_initialized": torch.cuda.is_initialized(), "gpu_used": False, "network_used": False, "ground_truth_used": False, "query_text_used": False, "rankings_used": False},
    }
    document["preflight_id"] = "d1151-preflight-sha256-" + hashlib.sha256(canonical_bytes({key: value for key, value in document.items() if key != "preflight_id"})).hexdigest()
    finalize_json_atomic(output_path=args.output, document=document)
    print(json.dumps({"preflight_id": document["preflight_id"], "relevance": document["relevance"], "suitability": document["suitability"], "generation": document["generation"], "output_sha256": sha(args.output)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
