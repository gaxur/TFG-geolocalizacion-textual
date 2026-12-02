#!/usr/bin/env python3
"""Sella dos controles de desarrollo para calificar las instrucciones F5.3 en GB10."""

import argparse
import os
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import backend.atlas_api  # Conserva el adaptador del proyecto al abrir las dependencias archivadas.
from scripts import qualify_f53_selector_supervised as selector
from backend.atlas_api import dialogue_refinement_selector_candidate as candidate
from src.tfg_phase0.f53_hybrid import compact

prep = selector.preparation
CASES = (
    ("unique-antecedent", "Veo un jardín y una estación. Estoy junto a ella. No hay un puente. Tal vez haya un río.",
     ("una estación",), "una estación", "La estación es el único antecedente femenino de ella."),
    ("two-antecedents", "Veo una calle y una iglesia. Estoy junto a ella. Tal vez haya un puente.",
     ("una calle", "una iglesia"), None, "Calle e iglesia concuerdan y ambas son posibles en la relación de proximidad."),
)
ACCEPTANCE = (
    "Terminal y liberación verificados para ambas operaciones.",
    "Elección exacta para el referente único y validador común conforme, con negación e incertidumbre conservadas.",
    "Abstención exacta para los dos antecedentes compatibles y cero decisiones cuando falte cobertura.",
    "Publicación OSM e inferencias fuera de estas dos operaciones en cero.",
)


def publish(path, document):
    selector.publish(path, selector.native_bytes(document))


def prepare_case(root, references, test_case):
    case_id, literal, objects, referent, rationale = test_case
    case = {"case_id": case_id, "partition": "development", "description": literal, "questions": [], "answers": [],
            "provenance": {"kind": "synthetic_project_control", "outside_reserved_sets": True}}
    source = selector.case_source(case)
    operation = str(uuid4())
    session = f"dq-iterative-{operation}"
    prepared = candidate.prepare(source, session)
    group, = prepared["plan"]["proposals"]
    choices = group["options"]
    mentions = {item.identifier: item.literal for item in prepared["plan"]["mentions"]}
    prep.require(tuple(mentions[option["object"]] for option in choices.values()) == objects, "Menú del control divergente")
    reference = {group["id"]: next((key for key, option in choices.items()
                                    if mentions[option["object"]] == referent), "?")}
    raw = compact(reference)
    inp = prep.selection_input(prepared)
    prep.validate_selection(raw, inp["native_schema"])
    result = candidate.admit(source, session, answer=raw, selection_sha256=inp["selection_sha256"])
    status = "admitted" if referent else "coverage_blocked"
    prep.require(result["status"] == status and result["coverage_accredited"] is bool(referent),
                 "Disposición offline divergente")
    common = result["audit"]["qwen"]["validation"] if result["audit"] else None
    if referent:
        evidence = result["audit"]["qwen"]["evidence"].extraction
        prep.require(any("No hay un puente" in row["evidence"]["text"] for row in evidence["negations"])
                     and any("Tal vez" in row["evidence"]["text"] for row in evidence["ambiguities"]),
                     "Pérdida de negación o incertidumbre")
    else:
        prep.require(not result["decisions"], "Una abstención produjo decisiones")
    # El probe offline prueba una opción de contenido y ? en el tokenizer y la restricción reales.
    probe = prep.isolated_probe(inp, {group["id"]: next(iter(choices))})
    directory = root / f"f53-selector-qualification-{case_id}"
    directory.mkdir(mode=0o700)
    case_path, provenance_path, offline_path = (directory / f"{name}.json" for name in ("case", "consent", "offline"))
    reference_path = references / f"{case_id}.json"
    publish(case_path, case)
    case_hash = prep.checksum(case_path)
    publish(provenance_path, {"case_sha256": case_hash, "kind": "synthetic_project_control", "personal_data": False})
    publish(reference_path, {"case_sha256": case_hash, "rationale": rationale,
                             "choices": reference, "expected_admission": status})
    publish(offline_path, {"probe": {key: value for key, value in probe.items() if key != "assets"},
                           "admission": status, "common_validation": common, "candidate": prep.binding(Path(candidate.__file__))})
    expected = selector.scope_expected(source, session, operation, case_hash, inp, probe)
    scope = {"contract": selector.SCOPE, "status": "PENDING_OPERATOR_AUTHORIZATION", "limits": selector.LIMITS,
             "expected": expected, "native_plan": selector.plan_for(expected, files=selector.assets(), image_id=None),
             "case": prep.binding(case_path), "consent": prep.binding(provenance_path), "offline": prep.binding(offline_path),
             "independent_reference_sha256": prep.checksum(reference_path)}
    scope_path = directory / "scope.json"
    publish(scope_path, scope)
    seal = prep.checksum(scope_path)
    selector.verify_scope(directory, seal, full=True)
    return {"scope": prep.binding(scope_path), "case_id": case_id, "input_tokens": probe["cache"]["input_tokens"],
            "cache_slots": probe["cache"]["max_cache_len"], "reference_sha256": prep.checksum(reference_path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    root = args.destination
    prep.require(root.is_relative_to(prep.BASE) and root != prep.BASE and not root.exists(),
                 "Se requiere un expediente nuevo del área de desarrollo")
    prep.require(all(os.environ.get(key) == value for key, value in {
        "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    }.items()), "Preparación offline obligatoria")
    os.umask(0o077)
    root.mkdir(mode=0o700)
    references = root / "references"
    references.mkdir(mode=0o700)
    cases = [prepare_case(root, references, item) for item in CASES]
    scope = root / "scope.json"
    publish(scope, {"contract": "atlas-f53-context-qualification-scope/v1", "status": "PENDING_OPERATOR_AUTHORIZATION",
                    "cases": cases, "acceptance": list(ACCEPTANCE), "synthetic_development": True,
                    "runtime": {"qwen": "Qwen3-8B original", "device": "NVIDIA GB10", "dtype": "BF16",
                                "attention": "SDPA", "static_cache": True, "independent_environment": True,
                                "launches": 2, "maximum_per_case": 1, "sequential": True, "dq56_v4": True,
                                "passive_window_per_case": True, "live_preflight_per_case": True,
                                "postflight_per_case": True, "stagelease": True, "watchdog_seconds": selector.text_port.F53_TIMEOUT,
                                "retries": 0, "cpu_fallbacks": 0, "downloads": 0},
                    "generation_calls": 0, "osm_calls": 0})
    print(prep.checksum(scope))


if __name__ == "__main__":
    main()
