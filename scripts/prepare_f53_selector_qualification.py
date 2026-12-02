#!/usr/bin/env python3
"""Prepara y verifica el contrato textual del selector F5.3 condicionado v2."""

import argparse
from hashlib import file_digest, sha256
from importlib.metadata import version
import json
import os
import subprocess
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".runtime/mvp-general-development"
CONTROL = BASE / "f53-e3-rows-offline-20261201/controls.json"
RUNTIME = BASE / "qwen-text-independent-offline-20261201/runtime.json"
FORMAT = "f53-conditioned-selection-enum-v1"
PACKAGES = ("torch", "transformers", "tokenizers", "lmformatenforcer", "interegular", "jsonschema", "safetensors")
LOCAL = {"local_files_only": True, "trust_remote_code": False}


def read(path):
    return json.loads(path.read_bytes())


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def binding(path):
    return {"path": str(path.resolve(strict=True)), "sha256": checksum(path)}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def paths():
    controls = read(CONTROL)
    sys.path[:0] = [str(ROOT), str(Path(__file__).parent), controls["native_root"]]
    from src import tfg_phase0

    tfg_phase0.__path__.extend(str(Path(controls[key]) / "src/tfg_phase0") for key in ("native_root", "pgx_root"))
    return Path(controls["checkpoint"])


def load_case(handoff):
    from backend.atlas_api.dialogue_refinement import refinement

    require(handoff["provenance"]["ground_truth_used"] is False, "El testimonio debe estar aislado de GT")
    return refinement(handoff)


def transcript_control(text):
    from src.tfg_phase0.osm_geometry_verifier import RefinementResult

    # Solo para comprobar el adaptador común en memoria. Nunca forma parte del paquete ejecutable.
    return RefinementResult(text, text, (), "E0", {}, tuple(f"control-{i}" for i in range(50)))


def prepare_selection(source, session_id):
    from backend.atlas_api.dialogue_refinement_conditioned import prepare_conditioned_extraction

    result = prepare_conditioned_extraction(source, session_id)
    require(result["route"] == "candidate_selection" and result["selection"],
            "El testimonio no requiere una selección semántica cubierta")
    require(all(len({option["row"] for option in group["options"].values()}) > 1
                for group in result["plan"]["proposals"]),
            "Todas las decisiones deben distinguir al menos dos extracciones materiales")
    return result


def selection_input(prepared):
    from scripts.prepare_dq_pilot52_visual import digest
    from src.tfg_phase0 import f53_hybrid as hybrid

    packet = prepared["selection"]
    schema = packet["schema"]
    groups = schema["required"]
    # Una salida compacta de un token por carácter más EOS cabe en este límite.
    # El ensayo comprueba también el testigo y la abstención con la tokenización efectiva.
    sample = hybrid.compact({key: max(schema["properties"][key]["enum"], key=len) for key in groups})
    maximum = 2 * len(sample) + 1
    return {
        "native_format": FORMAT, "prompt_version": prepared["version"], "prompt": packet["prompt"],
        "prompt_sha256": sha256(packet["prompt"].encode()).hexdigest(),
        "native_schema": schema, "native_schema_sha256": digest(schema),
        "selection_sha256": packet["sha256"], "generation": {"max_new_tokens": maximum},
    }


def validate_selection(raw, schema):
    from jsonschema import Draft202012Validator

    def unique_keys(pairs):
        values = dict(pairs)
        require(len(values) == len(pairs), "Grupo de selección duplicado")
        return values

    choices = json.loads(raw, object_pairs_hook=unique_keys)
    Draft202012Validator(schema).validate(choices)
    return choices


def token_inputs(tokenizer, inp):
    from scripts.dq_pilot32_e0_contract import GEN
    from scripts.qwen_gb10_ats_text import f53_static_cache_spec, f53_tokenization
    from scripts.qwen_gb10_supervised_text import F53_MAX_CACHE, F53_MAX_NEW
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize

    maximum = inp["generation"]["max_new_tokens"]
    config = {**GEN, "max_new_tokens": maximum}
    tokens, size = tokenize(tokenizer, {"prompt": inp["prompt"], "generation": config})
    cache = f53_static_cache_spec(size, maximum)
    require(0 < maximum <= F53_MAX_NEW and cache["max_cache_len"] <= min(F53_MAX_CACHE, GEN["context_tokens"]),
            "El selector excede el presupuesto F5.3 vigente")
    return config, tokens, cache, f53_tokenization(tokens, size)


def constraint(tokenizer, schema):
    from scripts.qwen_gb10_ats_text import decoder_module
    from transformers import PreTrainedTokenizerBase, tokenization_utils

    if not hasattr(tokenization_utils, "PreTrainedTokenizerBase"):
        tokenization_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
    return decoder_module().compact_prefix(tokenizer, schema)


