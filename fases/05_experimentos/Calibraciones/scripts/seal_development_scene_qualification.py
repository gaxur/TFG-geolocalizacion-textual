#!/usr/bin/env python3
"""Cierra el protocolo offline y sella las operaciones sucesoras que dependen de testimonios reales."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from scripts import prepare_development_scenes as prep

ROOT, BASE = prep.ROOT, prep.BASE
RUNTIME = prep.RUNTIME
PREVIOUS = BASE / "real-qualifications-preparation-20261201"
MODELS = BASE / "model-consolidation-20261201/models.json"


def publish_or_match(path, document):
    if path.exists():
        prep.require(prep.read(path) == document, f"Artefacto offline divergente: {path.name}")
    else:
        prep.write(path, document)


def fact(predicate, arguments):
    return {"predicate": predicate, "arguments": arguments, "modality": "asserted", "negated": False, "quantity": None}


def blind_controls(root):
    from src.tfg_phase0 import dialogue_text_blocks as blocks

    urban = prep.read(root / "pipeline/input/dev-7c9f.json")["description"]
    park = prep.read(root / "pipeline/input/dev-d4b2.json")["description"]
    baseline = ["I am located in a spacious square.", "There are trees.", "A building with a reddish facade stands out."]
    alternatives = (
        ("equivalent", urban, baseline, "admitted", "paraphrase"),
        ("omission", urban, baseline[:2], "rejected", "omission"),
        ("negation", urban, [baseline[0], "There are no trees.", baseline[2]], "rejected", "negation"),
        ("unconfirmed", urban, [baseline[0], "Perhaps there are trees.", baseline[2]], "rejected", "uncertainty"),
        ("quantity", urban, [baseline[0], "There are four trees.", baseline[2]], "rejected", "quantity"),
        ("referent", urban, [*baseline[:2], "A building with a white facade stands out."], "rejected", "referent"),
        ("retire_holdout_coverage", park,
         ["I am next to a pond.", "There is abundant vegetation.", "A tall jet rises from the water with trees behind it."],
         "unresolved", "out_of_grammar"),
    )
    witness = [
        fact("witness_area", ["scene", "square"]), fact("area_size", ["scene", "wide"]),
        fact("exists", ["tree"]), fact("stands_out", ["building_at_0", "scene"]),
        fact("facade_colour", ["building_at_0", "reddish"]),
    ]
    cases, labels = [], {}
    for case_id, literal, units, decision, phenomenon in alternatives:
        state = blocks.begin_cartographic(f"offline-{case_id}", literal)
        proposal = blocks.proposal(state, [], [{"turn": 0, "units": [{"text": x, "replaces": []} for x in units]}],
                                   origin={"kind": "qwen_native", "producer": "Qwen/Qwen3-8B", "variant": blocks.CARTOGRAPHIC,
                                           "prompt_version": blocks.CARTOGRAPHIC_PROMPT_VERSION,
                                           "native_output_sha256": blocks.digest(units), "prompt_sha256": "0"*64})
        content = {"state": state, "proposal": proposal}
        cases.append({"case_id": case_id, "authorization_reference": "control_de_contrato_sin_inferencia",
                      "ordinary": content, "factorial": content})
        labels[case_id] = {"decision": decision, "phenomena": [phenomenon], "retired_unit_ids": [],
                           "active_fact_count": 5 if decision == "admitted" else None,
                           "translated_facts": witness if decision == "admitted" else []}
    inputs = root / "pipeline/checks/blind-e0-controls.json"
    reference = root / "evaluator/blind-e0-controls-reference.json"
    decisions = root / "pipeline/checks/blind-e0-decisions.json"
    score = root / "evaluator/blind-e0-controls-score.json"
    publish_or_match(inputs, {"contract": "blind-dialogue-admission-input/v1", "partition": "development_holdout", "cases": cases})
    publish_or_match(reference, {"contract": "blind-dialogue-admission-reference/v1", "input_sha256": prep.checksum(inputs),
                           "reviewer_reference": "anotacion_visual_previa_de_control_offline", "cases": labels})
    program = ROOT / "scripts/check_blind_dialogue_admission.py"
    if not decisions.exists():
        subprocess.run([sys.executable, "-B", str(program), "decide", str(inputs), str(decisions)], check=True)
    prep.require(prep.read(decisions)["input_sha256"] == prep.checksum(inputs), "Recibo ciego divergente")
    if not score.exists():
        subprocess.run([sys.executable, "-B", str(program), "score", str(decisions), str(reference), str(score)], check=True)
    result = prep.read(score)
    prep.require(result["receipt_sha256"] == prep.checksum(decisions) and result["decision_matches"] == len(cases) == result["translated_facts_matches"]
                 and result["false_admissions"] == result["false_blocks"] == result["mount_mismatches"] == 0,
                 "Control de decisiones divergente")
    return {"count": len(cases), "matched": result["decision_matches"], "ordinary_factorial_equal": True,
            "no_real_qwen_proposals": True, "labels_outside_decision_runner": True,
            "decisions": prep.asset(decisions), "score": prep.asset(score)}


def coverage(root):
    from src.tfg_phase0.interactive_mapillary import photo_options

    pool = prep.read(root / "pipeline/photo-pool.json")
    gallery = prep.gallery_geometry(prep.read(root / "preparation.json")["catalog"])
    from shapely.geometry import shape

    inventory = {row["image_id"]: row["metadata"] for row in pool["photos"]}
    counts = {}
    for item in prep.read(gallery)["features"]:
        properties = item["properties"]
        region = properties["region"]
        counts.setdefault(region, {"catalog_cells": 0, "with_at_least_one_local_compatible_view_upper_bound": 0})
        group = counts[region]
        group["catalog_cells"] += 1
        center = shape(item["geometry"]).centroid
        candidate = {"lat": center.y, "lon": center.x, "candidate_id": properties["candidate_id"], "rank": 1}
        if photo_options([candidate], inventory).get(properties["candidate_id"]):
            group["with_at_least_one_local_compatible_view_upper_bound"] += 1
    return {"by_region": counts, "ranking_or_ground_truth_used": False,
            "method": "Una celda a la vez. Cota de compatibilidad; un panel exige resolver competencia, identidad y mínimo nueve."}


def successor_recipes(root):
    from scripts import qwen_vl_gb10_supervised as vlm

    model = prep.read(MODELS)
    dq_rows = model["dq"]["historical_real"]
    source = prep.asset(ROOT / "config/dq_prompt_configuration_candidate.json")
    launch = {"maximum_launches": 1, "retries": 0, "downloads": 0, "execution_ready": False,
              "preflight": "validación del sello y dependencias, StageLease libre, muestreo DQ56 sin GPU ajena",
              "postflight": "terminal, retirada de cgroup, GPU liberada y recibo StageLease"}
    binding = prep.asset(RUNTIME)
    seq = {}
    seq["ct2l"] = {
        **launch, "objective": "ranking exhaustivo de texto admitido, perfil ya calificado",
        "model": "CrossText2Loc original, torre textual CLIP", "configuration": model["ct2l"]["target"],
        "checkpoint_and_independent_environment_reference": model["ct2l"]["sealed_scope"],
        "known_port_gap": "El supervisor de calificación actual liga E3 archivado; falta el sucesor para una consulta nueva en el montaje real",
        "input": "consulta inglesa admitida, SHA-256 del terminal Qwen, identidad catálogo y embeddings",
        "budget": model["ct2l"]["policy"], "context_tokens": 300,
        "acceptance": "1.671 cosenos FP32 finitos, mismo universo y desempate, Top-50/10, liberación; un forward",
        "measurement": "mismo buffer también con vista, igualdad de huellas y medición de lectura de pared sin otro forward",
        "required_authorization": "1 operación por checkpoint admitido, sobre su propio SHA-256",
    }
    seq["dq_pilot"] = {
        **launch, "objective": "pregunta novedosa, clara y respaldada por panel y testimonio acumulado",
        "model": "DQ-Pilot original", "environment": binding, "device": "NVIDIA GB10 BF16 SDPA",
        "profile": "gb10_ats_sequential", "round_config": source,
        "receipt_basis": [row["terminal"] for row in dq_rows],
        "input": "ranking admitido, panel Mapillary de 9–10 vistas únicas filtradas, descripción e historial compacto",
        "watchdog_seconds": 300, "memory_max_bytes": 32*1024**3, "max_new_tokens": 1024,
        "guardrails": ["DQ56", "StageLease", "MemoryGuard", "validador de preguntas", "novedad y no redundancia"],
        "acceptance": "pregunta válida con referente comprobable, sin duplicados, postflight conforme, cero fallback",
        "required_authorization": "una por pregunta cuando el panel final tenga SHA-256",
    }
    seq["observer"] = {
        "execution_ready": False, "objective": "respuesta literal sustentada o incertidumbre explícita",
        "model": "Codex bajo cuenta del observador, identidad y cuota verificadas antes de activar",
        "port": prep.asset(ROOT / "scripts/run_development_scene_observer.py"),
        "input": "ID opaco, pregunta principal y aclaraciones, historial literal de su sesión y vistas privadas sanitizadas",
        "budget": {"maximum_calls_per_sealed_question": 1, "maximum_total": 6, "max_views_per_case": 1,
                   "watchdog_seconds_proposed": 120, "retries": 0},
        "preflight": "UID y socket mutuamente verificados, accesos cruzados denegados, manifiesto/cuenta/cuota conformes",
        "postflight": "recibo de respuesta, consumo, duración, error o reutilización del mismo recibo",
        "acceptance": "enunciado literal de la vista, desconocidos explícitos y cero referencias de rankings o fotos candidatas",
        "required_authorization": "una llamada por huella de la pregunta y la configuración del observador",
    }
    seq["qwen_update"] = {
        **launch, "objective": "admisión ciega y conservación de hechos con actualización literal",
        "model": "Qwen3-8B original", "profile": "gb10_ats_bf16_sdpa", "environment": binding,
        "device": "NVIDIA GB10 BF16 SDPA", "watchdog_seconds": 240, "memory_max_bytes": 32*1024**3,
        "budget": "tokenizar la historia activa al sellar; máximo 256 tokens de salida, contexto 40.960",
        "input": "literal de la pregunta y respuesta, estado admitido y propuesta Qwen, sin referencia",
        "decision_runner": prep.asset(ROOT / "scripts/check_blind_dialogue_admission.py"),
        "acceptance": "decisión y hechos sellados por ronda; verificar contra referencia después; actualización y CT2L solo si admite",
        "required_authorization": "una por actualización materializada con estado y respuesta",
    }
    seq["f53_cpu_osm_top10"] = {
        "execution_ready": False, "objective": "aplicar extracción determinista, geometría, normativa de neutro y publicación",
        "model": None, "profile": "CPU condicionado v2, OSM EPSG:25830 y agrupamiento vigente",
        "input": "testimonio literal del cierre, checkpoint y geometrías de la reserva Top-50",
        "budget": {"reserve": 50, "k_output": 10, "inferences": 0, "watchdog_seconds_reference": 480},
        "preflight": "identidades de catálogo, snapshot OSM y resultado de cobertura y validación común",
        "postflight": "publicación atómica, orden, grupos y liberación de recursos",
        "acceptance": "cobertura completa cuando se resuelva; fallback exacto ante evidencia insuficiente",
        "required_authorization": "alcance de continuación del caso sellado una vez exista handoff",
    }
    seq["f53_selector"] = {
        **launch, "objective": "calificar selección semántica real y conservación de evidencia",
        "model": "Qwen3-8B original", "profile": "gb10_ats_static", "device": "NVIDIA GB10 BF16 SDPA", "environment": binding,
        "watchdog_seconds": 480, "memory_max_bytes": 32*1024**3,
        "budget": {"max_kv_positions": 2139, "actual": "catálogo enum, tokens y KV sellados por testimonio"},
        "input": "testimonio con cobertura y alternativas materiales, referencia previa en custodia",
        "port": prep.asset(ROOT / "scripts/qualify_f53_selector_supervised.py"),
        "acceptance": "resultado, cobertura y referencia coinciden; si queda ambiguo, cero decisiones OSM",
        "required_authorization": "una generación sobre SHA-256 propio solo si la evidencia requiere selector",
    }
    seq["vlm"] = {
        **launch, "objective": "calificación post-DialogueVPR desde el primer handoff con vistas y claims elegibles",
        "model": vlm.MODEL, "revision": vlm.REVISION, "profile": vlm.PROFILE, "environment": binding,
        "device": "NVIDIA GB10 BF16 SDPA", "watchdog_seconds": vlm.TIMEOUT, "memory_max_bytes": vlm.MEMORY_MAX,
        "input": "descripción, turnos y acumulada, ranking, Top-50 ordenado, OSM, claims, hashes, fotos y geometrías",
        "budget": {"views_max": 4, "claims_max": 4, "reserve": 50, "k_output": 10, "beta": .1, "lambda": 0,
                   "normalization": "min_max_top50"},
        "acceptance": "al menos un veredicto real válido, guardas conformes, neutralidad sin cobertura, deduplicación y Top-10",
        "required_authorization": "una ejecución conjunta sobre el SHA-256 del handoff y paquete finales",
    }
    for key, document in seq.items():
        path = root / "operations" / f"{key}.preconditions.json"
        publish_or_match(path, {"contract": "development-successor-preconditions/v1", "component": key,
                         "prepared_for": ["dev-7c9f", "dev-d4b2"], **document})
        yield prep.asset(path)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    root = args.directory.resolve(strict=True)
    prep.offline.paths()
    support = Path(prep.read(RUNTIME)["python"]).parent.parent / "lib/python3.12/site-packages"
    sys.path.append(str(support))
    prep.require(not (root / "SHA256SUMS").exists(), "El expediente ya tiene sello")
    preparation = prep.read(root / "preparation.json")
    checks = blind_controls(root)
    readiness = coverage(root)
    successors = list(successor_recipes(root))
    guards = prep.read(root / "role-isolation.json")
    prep.require(all(r["allowed"] > 0 and r["denied_eacces"] > 0 for r in guards["role_results"].values()),
                 "Faltan pruebas positivas o negativas por rol")
    manifest = root / "qualification-plan.json"
    prep.write(manifest, {"contract": "development-qualification-trajectory-plan/v1",
          "profile_configuration_and_authorization": prep.asset(root / "preparation.json"),
          "role_rehearsal": prep.asset(root / "role-isolation.json"),
          "seals": {"e0": preparation["qwen_e0"], "conditional_successors": successors},
          "controls": checks, "coverage": readiness, "previous_preparation": prep.asset(PREVIOUS / "SHA256SUMS"),
          "status": "SEALED_OFFLINE_NO_EXECUTION",
          "critical_dependencies": ["verify_live_role_isolation_in_model_mounts",
              "same_admission_candidate_before_ct2l_and_guard_ingress", "materialize_qualified_ct2l_for_new_query",
              "bind_observer_account_and_credits_outside_pipeline", "exact_preflight_after_authorization"],
          "operation_order": ["Centro E0 first", "one CT2L if admitted", "only questions supported by available panels",
                              "each faithful answer, admission and retrieval once", "OSM or F5.3 according to coverage",
                              "one post-dialogue VLM only after claims/view admission"],
          "defer_retiro_e0": "El literal fuente cubre una proposición y deja dos cláusulas fuera del comparador; el control ya acredita el veto.",
          "photo_acquisition": {"preparation_downloads": 0, "use_local_offline_first": True,
               "new_scope_only_if_panel_shortage_is_measured": True, "provider": "Mapillary API / thumb_1024_url",
               "separate_authorization": True, "max_views_current_port": 12, "maximum_bytes_per_view": 600000,
               "price_or_quota": "sin acreditar hasta comprobar la cuenta y la ventana",
               "constraints": ["only sealed geometric candidates", "attribution", "global exclusion and pixel check"]},
          "functional_only": True, "latency_h": {"without_reuse": 64.29, "ideal_reuse": 24.90},
          "code": [prep.asset(ROOT / "scripts" / name) for name in (
              "prepare_development_scenes.py", "run_development_scene_observer.py",
              "audit_development_scene_isolation.py", "seal_development_scene_qualification.py")],
          "worker_launches": 0, "model_loads": 0, "inferences": 0, "downloads": 0})
    sealed_paths = sorted(p for p in root.rglob("*") if p.is_file() and p.name != ".interactive.lock")
    prep.require(all(not p.is_symlink() for p in sealed_paths), "Ruta sellada no canónica")
    with (root / "SHA256SUMS").open("x", encoding="ascii") as f:
        for path in sealed_paths:
            f.write(f"{prep.checksum(path)}  {path.relative_to(root)}\n")
    print(json.dumps({"scope": prep.asset(manifest), "asset_count": len(sealed_paths),
                      "offline_controls": checks["count"], "coverage": readiness}, ensure_ascii=False))


if __name__ == "__main__":
    main()
