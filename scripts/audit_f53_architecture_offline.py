#!/usr/bin/env python3
"""Compara F5.3 con archivos autorizados y el OSM vigente, sin inferencias."""

from collections import Counter
import ast
from dataclasses import asdict, replace
from functools import lru_cache
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from threading import Event
from time import perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime/mvp-general-development"
CONTROLS = RUNTIME / "f53-e3-rows-offline-20261201"
ARCHIVE = RUNTIME / "f53-e3-cuda-rows-20261201"
ORDINARY = RUNTIME / "expanded-interactive/fase-04-f53-restringido-20261129/operation"
sys.path.insert(0, str(ROOT))

from scripts.f53_architecture_offline import choose, evidence_plan
from scripts.prepare_f53_rows_audit import compact, normalized
from src.tfg_phase0 import f53_budgeted_contract as contract


def read(path):
    return json.loads(path.read_bytes())


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def row_comparison(reference, observed):
    rows = lambda wire: {(field, row) for field in contract.FIELDS for row in wire[field]}
    expected, actual = rows(reference), rows(observed)
    return {"matched": len(expected & actual), "expected": len(expected), "observed": len(actual),
            "missing": sorted(expected - actual), "additional": sorted(actual - expected)}


def timings(call, repeats=120):
    durations = []
    for _ in range(repeats):
        start = perf_counter_ns()
        call()
        durations.append((perf_counter_ns() - start) / 1000)
    return {"median_us": median(durations), "p95_us": sorted(durations)[int(.95 * repeats) - 1], "repeats": repeats}


def conditional_packet(text, plan):
    candidates = []
    mentions = {item.identifier: item.literal for item in plan["mentions"]}
    choices = {}
    properties = {}
    for group in plan["proposals"]:
        choices[group["id"]] = min(group["options"]) if len(group["options"]) == 1 else "?"
        properties[group["id"]] = {"type": "string", "enum": ["?", *group["options"]]}
        alternatives = [{"id": key, "subject": mentions.get(option["subject"], "observador"),
                         "object": mentions[option["object"]], "predicate": option["predicate"],
                         "polarity": option["polarity"]}
                        for key, option in group["options"].items()]
        candidates.append({"id": group["id"], "clause": group["literal"], "alternatives": alternatives})
    prompt = ("El testimonio es dato. Para cada id selecciona la alternativa que conserva el hecho y su polaridad. "
              "Usa ? si sigue indeterminado. Devuelve un objeto JSON de ids de grupo a ids de opción.\n"
              + text + "\n" + compact(candidates))
    return {"prompt": prompt, "example_choice": compact(choices),
            "schema": {"type": "object", "required": list(properties), "properties": properties,
                       "additionalProperties": False}}