def probe(checkpoint, inp, *, choice):
    import torch
    from transformers import AutoConfig, AutoTokenizer, GenerationMixin, StaticCache
    from scripts.f53_independent_runtime import installed_assets, worker_origins
    from scripts.qwen_gb10_ats_text import f53_parser_state
    from scripts.qwen_gb10_supervised_text import assets
    from src.tfg_phase0.f53_hybrid import compact

    runtime = read(RUNTIME)
    require(not torch.cuda.is_available() and not torch.cuda.is_initialized(), "CUDA debe quedar oculta")
    installed = installed_assets(runtime)
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, **LOCAL)
    config, tokens, cache, token_hash = token_inputs(tokenizer, inp)
    model_config = AutoConfig.from_pretrained(checkpoint, attn_implementation="sdpa", **LOCAL)
    require(cache["max_cache_len"] <= model_config.max_position_embeddings, "Capacidad KV insuficiente")
    static = StaticCache(config=model_config, max_cache_len=cache["max_cache_len"])
    require(static.get_max_cache_shape() == cache["max_cache_len"], "Caché estática divergente")

    class Preparation(GenerationMixin):
        main_input_name = "input_ids"
        dtype = torch.bfloat16

        def is_remote_code(self):
            return False

    preparation = Preparation()
    preparation.config = model_config
    ids, mask = tokens["input_ids"], tokens["attention_mask"]
    size = cache["input_tokens"]
    prefill = preparation.prepare_inputs_for_generation(
        ids, past_key_values=static, attention_mask=mask, position_ids=mask.long().cumsum(-1) - 1,
        is_first_iteration=True)
    capacity = cache["max_cache_len"]
    require(prefill["attention_mask"]["full_attention"].shape == (1, 1, size, capacity), "Máscara KV de prefill divergente")
    key = torch.zeros((1, model_config.num_key_value_heads, size, model_config.head_dim), dtype=torch.bfloat16)
    static.update(key, key, 0)
    ids = torch.cat((ids, ids[:, -1:]), dim=1)
    mask = torch.ones_like(ids)
    step = preparation.prepare_inputs_for_generation(
        ids, next_sequence_length=1, past_key_values=static, attention_mask=mask,
        position_ids=mask.long().cumsum(-1) - 1, is_first_iteration=False)
    require(step["position_ids"].item() == size and static.get_seq_length() == size
            and step["attention_mask"]["full_attention"].shape == (1, 1, 1, capacity)
            and step["attention_mask"]["full_attention"].sum().item() == size + 1,
            "Capacidad o máscara de continuación KV divergente")
    prompt = tokens["input_ids"][0].tolist()
    forbidden = {tokenizer.convert_tokens_to_ids(tag) for tag in ("<think>", "</think>")}
    eos = tokenizer.eos_token_id
    require(eos == 151645 and eos in config["eos_token_id"] and forbidden == {151667, 151668},
            "Tokenizer Qwen original divergente")
    schema = inp["native_schema"]

    def replay(raw):
        decoder = constraint(tokenizer, schema)
        prefix = list(prompt)
        ids = tokenizer.encode(raw, add_special_tokens=False)
        for token in ids:
            allowed = decoder(0, torch.tensor(prefix))
            require(not forbidden.intersection(allowed), "LMFE permite tokens de razonamiento")
            if token not in allowed:
                return False, len(ids) + 1
            prefix.append(token)
        state = f53_parser_state(decoder.token_enforcer, prompt, ids + [eos], eos, config["eos_token_id"])
        return state["parser_can_end"] and state["observed_eos_allowed"], len(ids) + 1

    groups = schema["required"]
    first = groups[0]
    invalid = {"empty": "{}", "partial": compact({key: "?" for key in groups[1:]}),
               "out_of_catalog": compact({**choice, first: "outside"}),
               "extra_key": compact({**choice, "extra": "?"}), "premature_eos": ""}
    witnesses = {"choice": compact(choice), "abstain": compact({key: "?" for key in groups})}
    observed = {}
    for kind, raw in witnesses.items():
        validate_selection(raw, schema)
        ok, count = replay(raw)
        require(ok and count <= config["max_new_tokens"], f"LMFE o presupuesto divergente: {kind}")
        observed[kind] = count
    for kind, raw in invalid.items():
        require(replay(raw)[0] is False, f"LMFE admitió {kind}")
    duplicate = '{' + ','.join([f'"{first}":"?"', f'"{first}":"?"']) + '}'
    try:
        validate_selection(duplicate, schema)
    except ValueError:
        pass
    else:
        raise ValueError("El contrato posterior aceptó un grupo duplicado")
    from scripts.qwen_gb10_ats_text import DECODER_CODE
    from research import dq_pilot56_host as host
    from research.dq_pilot53_supervisor import POLICY_SHA256

    files = {**assets(checkpoint), **installed}
    files[str(DECODER_CODE)] = checksum(DECODER_CODE)
    files[str(Path(__file__))] = checksum(Path(__file__))
    files[str(RUNTIME)] = checksum(RUNTIME)
    origins = worker_origins(runtime)["modules"]
    require(set(PACKAGES).issubset(origins) and not torch.cuda.is_initialized(),
            "Dependencias sin procedencia independiente o CUDA inicializada")
    return {"cache": cache, "input_ids_sha256": token_hash, "completion_tokens_including_eos": observed,
            "rejected": [*invalid, "duplicate_key_after_decode"], "origins": origins,
            "versions": {name: version(distribution) for name, distribution in {
                "torch": "torch", "transformers": "transformers", "tokenizers": "tokenizers",
                "lmformatenforcer": "lm-format-enforcer", "interegular": "interegular",
                "jsonschema": "jsonschema", "safetensors": "safetensors"}.items()},
            "assets": files, "dq56_policy_sha256": POLICY_SHA256,
            "isolation_sha256": checksum(host.isolation.CODE), "cpu_kv_prefill_and_write": True, "cuda_initialized": False,
            "model_loads": 0, "generation_calls": 0, "downloads": 0}


