#!/usr/bin/env python3
"""Seal a new ordinary E0 packet from the frozen synthetic validation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import prepare_f53_selector_qualification as preparation

PARENT_SHA = "e0fbf3bf49e6f2bc3a82118ed6d2cf160d7bab0656b514a7c8fd6272a138a1fa"


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def binding(path):
    return {"path": str(path), "sha256": checksum(path)}


def read_bound(item):
    path = Path(item["path"])
    if checksum(path) != item["sha256"]:
        raise ValueError(f"Archivo sellado divergente: {path.name}")
    return json.loads(path.read_bytes())


def check_admission(inp, producer):
    from src.tfg_phase0 import dialogue_append_admission as admission
    from src.tfg_phase0 import dialogue_propositions as propositions
    from src.tfg_phase0 import dialogue_text_blocks as blocks

    source = inp["state"]["original"]["literal"]
    fixtures = {
        "literal_positive": ("I see a stone bridge.", "There are two arches.", "I cannot see a tower."),
        "count_changed": ("I see a stone bridge.", "There are three arches.", "I cannot see a tower."),
        "existence_instead_of_visibility": ("I see a stone bridge.", "There are two arches.", "There is no tower."),
        "attribute_omitted": ("I see a bridge.", "There are two arches.", "I cannot see a tower."),
        "hallucinated_relation": ("I see a stone bridge.", "There are two arches.", "I cannot see a tower.",
                                  "The bridge is behind the church."),
    }
    results = {}
    for name, units in fixtures.items():
        raw = json.dumps([{"turn": 0, "units": [{"text": text, "replaces": []} for text in units]}])
        proposal = blocks.cartographic_proposal(inp["state"], [], inp["request"], raw_output=raw, producer=producer)
        ordinary = blocks.operational_admission(inp["state"], proposal, mode=admission.GENERAL)
        results[name] = {
            "units": list(units), "ordinary": ordinary,
            "comparison": propositions.compare(source, units),
        }
    plaza_state = blocks.begin_cartographic("offline-plaza-control", "Hay dos bancos en la plaza.")
    plaza_request = blocks.cartographic_request(plaza_state, [], arm="common")
    plaza = blocks.cartographic_proposal(
        plaza_state, [], plaza_request,
        raw_output='[{"turn":0,"units":[{"text":"There are two benches in the plaza.","replaces":[]}]}]',
        producer=producer,
    )
    bounded = blocks.operational_admission(plaza_state, plaza, mode=admission.GENERAL)
    if bounded["admission"] != admission.POLICY or results["literal_positive"]["ordinary"]["admission"] != admission.GENERAL_POLICY:
        raise ValueError("Las rutas de admisión dejaron de coincidir con los controles")
    references = {
        "bridge": {"entity": "bridge", "material": "stone", "assertion": "visible"},
        "arch": {"entity": "arch", "quantity": 2, "assertion": "present"},
        "tower": {"entity": "tower", "assertion": "not_visible_from_observer"},
    }
    return {
        "bounded_policy": admission.POLICY,
        "operational_fallback": admission.GENERAL_POLICY,
        "diagnostic_comparator": propositions.POLICY,
        "fixtures": results,
        "bounded_plaza_control": bounded,
        "semantic_reference": references,
        "policy_assets": [binding(Path(module.__file__)) for module in (admission, propositions, blocks)],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    opts = parser.parse_args()
    if any(os.environ.get(key) != value for key, value in {
        "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    }.items()):
        parser.error("Se requiere preparación offline con CUDA oculta")
    parent_path = opts.parent.resolve(strict=True)
    if checksum(parent_path) != PARENT_SHA:
        parser.error("Alcance predecesor divergente")
    parent = json.loads(parent_path.read_bytes())
    previous = read_bound(parent["packet"])
    case = read_bound(parent["case"])
    preparation.paths()

    from scripts import qwen_gb10_supervised_text as text_port
    from scripts.qwen_gb10_ats_text import arguments, f53_tokenization
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
    from src.tfg_phase0 import dialogue_text_blocks as blocks
    from src.tfg_phase0.qwen_cartographic_blocks import operation_input
    from transformers import AutoTokenizer

    original = previous["expected"]
    if (text_port.digest(original) != parent["native_operation_sha256"]
            or text_port.digest(previous["plan"]) != parent["native_plan_sha256"]):
        parser.error("Identidad del paquete predecesor divergente")
    terminal_path = Path(parent["packet"]["path"]).parent / "inbox/terminals" / (original["operation_id"] + ".json")
    terminal = json.loads(terminal_path.read_bytes())
    if terminal["status"] != "STOPPED_MEMORY" or terminal["operation_sha256"] != parent["native_operation_sha256"]:
        parser.error("Falta terminal de memoria del predecesor")
    session, operation = str(uuid4()), str(uuid4())
    state = blocks.begin_cartographic(session, case["description"])
    inp = operation_input(state, [], arm="common")
    if inp["prompt"] != original["input"]["prompt"]:
        parser.error("El prompt cambió al crear la nueva identidad")
    expected = {**original, "session_id": "dq-iterative-" + session, "operation_id": operation,
                "input": inp, "input_sha256": text_port.digest(inp)}
    plan = text_port.build(expected, files=text_port.text_assets(expected), image_id=None)
    if {key: value for key, value in plan.items() if key not in {"session_id", "operation_id", "operation_sha256"}} != {
        key: value for key, value in previous["plan"].items() if key not in {"session_id", "operation_id", "operation_sha256"}
    }:
        parser.error("El plan cambió fuera de la identidad de operación")
    generation, _ = arguments(expected)
    interpreter = expected["text_independent_runtime"]["python"]
    if sys.executable != interpreter:
        parser.error("Se requiere el intérprete independiente sellado")
    tokenizer = AutoTokenizer.from_pretrained(expected["checkpoint"], local_files_only=True, trust_remote_code=False)
    tokens, count = tokenize(tokenizer, {"generation": generation, "prompt": inp["prompt"]})
    budget = {"input_tokens": count, "max_new_tokens": generation["max_new_tokens"],
              "context_tokens": generation["context_tokens"], "input_ids_sha256": f53_tokenization(tokens, count),
              "interpreter": interpreter}
    if budget != parent["budget"]:
        parser.error("Presupuesto o secuencia de tokens divergente")
    semantic = check_admission(inp, expected["model"]["model_id"])
    root = opts.destination.resolve()
    os.umask(0o077)
    root.mkdir(mode=0o700)
    folder = root / "ordinary-run/operations" / operation
    folder.mkdir(mode=0o700, parents=True)
    packet = folder / "pending.json"
    assessment = root / "admission-offline.json"
    text_port.publish(packet, text_port.native_bytes({"expected": expected, "plan": plan}))
    text_port.publish(assessment, text_port.native_bytes(semantic))
    payload = {key: inp[key] for key in ("state", "turns", "request")}
    scope = {
        **parent,
        "contract": "atlas-ordinary-qwen-synthetic-functional-scope/v2",
        "status": "SEALED_SUCCESSOR_PENDING_EXPLICIT_AUTHORIZATION_AND_LIVE_PREFLIGHT",
        "predecessor_scope": binding(parent_path),
        "predecessor_terminal": binding(terminal_path),
        "operation": {**parent["operation"], "operation_id": operation, "session_id": session,
                      "input_sha256": blocks.digest(payload)},
        "case": parent["case"], "packet": binding(packet), "budget": budget,
        "native_plan_sha256": text_port.digest(plan), "native_operation_sha256": plan["operation_sha256"],
        "shadow_policy": "offline_replay_of_native_monitor_after_terminal",
        "admission_controls": binding(assessment),
        "scientific_evaluation": False,
    }
    destination = root / "scope.json"
    text_port.publish(destination, text_port.native_bytes(scope))
    print(checksum(destination))


if __name__ == "__main__":
    main()
