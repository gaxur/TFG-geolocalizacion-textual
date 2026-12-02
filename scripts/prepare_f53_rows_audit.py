#!/usr/bin/env python3
"""Compara admisión y OSM con testigos y expedientes autorizados, sin workers."""

import argparse
from dataclasses import asdict, replace
from functools import lru_cache
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def compact(document):
    return json.dumps(document, ensure_ascii=False, separators=(",", ":"))


def as_rows(wire):
    """Transcribe rangos ya anotados en los testigos v7, sin interpretar texto."""
    from src.tfg_phase0.f53_budgeted_contract import FIELDS

    original = json.loads(wire)
    result = {field: [] for field in FIELDS}
    referenced = set()

    def entity(idx):
        if idx == "0":
            return idx
        referenced.add(int(idx))
        return original["e"][int(idx) - 1].replace(":", "@")

    def attribute(value):
        idx, rest = value.split(":", 1)
        return f"{entity(idx)}:{rest}"

    def relation(value):
        predicate, subject, objects, rest = value.split(":", 3)
        targets = ",".join(entity(idx) for idx in objects.split(","))
        return f"{predicate}:{entity(subject)}:{targets}:{rest}"

    convert = {"e": lambda value: value.replace(":", "@"), "t": attribute, "r": relation}
    denied = set()
    for row in original["n"]:
        target, span = row.split(":")
        kind, index = target[0], int(target[1:])
        denied.add((kind, index))
        if kind == "e":
            referenced.add(index)
        result["n"].append(f"{span}:{kind}:{convert[kind](original[kind][index - 1])}")
    for kind in ("t", "r"):
        result[kind] = [convert[kind](value) for index, value in enumerate(original[kind], 1)
                        if (kind, index) not in denied]
    for row in original["a"]:
        code, span, *link = row.split(":")
        suffix = ""
        if link:
            target, index = link[0][0], link[0][1:]
            value = entity(index) if target == "e" else relation(original["r"][int(index) - 1])
            suffix = f":{target}:{value}"
        result["a"].append(f"{code}:{span}{suffix}")
    result["e"] = [convert["e"](value) for index, value in enumerate(original["e"], 1) if index not in referenced]
    result["o"] = original["o"]
    result["z"] = "c"
    return result