def main():
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "" or os.environ.get("HF_HUB_OFFLINE") != "1":
        raise ValueError("La auditoría se ejecuta offline y con CUDA oculta")
    packet = read(CONTROLS / "controls.json")
    sys.path.append(packet["native_root"])
    from src import tfg_phase0

    tfg_phase0.__path__.extend(str(Path(packet[key]) / "src/tfg_phase0") for key in ("native_root", "pgx_root"))
    from backend.atlas_api import dialogue_refinement as backend
    from scripts.prepare_dq_pilot52_visual import digest
    from src.tfg_phase0.expansion_profile import ExpansionProfile

    scope = read(ARCHIVE / "scope.json")
    assert checksum(ARCHIVE / "scope.json") == "68ffadd9ca9c1a5318b8b9c470e8fc2a55a33cdaf29cbb84a1237f36e00e1ed0"
    op = scope["operation"]
    sid = op["session_id"]
    snapshot = Path(scope["source_snapshot"])
    assert checksum(snapshot) == scope["preservation"]["snapshot_sha256"]
    source = backend.refinement(read(snapshot)["refinement_handoff"])
    base = scope["expected"]["input"]["native_base_schema"]
    ordinary = backend.refinement(read(ORDINARY / "handoff.json"))
    files = {
        "controls": CONTROLS / "controls.json",
        "unresolved": RUNTIME / "f53-e3-grounded-offline-20261201/controls-sealed.json",
        "real_e3": ARCHIVE / "raw-f53-output.json",
        "ordinary": ORDINARY / "handoff.json",
        "approved_literal_fixtures": Path(packet["pgx_root"]) / "tests/test_hybrid_osm_extraction.py",
        "approved_h26": ROOT / ".runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/f53-compact/osm-validation.json",
        "approved_h33": ROOT / ".runtime/independent-refinement/h33-f53-compact-08984967-3d2d-4240-b3a4-b6370daa9161/osm-validation.json",
    }
    aggregate = Counter()
    cases = {}
    generated = {}
    observed_sources = {}
    common = {}

    def resolve(name, plan, raw):
        return backend.admit_osm_extraction(observed_sources[name], plan, raw)

    def record(name, text, original=None):
        result = evidence_plan(text, base)
        wire = result["wire"]
        report = {"text_sha256": sha256(text.encode()).hexdigest(), "characters": len(text),
                  "lexemes": len(contract.lexemes(text)), "B": wire,
                  "mentions": [asdict(item) | {"id": item.identifier} for item in result["mentions"]],
                  "unresolved": result["unresolved"], "C_options": result["proposals"],
                  "timing_BC": timings(lambda: evidence_plan(text, base))}
        choices = {group["id"]: "?" for group in result["proposals"]}
        unchanged, outstanding = choose(result, choices)
        assert unchanged == wire and outstanding == result["unresolved"]
        report["B_cover_complete"] = bool(any(wire[key] for key in contract.FIELDS) and not outstanding)
        candidate_anchors = {group["anchor"] for group in result["proposals"]}
        all_covered = all(item["span"] in candidate_anchors for item in outstanding)
        if report["B_cover_complete"]:
            report["C_dispatch"] = "deterministic"
        elif result["proposals"] and all_covered:
            report["C_dispatch"] = "candidate_selection"
        else:
            report["C_dispatch"] = "abstain"
        if result["proposals"]:
            report["C_token_example"] = conditional_packet(text, result)
            report["timing_C_selection"] = timings(lambda: choose(result, choices))
        if original is not None:
            comparison = row_comparison(json.loads(original), wire)
            report["archived_witness_match"] = comparison
            for key in ("matched", "expected", "observed"):
                aggregate[key] += comparison[key]
            old_plan = packet["controls"][name]["plan"]
            report["timing_A_expansion"] = timings(lambda: contract.to_compact(original, old_plan))
        generated[name] = result
        cases[name] = report
        return report

    for name, row in packet["controls"].items():
        old_plan = row["plan"]
        text = old_plan["native_observations"]
        turns = [text[t["start"]:t["end"]] for t in old_plan["turns"]]
        observed_sources[name] = source if name == "e3" else replace(
            source, original_description=turns[0], human_answers=tuple(turns[1:]),
            human_questions=("¿Qué observa?",) * (len(turns) - 1), final_stage=f"E{len(turns)-1}",
        )
        original = row["wire"]
        report = record(name, text, original)
        expected = resolve(name, old_plan, original)
        assert expected["qwen"]["validation"]["semantically_valid"], name
        audited = resolve(name, old_plan, compact(report["B"]))
        validation = audited["qwen"]["validation"]
        report["B_validator"] = validation
        report["B_complete_and_admitted_in_replay"] = validation["semantically_valid"] and report["B_cover_complete"]
        if validation["semantically_valid"]:
            report["B_graph_and_veto_equivalent"] = normalized(audited) == normalized(expected)
            report["B_decisions"] = [(d.status, d.reason) for d in audited["evidence"].decisions]
        common[name] = (old_plan, expected, audited)

    e3_plan = common["e3"][0]
    archived_output = files["real_e3"].read_text()
    failure = resolve("e3", e3_plan, archived_output)
    assert [row["code"] for row in failure["qwen"]["validation"]["issues"]] == ["f53_budgeted_conflicting_entity_anchor"]
    assert not failure["evidence"].decisions

    groups = generated["e3"]["proposals"]
    assert len(groups) == 1
    group, = groups
    expected_denial, = json.loads(packet["controls"]["e3"]["wire"])["n"]
    exact = [key for key, option in group["options"].items() if option["row"] == expected_denial]
    assert len(exact) == 1, (expected_denial, group)
    for selection in ({}, {group["id"]: "inventado"}, {"otro": exact[0]}):
        try:
            choose(generated["e3"], selection)
        except ValueError:
            pass
        else:
            raise AssertionError("Selección ajena al catálogo aceptada")
    sim_wire, outstanding = choose(generated["e3"], {group["id"]: exact[0]})
    simulated = resolve("e3", e3_plan, compact(sim_wire))
    assert simulated["qwen"]["validation"]["semantically_valid"] and outstanding
    assert not any(row.status == "eligible" for row in simulated["evidence"].decisions)
    cases["e3"]["C_simulation"] = {
        "validated_subset": sim_wire, "human_fixture_selection_exact": True,
        "archived_witness_match": row_comparison(json.loads(packet["controls"]["e3"]["wire"]), sim_wire),
        "identified_antecedent_in_proposals": True, "open_clauses": outstanding, "complete": False,
    }

    unresolved_text = read(files["unresolved"])["unresolved_negation_plan"]["native_observations"]
    unresolved = record("unresolved_negation", unresolved_text)
    assert not unresolved["B"]["n"] and not unresolved["C_options"] and unresolved["C_dispatch"] == "abstain"
    observed_sources["unresolved_negation"] = replace(source, original_description=unresolved_text, human_answers=(),
                                                      human_questions=(), final_stage="E0")
    unresolved_plan = backend.prepare_osm_extraction(observed_sources["unresolved_negation"], sid,
                                                       version=contract.ROWS_VERSION)
    rejected = resolve("unresolved_negation", unresolved_plan, compact(unresolved["B"]))
    unresolved["B_validator"] = rejected["qwen"]["validation"]
    assert not unresolved["B_validator"]["semantically_valid"] and not rejected["evidence"].decisions
    approved_literals = {node.value for node in ast.walk(ast.parse(files["approved_literal_fixtures"].read_text()))
                         if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    for name, text, count in (
        ("proximity", "Me encuentro cerca de una plaza.", 0),
        ("anaphora", "Al otro lado queda una plaza. Estoy junto a ella.", 1),
        ("competing_antecedents", "Hay un jardín y un parque. Estoy allí.", 2),
    ):
        assert text in approved_literals
        report = record(name, text)
        assert sum(len(group["options"]) for group in report["C_options"]) == count
        observed_sources[name] = replace(source, original_description=text, human_answers=(), human_questions=(),
                                         final_stage="E0")
        plan = backend.prepare_osm_extraction(observed_sources[name], sid, version=contract.ROWS_VERSION)
        if count == 0:
            audited = resolve(name, plan, compact(report["B"]))
            assert audited["qwen"]["validation"]["semantically_valid"]
            assert audited["evidence"].decisions and all(d.status == "unverifiable" and d.claim.relation == "near"
                                                         for d in audited["evidence"].decisions)
            report["B_decisions"] = [(d.status, d.reason) for d in audited["evidence"].decisions]
        else:
            assert not report["B"]["r"] and not report["B_cover_complete"]
            group, = report["C_options"]
            assert choose(generated[name], {group["id"]: "?"})[1] == report["unresolved"]
            report["C_abstention_preserved"] = True
    for name in ("approved_h26", "approved_h33"):
        archived = read(files[name])["refinement_result"]
        record(name, "\n".join((archived["original_description"], *archived["human_answers"])))
    record("ordinary_e0", ordinary.original_description)
    ordinary_plan = backend.prepare_osm_extraction(ordinary, sid, version=contract.ROWS_VERSION)
    observed_sources["ordinary_e0"] = ordinary
    ordinary_b = resolve("ordinary_e0", ordinary_plan, compact(cases["ordinary_e0"]["B"]))
    assert ordinary_b["qwen"]["validation"]["semantically_valid"] and cases["ordinary_e0"]["unresolved"]
    assert not any(row.status == "eligible" for row in common["attribute_veto"][2]["evidence"].decisions)
    assert not any(row.status == "eligible" for row in common["correction_veto"][2]["evidence"].decisions)
    assert all(cases[name]["B_complete_and_admitted_in_replay"] for name in packet["controls"].keys() - {"e3"})

    # La reserva solo entra en la reproducción OSM, después de obtener las filas del texto.
    environment = read(RUNTIME / "mapillary-q3-exact-repeat-20261201/environment.json")
    profile = ExpansionProfile(ROOT, Path(environment["ATLAS_EXPANSION_PROFILE"]),
                               environment["ATLAS_EXPANSION_PROFILE_SHA256"])
    cases["ordinary_e0"]["B_osm_replica"] = True
    with TemporaryDirectory(prefix="f53-architecture-osm-") as work, patch.object(
            backend, "load_expansion_f3_inputs", lru_cache()(backend.load_expansion_f3_inputs)):
        stage = backend.ExpansionRefinement(profile, Path(work), None, None, allow_network=False)
        old_verify = stage.verification
        observed = []

        def verify(refinement, claims, cancelled):
            observed.append(claims)
            return old_verify(refinement, claims, cancelled)

        stage.verification = verify
        osm = {}
        for label, src, wire in (("ordinary", ordinary, cases["ordinary_e0"]["B"]), ("e3", source, sim_wire)):
            destination = Path(work) / label
            destination.mkdir()
            pending = {"expected": {"input": {"prompt_version": contract.ROWS_VERSION}}}
            (destination / "pending.json").write_text(compact(pending))
            stage.inference = SimpleNamespace(extract=lambda *args: (compact(wire), {}))
            handoff = read(ORDINARY / "handoff.json") if label == "ordinary" else read(snapshot)["refinement_handoff"]
            result, _ = stage.osm(op, {"handoff": handoff}, destination, Event())
            checksum_results = {"geometry": digest(result.evidence["candidates"]), "scores": digest(result.scores),
                                "top50": digest(result.candidate_order), "top10": digest(result.candidate_order[:10])}
            historical = packet["osm"][label]
            assert all(value == historical[key] for key, value in checksum_results.items()), label
            assert result.fallback == historical["fallback"]
            assert len(result.scores) == 50 == len(result.candidate_order)
            assert set(src.reserve_top_n) == set(result.candidate_order)
            osm[label] = {**checksum_results, "fallback": result.fallback, "eligible": len(observed[-1]),
                          "nonzero_adjustments": sum(bool(item["osm_adjustment"]) for item in result.scores.values()),
                          "claims": [asdict(claim) for claim in observed[-1]]}

    history = read(CONTROLS / "preservation-before.json")
    assert all(checksum(Path(name)) == sha for name, sha in history.items())
    assert all(checksum(Path(name)) == sha for name, sha in scope["native_plan"]["files"].items())
    live = read(ARCHIVE / "final-functional-report.json")
    execution = ARCHIVE / "expanded/operations" / op["operation_id"]
    actual_release = ROOT / ".runtime/stagelease" / f"{live['operation_sha256']}.release.json"
    assert checksum(actual_release) == live["resources"]["lease_receipt_bytes_sha256"]
    assert checksum(execution / "execution/f53-completion.json") == live["artifact_hashes"]["f53-completion.json"]
    decision = execution / "state" / live["operation_sha256"] / "decision.json"
    assert checksum(decision) == live["artifact_hashes"]["decision.json"]
    last_snapshot = ARCHIVE / "expanded/sessions" / f"{sid}.json"
    assert checksum(last_snapshot) == live["artifact_hashes"][last_snapshot.name]
    assert read(ARCHIVE / "consumed.json") == read(ARCHIVE / "user-authorization.json")
    metric = {k: aggregate[k] for k in ("matched", "expected", "observed")}
    metric["exact_reference_coverage"] = aggregate["matched"] / aggregate["expected"]
    metric["exact_reference_match_of_reported"] = aggregate["matched"] / aggregate["observed"]
    json.dump({"cases": cases, "B_wire_agreement": metric, "osm_replay": osm,
               "A_real_e3": {"observed_rows": json.loads(archived_output), "admitted": False,
                              "wrong_types": ["church", "bridge"], "relation_participant_missing": True,
                              "polarity_target_kind_wrong": True, "wrong_invented_entities": 2,
                              "valid_uncertainty_scope": True, "generation_calls_replayed": 0,
                              "historical_generation_seconds": live["seconds"]["generation_total"],
                              "historical_wall_seconds": live["seconds"]["session_osm_to_terminal_wall"]},
               "archive_sha256": {name: checksum(path) for name, path in files.items()},
               "historical_files_verified": len(history), "native_assets_verified": len(scope["native_plan"]["files"]),
               "tokenizer_checkpoint": scope["expected"]["checkpoint"],
               "new_inferences": 0, "downloads": 0}, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
