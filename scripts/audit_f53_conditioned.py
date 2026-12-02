#!/usr/bin/env python3
"""Reproduce la calificación F5.3 con testigos autorizados y controles sintéticos."""

import argparse
from collections import Counter
from dataclasses import replace
from functools import lru_cache, partial
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.audit_f53_architecture_offline import (
    ARCHIVE, CONTROLS, ORDINARY, RUNTIME, checksum, read, row_comparison, timings,
)
from scripts.prepare_f53_rows_audit import normalized
from src.tfg_phase0 import f53_hybrid as hybrid
from src.tfg_phase0.f53_budgeted_contract import ROWS_VERSION


SYNTHETIC = {
    # Las expectativas se declaran de forma independiente de las reglas.
    "path_and_pond": ("Veo un sendero y un estanque.", "deterministic", "admitted"),
    "path_pond_proximity": ("Un camino está cerca de un estanque.", "deterministic", "admitted"),
    "park_containment": ("Estoy dentro de un parque.", "deterministic", "admitted"),
    "street_intersection": ("Una avenida cruza una calle.", "deterministic", "admitted"),
    "bridge_absence": ("No hay un puente ni una iglesia.", "deterministic", "admitted"),
    "street_relation_denial": ("La calle Olmo no cruza la avenida Pino.", "deterministic", "admitted"),
    "building_uncertainty": ("No puedo confirmar si hay un edificio.", "deterministic", "admitted"),
    "non_scorable": ("Hola. Veo una estación. Veo muy poca vegetación.", "deterministic", "admitted"),
    "visual_only": ("Hola. El suelo está pavimentado con piedra.", "blocked", "coverage_blocked"),
    "open_access": ("Estoy dentro de una plaza. Desde esta zona se accede a varias calles.",
                    "blocked", "coverage_blocked"),
    "closed_mixed_denial": ("Estoy dentro de un parque y no hay un puente.", "deterministic", "admitted"),
    "closed_mixed_uncertainty": ("Veo un puente y tal vez haya una plaza.", "deterministic", "admitted"),
    "mixed_denial": ("Un camino lleva hacia un parque y no hay un puente.", "blocked", "coverage_blocked"),
    "mixed_uncertainty": ("Un parque rodea un edificio y tal vez haya una plaza.", "blocked", "coverage_blocked"),
    "question": ("Veo una plaza?", "blocked", "coverage_blocked"),
    "cross_turn": ("Hay un jardín y un parque.\nEstoy allí.", "blocked", "coverage_blocked"),
    "ambiguous": ("Estoy dentro de una plaza. Hay una iglesia y una estación. Estoy junto a ella.",
                  "candidate_selection", "selection_required"),
    "several_groups": ("Hay una plaza y una iglesia. Estoy junto a ella. Hay un jardín y un parque. Estoy allí.",
                       "candidate_selection", "selection_required"),
    "invalid_bearing": ("Miro al norte, rumbo 400 grados.", "deterministic", "invalid_evidence"),
}
ARCHIVED_ROUTES = {
    "unresolved_negation": "blocked",
    "proximity": "deterministic",
    "anaphora": "blocked",
    "competing_antecedents": "candidate_selection",
    "approved_h26": "blocked",
    "approved_h33": "blocked",
    "ordinary_e0": "blocked",
}
ADVERSARIAL = {
    "terminal_attribute_denial": "El edificio tiene altura no.",
    "terminal_name_denial": "Veo un puente No.",
    "terminal_position_denial": "Estoy dentro de un parque, con entrada no.",
    "conflicting_orientation": "Miro al norte, rumbo 180 grados.",
}