def normalized(audit):
    """Compara el grafo y los vetos por evidencia y rol, con IDs en orden literal."""
    extraction = audit["qwen"]["evidence"].extraction
    fields = {"e": extraction["entities"], "r": extraction["relations"],
              "n": extraction["negations"], "a": extraction["ambiguities"],
              "at": [attr for row in extraction["entities"] for attr in row["attributes"]]}
    keys = {"e": "entity_id", "r": "relation_id", "a": "ambiguity_id",
            "at": "attribute_id", "n": "negation_id"}
    aliases = {}
    for kind, rows in fields.items():
        key = keys[kind]
        for row in rows:
            evidence = row["evidence"]
            span = evidence["span"]
            signature = [kind, span["start"], span["end"]]
            if kind in {"at", "a", "n", "r"}:
                # Desambigua varias relaciones, dudas o negaciones sobre una cita.
                signature.extend(row.get(name) for name in ("predicate", "kind", "key", "value", "target_kind"))
                for ref in (row.get("subject"), *row.get("object_ids", []), row.get("target_id")):
                    signature.append(aliases.get(ref, ref))
            aliases[row[key]] = compact(signature)

    def clean(value):
        if isinstance(value, dict):
            return {k: clean(v) for k, v in value.items()}
        if isinstance(value, (tuple, list)):
            return [clean(v) for v in value]
        return aliases.get(value, value) if isinstance(value, str) else value

    facts = {kind: sorted((clean(row) for row in rows), key=compact) for kind, rows in fields.items()}
    for row in facts["e"]:
        row["attributes"].sort(key=compact)
    return {
        "facts": facts, "orientation": extraction["observer_orientation"],
        "admission": audit["qwen"]["validation"],
        "decisions": sorted((clean(asdict(row)) for row in audit["evidence"].decisions), key=compact),
        "fallback": audit["fallback"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior", type=Path, required=True, help="Expediente E3 v7")
    parser.add_argument("--environment", type=Path, required=True)
    parser.add_argument("--controls", type=Path, required=True, help="Controles v7 sellados")
    parser.add_argument("--v6-controls", type=Path, required=True)
    parser.add_argument("--ordinary", type=Path, required=True, help="Expediente F5.3 E0 ordinario archivado")
    args = parser.parse_args()

    from scripts.prepare_e3_refinement import install_environment, read

    environment = install_environment(args.environment, args.prior, socket=Path("/tmp/f53-rows-offline-unused.sock"))
    from backend.atlas_api import dialogue_refinement as backend
    from src.tfg_phase0 import f53_budgeted_contract as contract
    from src.tfg_phase0.expansion_profile import ExpansionProfile
    from src.tfg_phase0.dialogue_osm_extraction import prepare_extraction
    from src.tfg_phase0.compact_osm_extraction import expand_compact_output
    from src.tfg_phase0.f53_closure_evidence import STRUCTURED_PROMPT_VERSION
    from scripts.prepare_dq_pilot52_visual import digest

    scope = read(args.prior / "scope.json")
    operation = scope["operation"]
    sid = operation["session_id"]
    source_path = args.prior / "expanded/sessions" / f"{sid}.json"
    handoff = read(source_path)["refinement_handoff"]
    source = backend.refinement(handoff)
    controls = read(args.controls)
    v6 = read(args.v6_controls)["controls"]
    results = {}
    observations = {}
    witnesses = dict(controls["controls"])
    added = {
        "standalone": (("Veo una estación.",), {"e": ["k:2-3"]}),
        "attribute_veto": (("Estoy dentro del parque Olmo, con entrada norte.",), {
            "e": ["g:4-5:5"], "t": ["1:8:9:4-9"], "r": ["e:0:1:1-5"]}),
        "correction_veto": (("Estoy dentro del parque Olmo.", "Me corrijo, estoy dentro de una plaza."), {
            "e": ["g:4-5:5", "j:13-14"], "r": ["e:0:1:1-5", "e:0:2:10-14"]}),
    }
    for name, (turns, fields) in added.items():
        observed = replace(source, original_description=turns[0], human_answers=turns[1:],
                           human_questions=("¿Qué observa?",) * (len(turns) - 1), final_stage=f"E{len(turns) - 1}")
        old = backend.prepare_osm_extraction(observed, sid, version=contract.GROUNDED_VERSION)
        document = dict.fromkeys(contract.GROUNDED_FIELDS, []) | fields | {"z": "c"}
        witnesses[name] = {"extraction": old, "wire": compact(document)}
    for name, row in witnesses.items():
        old = row["extraction"]
        text = old["native_observations"]
        turns = [text[t["start"]:t["end"]] for t in old["turns"]]
        observed = source if name == "e3" else replace(
            source, original_description=turns[0], human_answers=tuple(turns[1:]),
            human_questions=("¿Qué observa?",) * (len(turns) - 1), final_stage=f"E{len(turns) - 1}",
        )
        new = backend.prepare_osm_extraction(observed, sid, version=contract.ROWS_VERSION)
        wire = compact(as_rows(row["wire"]))
        old_audit = backend.admit_osm_extraction(observed, old, row["wire"])
        audit = backend.admit_osm_extraction(observed, new, wire)
        assert audit["qwen"]["validation"]["semantically_valid"], (name, audit["qwen"]["validation"])
        prepared = normalized(audit)
        assert prepared == normalized(old_audit), name
        observations[name] = observed
        literal_prompt = prepare_extraction(observed, sid)["prompt"]
        literal_compact = contract.to_compact(row["wire"], old)
        literal_document = expand_compact_output(literal_compact, old["native_base_schema"])

        variants = {
            "literal": {"prompt": literal_prompt, "wire": compact(literal_document),
                        "cross_references": sum(sum(ref != "observer" for ref in (r["subject"], *r["object_ids"]))
                                                for r in literal_document["relations"])
                        + sum(len(a["entity_ids"]) + len(a["relation_ids"]) for a in literal_document["ambiguities"])
                        + len(literal_document["negations"])},
            "v7": {"prompt": old["prompt"], "wire": row["wire"]},
            "rows": {"prompt": new["prompt"], "wire": wire, "cross_references": 0},
        }
        for version in ("v6", "v7"):
            comparison = v6.get(name) if version == "v6" else row
            if comparison is None:
                continue
            document = json.loads(comparison["wire"])
            variants[version] = {
                "prompt": comparison["extraction"]["prompt"], "wire": comparison["wire"],
                "cross_references": (sum(sum(ref != "0" for ref in [r.split(":")[1], *r.split(":")[2].split(",")])
                                         for r in document["r"]) + len(document["t"]) + len(document["n"])
                                     + sum(a.count(":") - 1 for a in document["a"])),
            }
        results[name] = {"plan": new, "wire": wire, "validation": audit["qwen"]["validation"],
                         "equivalent_graph_selectors_vetoes": True, "variants": variants,
                         "decisions": prepared["decisions"]}
    results["e3"]["variants"]["literal_structured"] = {
        "prompt": backend.prepare_osm_extraction(source, sid, version=STRUCTURED_PROMPT_VERSION)["prompt"],
        "wire": contract.to_compact(controls["controls"]["e3"]["wire"], controls["controls"]["e3"]["extraction"]),
        "cross_references": results["e3"]["variants"]["v7"]["cross_references"],
    }

    def wire_change(name, **fields):
        return compact({**json.loads(results[name]["wire"]), **fields})

    e3 = json.loads(results["e3"]["wire"])
    minimal = wire_change("e3", e=[], r=[])
    minimal_audit = backend.admit_osm_extraction(source, results["e3"]["plan"], minimal)
    assert minimal_audit["qwen"]["validation"]["semantically_valid"]
    assert len(minimal_audit["evidence"].decisions) == 1
    results["e3"]["variants"]["rows_polarity_only"] = {
        "prompt": results["e3"]["plan"]["prompt"], "wire": minimal, "cross_references": 0,
    }
    containment = json.loads(results["containment"]["wire"])
    cases = {
        "missing_negation": ("e3", wire_change("e3", n=[])),
        "missing_uncertainty": ("e3", wire_change("e3", a=[])),
        "missing_participant": ("e3", wire_change("e3", n=["117-124:r:m:l@103-104::103-124!"])),
        "unresolved": ("e3", wire_change("e3", n=[], z="x")),
        "legacy_v7": ("e3", read(args.prior / "expanded/operations" / operation["operation_id"]
                                / "execution/f53-completion.json")["raw_output"]),
        "legacy_v6": ("e3", read(Path(controls["archived_v6"]))["raw_output"]),
        "legacy_v5": ("e3", read(Path(controls["archived_completion"]))["raw_output"]),
        "empty": ("containment", compact(dict.fromkeys(contract.FIELDS, []) | {"z": "c"})),
        "incomplete": ("e3", results["e3"]["wire"][:-2]),
        "invented_predicate": ("containment", wire_change("containment", r=["z:0:j@4-5:1-5"])),
        "invalid_citation": ("containment", wire_change("containment", r=["e:0:j@9:1-5"])),
        "wrong_participant": ("e3", wire_change("e3", n=[e3["n"][0].replace("l@103-104", "l@20-21")])),
        "cross_turn": ("e3", wire_change("e3", n=[e3["n"][0].replace("103-124!", "4-124!")])),
        "false_predicate": ("e3", wire_change("e3", n=[e3["n"][0].replace(":r:m:", ":r:f:")])),
        "wrong_negative_target": ("e3", wire_change("e3", n=["117-124:e:d@119-124"])),
        "duplicate_row": ("containment", wire_change("containment", r=containment["r"] * 2)),
        "conflicting_entity": ("containment", wire_change("containment", e=["g@4-5"])),
        "duplicate_polarity": ("e3", wire_change("e3", r=[*e3["r"], e3["n"][0].split(":", 2)[2]])),
        "overflow": ("containment", wire_change("containment", z="x")),
        "uncertainty_asserted": ("linked_uncertainty", wire_change("linked_uncertainty", e=["a@2-6"])),
    }
    rejected = {}
    for key, (name, raw) in cases.items():
        audit = backend.admit_osm_extraction(observations[name], results[name]["plan"], raw)
        validation = audit["qwen"]["validation"]
        assert not validation["semantically_valid"] and not audit["evidence"].decisions, (key, validation)
        rejected[key] = {"case": name, "wire": raw, "issues": [item["code"] for item in validation["issues"]]}

    profile = ExpansionProfile(ROOT, Path(environment["ATLAS_EXPANSION_PROFILE"]),
                               environment["ATLAS_EXPANSION_PROFILE_SHA256"])
    assert not backend.visual_claims(source)

    def osm_runs(supplied, variants):
        with TemporaryDirectory(prefix="f53-rows-osm-") as directory:
            stage = backend.ExpansionRefinement(profile, Path(directory), None, None, allow_network=False)
            outcomes = []
            queries = []
            verify = stage.verification

            def observed_verification(source, claims, cancelled):
                queries.append(claims)
                return verify(source, claims, cancelled)

            with patch.object(backend, "load_expansion_f3_inputs", lru_cache()(backend.load_expansion_f3_inputs)):
                stage.verification = observed_verification
                for index, (version, raw) in enumerate(variants):
                    target = Path(directory) / str(index)
                    target.mkdir()
                    (target / "pending.json").write_text(compact({"expected": {"input": {"prompt_version": version}}}))
                    stage.inference = SimpleNamespace(extract=lambda *args: (raw, {}))
                    result, _ = stage.osm(operation, {"handoff": supplied}, target, Event())
                    outcomes.append(result)
            first, second = outcomes
            assert queries[0] == queries[1]
            assert (first.scores, first.candidate_order, first.fallback) == (second.scores, second.candidate_order, second.fallback)
            assert first.evidence["candidates"] == second.evidence["candidates"]
            assert len(second.scores) == 50 == len(second.candidate_order)
            visual = {}
            if supplied is handoff:
                def forbidden(*args, **kwargs):
                    raise AssertionError("El replay visual intentó adquirir fotos o lanzar un VLM")

                stage.cuda_visual_batch = forbidden
                stage.qualified_views = forbidden
                replay, telemetry = stage.vlm(
                    operation, {"handoff": handoff, "osm": asdict(second)}, Path(directory), Event(),
                )
                assert replay.fallback == "no_admitted_visual_claim"
                assert replay.candidate_order == second.candidate_order
                assert not telemetry["visual_workers"] and not replay.evidence["physical_results"]
                visual = {"visual_fallback": replay.fallback, "vlm_calls": 0}
            return {**visual, "eligible": len(queries[1]), "geometry": digest(second.evidence["candidates"]),
                    "scores": digest(second.scores), "top50": digest(second.candidate_order),
                    "top10": digest(second.candidate_order[:10]), "fallback": second.fallback,
                    "nonzero_adjustments": sum(bool(item["osm_adjustment"]) for item in second.scores.values())}

    def eligibility(name, raw):
        audit = backend.admit_osm_extraction(observations[name], results[name]["plan"], raw)
        assert audit["qwen"]["validation"]["semantically_valid"]
        return [row.claim for row in audit["evidence"].decisions if row.status == "eligible"]

    assert not eligibility("attribute_veto", results["attribute_veto"]["wire"])
    assert len(eligibility("attribute_veto", wire_change("attribute_veto", t=[]))) == 1
    assert not eligibility("correction_veto", results["correction_veto"]["wire"])
    assert all(row["status"] == "unverifiable" for row in results["e3"]["decisions"])
    assert len(results["e3"]["decisions"]) == 3

    ordinary = read(args.ordinary / "handoff.json")
    ordinary_raw = read(args.ordinary / "execution/result.json")["result"]["raw_output"]
    ordinary_source = backend.refinement(ordinary)
    assert ordinary_source.original_description.startswith("Estoy dentro de una plaza.")
    ordinary_plan = backend.prepare_osm_extraction(ordinary_source, sid, version=backend.COMPACT_PROMPT_VERSION)
    aliases = contract.codebooks(ordinary_plan["native_schema"])
    square = next(code for code, kind in aliases["e"].items() if kind == "square")
    inside = next(code for code, kind in aliases["r"].items() if kind == "inside")
    lite = dict.fromkeys(contract.FIELDS, []) | {"r": [f"{inside}:0:{square}@4-5@5:1-5"], "z": "c"}

    # Demuestra el camino geométrico histórico con su misma reserva y su
    # única afirmación elegible. Las tres relaciones antiguas restantes
    # carecen del referente explícito dentro de su cita según v7 y filas.
    historical = osm_runs(ordinary, ((backend.COMPACT_PROMPT_VERSION, ordinary_raw),
                                     (contract.ROWS_VERSION, compact(lite))))
    assert historical["eligible"] and historical["nonzero_adjustments"]
    e3_osm = osm_runs(handoff, ((contract.GROUNDED_VERSION, controls["controls"]["e3"]["wire"]),
                               (contract.ROWS_VERSION, results["e3"]["wire"])))
    assert not e3_osm["eligible"]
    print(json.dumps({"controls": results, "rejected": rejected, "osm": {"e3": e3_osm, "ordinary": historical},
                      "historical_scope": str(args.prior / "scope.json"),
                      "checkpoint": scope["expected"]["checkpoint"],
                      "native_root": environment["ATLAS_DIALOGUE_NATIVE_ROOT"],
                      "pgx_root": environment["ATLAS_INTERACTIVE_REFINEMENT_SOURCE"],
                      "e3_visual_claims": 0, "generation_calls": 0, "downloads": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