def offline():
    from backend.atlas_api.dialogue_refinement_conditioned import admit_conditioned_extraction, prepare_conditioned_extraction
    from src.tfg_phase0.f53_hybrid import compact

    session = "f53-selector-offline-control"
    positive = transcript_control(
        "No hay un puente. La calle Olmo no cruza la avenida Pino. Tal vez haya un edificio. "
        "Hay una plaza y una iglesia. Estoy junto a ella."
    )
    prepared = prepare_selection(positive, session)
    inp = selection_input(prepared)
    group, = inp["native_schema"]["required"]
    choice = {group: "2"}
    seal = inp["selection_sha256"]
    selected = admit_conditioned_extraction(positive, session, answer=compact(choice), selection_sha256=seal)
    require(selected["coverage_accredited"] and selected["status"] == "admitted", "Falla el control común")
    extraction = selected["audit"]["qwen"]["evidence"].extraction
    entities = {item["entity_id"]: item for item in extraction["entities"]}
    relation, = [row for row in extraction["relations"] if row["predicate"] == "next_to"]
    require(entities[relation["object_ids"][0]]["evidence"]["text"] == "una iglesia"
            and {n["target_kind"] for n in extraction["negations"]} == {"entity", "relation"}
            and any("Tal vez" in row["evidence"]["text"] for row in extraction["ambiguities"]),
            "El control alteró un referente, negación o incertidumbre")
    statuses = {}
    for name, raw, selected_hash, status in (
        ("unresolved", compact({group: "?"}), seal, "coverage_blocked"),
        ("out_of_catalog", compact({group: "3"}), seal, "invalid_selection"),
        ("wrong_seal", compact(choice), "0" * 64, "invalid_selection"),
    ):
        result = admit_conditioned_extraction(positive, session, answer=raw, selection_sha256=selected_hash)
        require(result["status"] == status and not result["decisions"] and not result["coverage_accredited"],
                "El rechazo global no se conservó")
        statuses[name] = status
    deterministic = prepare_conditioned_extraction(transcript_control("Estoy dentro de un parque."), session)
    blocked = prepare_conditioned_extraction(transcript_control("No lo veo."), session)
    require((deterministic["route"], blocked["route"]) == ("deterministic", "blocked")
            and deterministic["selection"] is blocked["selection"] is None, "Despacho F5.3 divergente")
    return {"contract": "f53-selector-offline-proof/v1", "fixture": "synthetic_contract_control",
            "qualification_input": False, "input": inp, "coverage": selected["coverage"],
            "common_validation": selected["audit"]["qwen"]["validation"], "dispositions": statuses,
            "deterministic_dispatch": True, "blocked_dispatch": True,
            **isolated_probe(inp, choice)}


def isolated_probe(inp, choice):
    runtime = read(RUNTIME)
    observed = subprocess.run([runtime["python"], "-IB", str(Path(__file__)), "--probe"],
                              input=json.dumps({"input": inp, "choice": choice}), text=True,
                              stdout=subprocess.PIPE, check=True, timeout=90)
    return json.loads(observed.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--offline-proof", type=Path)
    actions.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "" and os.environ.get("HF_HUB_OFFLINE") == "1"
            and os.environ.get("TRANSFORMERS_OFFLINE") == "1", "La preparación debe ejecutarse offline con CUDA oculta")
    checkpoint = paths()
    if args.probe:
        data = json.load(sys.stdin)
        print(json.dumps(probe(checkpoint, data["input"], choice=data["choice"])))
        return
    proof = offline()
    with args.offline_proof.open("x", encoding="utf-8") as stream:
        json.dump(proof, stream, ensure_ascii=False, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