def shape(extraction):
    """Proyección de las comprobaciones sintéticas de tipos, roles y polaridad."""
    entities = {item["entity_id"]: (item["type"], item["evidence"]["text"]) for item in extraction["entities"]}
    def kind(ref):
        return "observer" if ref == "observer" else entities[ref][0]

    relations = [(item["predicate"], kind(item["subject"]), [kind(ref) for ref in item["object_ids"]], item["negated"])
                 for item in extraction["relations"]]
    return {"entities": list(entities.values()), "relations": relations,
            "negation_targets": [item["target_kind"] for item in extraction["negations"]],
            "uncertainty": [item["evidence"]["text"] for item in extraction["ambiguities"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reconcile", action="store_true", help="Audita la revisión contextual v2")
    reconcile = parser.parse_args().reconcile
    version = hybrid.VERSION if reconcile else hybrid.LEGACY_VERSION
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "" or os.environ.get("HF_HUB_OFFLINE") != "1":
        raise ValueError("Se requiere una ejecución local con CUDA oculta")
    controls = read(CONTROLS / "controls.json")
    sys.path.append(controls["native_root"])
    from src import tfg_phase0

    tfg_phase0.__path__.extend(str(Path(controls[key]) / "src/tfg_phase0") for key in ("native_root", "pgx_root"))
    from backend.atlas_api import dialogue_refinement as backend
    from backend.atlas_api.dialogue_refinement_conditioned import admit_conditioned_extraction, prepare_conditioned_extraction
    from scripts.prepare_dq_pilot52_visual import digest
    from src.tfg_phase0.expansion_profile import ExpansionProfile

    prepare = partial(prepare_conditioned_extraction, version=version)
    admit = partial(admit_conditioned_extraction, version=version)

    scope = read(ARCHIVE / "scope.json")
    assert checksum(ARCHIVE / "scope.json") == "68ffadd9ca9c1a5318b8b9c470e8fc2a55a33cdaf29cbb84a1237f36e00e1ed0"
    snapshot = Path(scope["source_snapshot"])
    assert checksum(snapshot) == scope["preservation"]["snapshot_sha256"]
    operation = scope["operation"]
    session = operation["session_id"]
    e3 = backend.refinement(read(snapshot)["refinement_handoff"])
    ordinary = backend.refinement(read(ORDINARY / "handoff.json"))
    baseline = read(RUNTIME / "f53-architecture-offline-20261201/audit-final.json")
    previous_audit = read(RUNTIME / "f53-conditioned-offline-20261201/audit.json") if reconcile else None
    cases, metrics = {}, Counter()

    def with_text(text, source=e3):
        first, *turns = text.split("\n")
        return replace(source, original_description=first, human_answers=tuple(turns),
                       human_questions=("¿Qué observa?",) * len(turns), final_stage=f"E{len(turns)}")

    def observe(name, source, expected_route, expected_status=None, reference=None, *, synthetic=False):
        prepared = prepare(source, session)
        outcome = admit(source, session)
        assert outcome["coverage_accredited"] == (outcome["status"] == "admitted")
        plan = prepared["plan"]
        rows = prepared["rows"]
        raw = hybrid.compact(plan["wire"])
        audit = outcome["audit"]
        if name == "e3" and not reconcile:
            # Cotejo del subconjunto. El resultado bloqueado no expone decisiones a OSM.
            audit = backend.admit_osm_extraction(source, rows, raw)
            assert outcome["status"] == "coverage_blocked" and not outcome["decisions"]
        result = {
            "synthetic": synthetic, "route": prepared["route"], "status": outcome["status"],
            "expected_route": expected_route, "coverage": outcome["coverage"],
            "coverage_accredited": outcome["coverage_accredited"], "wire": plan["wire"],
            "reproducible_catalog": plan["proposals"],
            "observations_sha256": sha256(rows["native_observations"].encode()).hexdigest(),
            "timing_recognizer": timings(lambda: hybrid.recognize(rows["native_observations"],
                                                                 rows["native_base_schema"], version=version)),
            "timing_coverage": timings(lambda: hybrid.coverage(plan)),
        }
        cases[name] = result
        metrics["admitted_deterministic"] += outcome["status"] == "admitted"
        metrics["unexpected_deterministic_admissions"] += (
            outcome["status"] == "admitted" and expected_route != "deterministic"
        )
        metrics["correct_qwen_routes"] += prepared["route"] == expected_route == "candidate_selection"
        metrics["unnecessary_qwen_routes"] += prepared["route"] == "candidate_selection" and expected_route != prepared["route"]
        metrics["correct_blocks"] += prepared["route"] == expected_route == "blocked"
        metrics["unresolved_denials"] += sum(row["kind"] == "unresolved_negation" for row in plan["unresolved"])
        metrics["invalid_common_validation"] += outcome["status"] == "invalid_evidence"
        assert prepared["route"] == expected_route, name
        if expected_status:
            assert outcome["status"] == expected_status, name
        if audit:
            result["validation"] = audit["qwen"]["validation"]
            result["osm_decisions"] = [(row.status, row.reason) for row in audit["evidence"].decisions]
            if audit["qwen"]["validation"]["semantically_valid"]:
                result["semantic_shape"] = shape(audit["qwen"]["evidence"].extraction)
        if reference is not None:
            comparison = row_comparison(json.loads(reference), plan["wire"])
            result["annotated_rows"] = comparison
            metrics["omitted_annotated_rows"] += len(comparison["missing"])
            metrics["extra_annotated_rows"] += len(comparison["additional"])
            metrics["matched_annotated_rows"] += comparison["matched"]
            expected = backend.admit_osm_extraction(source, rows, reference)
            if name != "e3" or not reconcile:
                assert normalized(audit) == normalized(expected), name
            else:
                assert not comparison["missing"]
                assert comparison["additional"] == [
                    ("a", "a:128-137"), ("r", "i:b@72-73:b@99-101:72-101!"), ("r", "m:f@4-7:l@58-59:4-69!"),
                ]
        if packet := prepared["selection"]:
            groups = {item["id"]: "1" for item in plan["proposals"]}
            abstain = hybrid.compact({key: "?" for key in groups})
            selected = admit(source, session, answer=hybrid.compact(groups), selection_sha256=packet["sha256"])
            assert selected["status"] == "admitted" and selected["coverage_accredited"], name
            assert admit(source, session, answer=abstain, selection_sha256=packet["sha256"])["status"] == "coverage_blocked"
            for value, seal in (("{}", packet["sha256"]), (hybrid.compact(groups), "0" * 64)):
                invalid = admit(source, session, answer=value, selection_sha256=seal)
                assert invalid["status"] == "invalid_selection" and not invalid["decisions"]
            result["simulated_selection"] = groups
            result["selected_coverage"] = selected["coverage"]
            result["selected_wire"], _, _ = hybrid.apply_selection(plan, hybrid.compact(groups))
            result["C_token_example"] = {**packet, "example_choice": hybrid.compact(groups), "abstention": abstain}
            result["timing_catalog"] = timings(lambda: hybrid.selection_packet(rows["native_observations"], plan,
                                                                                version=version))
        return result

    for name, row in controls["controls"].items():
        source = e3 if name == "e3" else with_text(row["plan"]["native_observations"])
        route = "blocked" if name == "e3" and not reconcile else "deterministic"
        observe(name, source, route, reference=row["wire"])
    for name, route in ARCHIVED_ROUTES.items():
        text_files = {
            "approved_h26": ROOT / ".runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/f53-compact/osm-validation.json",
            "approved_h33": ROOT / ".runtime/independent-refinement/h33-f53-compact-08984967-3d2d-4240-b3a4-b6370daa9161/osm-validation.json",
        }
        if name in text_files:
            old = read(text_files[name])["refinement_result"]
            text = "\n".join((old["original_description"], *old["human_answers"]))
        elif name == "ordinary_e0":
            text = ordinary.original_description
        else:
            text = {
                "unresolved_negation": "No lo veo.",
                "proximity": "Me encuentro cerca de una plaza.",
                "anaphora": "Al otro lado queda una plaza. Estoy junto a ella.",
                "competing_antecedents": "Hay un jardín y un parque. Estoy allí.",
            }[name]
        observe(name, with_text(text), route)
    for name, (text, route, status) in SYNTHETIC.items():
        if reconcile and name == "open_access":
            route, status = "deterministic", "admitted"
        observe(name, with_text(text), route, status, synthetic=True)
    if reconcile:
        for name, text in ADVERSARIAL.items():
            source = with_text(text)
            assert admit_conditioned_extraction(source, session, version=hybrid.LEGACY_VERSION)["status"] == "admitted"
            observe(name, source, "blocked", "coverage_blocked", synthetic=True)

    isolation = with_text(SYNTHETIC["ambiguous"][0])
    altered = replace(isolation, accumulated_description="Texto transformado ajeno al testimonio",
                      cartographic_description="Descripción cartográfica ajena al testimonio",
                      last_valid_ranking={"results": []}, original_ct2l_ranking=None,
                      reserve_top_n=tuple(f"synthetic-{index}" for index in range(50)))
    assert prepare(isolation, session) == prepare(altered, session)

    assert cases["path_and_pond"]["semantic_shape"]["entities"] == [("other", "un sendero"), ("other", "un estanque")]
    assert cases["path_pond_proximity"]["semantic_shape"]["relations"] == [("near", "other", ["other"], False)]
    assert cases["park_containment"]["semantic_shape"]["relations"] == [("inside", "observer", ["park"], False)]
    assert cases["street_intersection"]["semantic_shape"]["relations"] == [("intersects", "street", ["street"], False)]
    assert cases["bridge_absence"]["semantic_shape"]["negation_targets"] == ["entity", "entity"]
    assert cases["street_relation_denial"]["semantic_shape"]["relations"] == [("intersects", "street", ["street"], True)]
    assert cases["building_uncertainty"]["semantic_shape"]["uncertainty"] == ["No puedo confirmar si hay un edificio"]
    assert not cases["building_uncertainty"]["semantic_shape"]["entities"]
    assert not cases["non_scorable"]["osm_decisions"]
    e3_rows = cases["e3"]
    assert not e3_rows["annotated_rows"]["missing"] and not e3_rows["reproducible_catalog"]
    if reconcile:
        assert e3_rows["coverage_accredited"] and not e3_rows["coverage"]["pending"]
        assert e3_rows["osm_decisions"] and all(status == "unverifiable" for status, _ in e3_rows["osm_decisions"])
        assert backend.visual_claims(e3) == []
        e3_rows["visual_claims"] = 0
    else:
        assert not e3_rows["annotated_rows"]["additional"] and len(e3_rows["coverage"]["pending"]) == 5
    archived_omissions = baseline["cases"]["e3"]["archived_witness_match"]["missing"]
    historically_open = {item["span"] for item in baseline["cases"]["e3"]["unresolved"]}
    assert len(archived_omissions) == 4 and not baseline["cases"]["e3"]["B_cover_complete"]
    assert all(any(clause["anchor"] in historically_open and row in clause["rows"].get(field, [])
                   for clause in e3_rows["coverage"]["clauses"])
               for field, row in archived_omissions)
    e3_rows["previously_omitted_rows"] = archived_omissions

    environment = read(RUNTIME / "mapillary-q3-exact-repeat-20261201/environment.json")
    profile = ExpansionProfile(ROOT, Path(environment["ATLAS_EXPANSION_PROFILE"]),
                               environment["ATLAS_EXPANSION_PROFILE_SHA256"])
    osm = {}
    with TemporaryDirectory(prefix="f53-conditioned-osm-") as directory, patch.object(
            backend, "load_expansion_f3_inputs", lru_cache()(backend.load_expansion_f3_inputs)):
        stage = backend.ExpansionRefinement(profile, Path(directory), None, None, allow_network=False)

        def replay(label, source, raw):
            folder = Path(directory) / label
            folder.mkdir()
            pending = {"expected": {"input": {"prompt_version": ROWS_VERSION}}}
            (folder / "pending.json").write_text(hybrid.compact(pending))
            stage.inference = SimpleNamespace(extract=lambda *args: (raw, {}))
            handoff = {"refinement_result": vars(source) | {"contract_version": "refinement_result/v1"}}
            result, _ = stage.osm(operation, {"handoff": handoff}, folder, Event())
            assert len(result.scores) == 50 and set(result.candidate_order) == set(source.reserve_top_n)
            return {"geometry": digest(result.evidence["candidates"]), "scores": digest(result.scores),
                    "top50": digest(result.candidate_order), "top10": digest(result.candidate_order[:10]),
                    "fallback": result.fallback,
                    "nonzero_adjustments": sum(bool(item["osm_adjustment"]) for item in result.scores.values())}

        if reconcile:
            source = with_text(SYNTHETIC["open_access"][0], ordinary)
            result = replay("access", source, hybrid.compact(cases["open_access"]["wire"]))
            assert result == previous_audit["osm_replay"]["deterministic"]
            osm["access_equivalent_to_preserved_containment"] = result
        else:
            positive = with_text("Estoy dentro de una plaza.", ordinary)
            osm["deterministic"] = replay("deterministic", positive, hybrid.compact(cases["containment"]["wire"]))
            for key in ("geometry", "scores", "top50", "top10", "fallback"):
                assert osm["deterministic"][key] == controls["osm"]["ordinary"][key], key
            source = with_text(SYNTHETIC["ambiguous"][0], ordinary)
            expected = {"n": [], "a": [], "e": ["c@8-9", "k@11-12"], "t": [],
                        "r": ["e:0:j@4-5:1-5", "i:0:c@8-9:8-17!"], "o": [], "z": "c"}
            selected = cases["ambiguous"]["selected_wire"]
            assert selected == expected
            osm["simulated_selection"] = replay("selection", source, hybrid.compact(selected))
            assert osm["simulated_selection"] == replay("reference", source, hybrid.compact(expected))

    history = read(CONTROLS / "preservation-before.json")
    assert all(checksum(Path(path)) == expected for path, expected in history.items())
    assert all(checksum(Path(path)) == expected for path, expected in scope["native_plan"]["files"].items())
    live = read(ARCHIVE / "final-functional-report.json")
    release = ROOT / ".runtime/stagelease" / f"{live['operation_sha256']}.release.json"
    assert checksum(release) == live["resources"]["lease_receipt_bytes_sha256"]
    assert read(ARCHIVE / "consumed.json") == read(ARCHIVE / "user-authorization.json")
    previous_blocks = {name: {"previous": row["status"], "current": cases[name]["status"]}
                       for name, row in previous_audit["cases"].items()
                       if row["status"] in {"coverage_blocked", "invalid_evidence"}} if reconcile else {}
    print(json.dumps({"version": version, "cases": cases, "metrics": dict(metrics), "osm_replay": osm,
                      "previous_blocks": previous_blocks,
                      "historical_files_verified": len(history), "native_assets_verified": len(scope["native_plan"]["files"]),
                      "selection_independent_of_candidates_and_transformed_text": True,
                      "tokenizer_checkpoint": scope["expected"]["checkpoint"],
                      "new_inferences": 0, "downloads": 0}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
