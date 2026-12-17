#!/usr/bin/env python3
"""Materializa controles offline de F5.3 sobre E3 y testimonios sintéticos."""

import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))


def controls(case, environment, *, grounded=False):
    from scripts.prepare_e3_refinement import install_environment, read

    install_environment(environment, case, socket=Path("/tmp/f53-probe-offline.sock"))
    from backend.atlas_api.dialogue_refinement import admit_osm_extraction, prepare_osm_extraction, refinement
    from src.tfg_phase0 import f53_budgeted_contract as bounded

    scope_file = case / "scope.json"
    source_sha = hashlib.sha256(scope_file.read_bytes()).hexdigest()
    assert source_sha == (
        "0ccf314a7ef1bf6b4ebfc52d574c90e85b1b51f3eb857b0df9c5f570f389bade" if grounded
        else "47aa5926d75732dace404ac925a44cdefe74dbd56b1fad9d43e990647952f62e")
    version = bounded.GROUNDED_VERSION if grounded else bounded.VERSION
    fields = bounded.GROUNDED_FIELDS if grounded else bounded.FIELDS
    scope = read(scope_file)
    operation = scope["operation"]
    source_path = case / "expanded/sessions" / f'{operation["session_id"]}.json'
    source = refinement(read(source_path)["refinement_handoff"])
    session_id = operation["session_id"]

    def scenario(observed, entries):
        plan = prepare_osm_extraction(observed, session_id, version=version)
        text = plan["native_observations"]
        words = bounded.lexemes(text)
        books = bounded.codebooks(plan["native_base_schema"])
        aliases = {key: {term: code for code, term in values.items()} for key, values in books.items()}
        wire = {key: [] for key in fields}

        def span(quote):
            start = text.index(quote)
            stop = start + len(quote)
            first = next(i for i, (left, _) in enumerate(words, 1) if left == start)
            last = next(i for i, (_, right) in enumerate(words, 1) if right == stop)
            return str(first) if first == last else f"{first}-{last}"

        for key, rows in entries.items():
            for kind, literal, *extra in rows:
                evidence = span(literal)
                if key == "e":
                    value = f"{aliases[key][kind]}:{evidence}"
                    if extra:
                        value += f":{span(extra[0])}"
                elif key == "r":
                    subject, object_ids, *flags = extra
                    value = f"{aliases[key][kind]}:{subject}:{object_ids}:{evidence}"
                    if flags:
                        value += flags[0]
                elif key == "a":
                    value = f"{aliases[key][kind]}:{evidence}"
                    if extra:
                        value += f":{extra[0]}"
                elif key == "t":
                    attribute, literal_value = extra
                    value = f"{kind}:{span(attribute)}:{span(literal_value)}:{evidence}"
                elif key == "o":
                    bearing, = extra
                    value = f"{evidence}:{kind}:{span(bearing)}"
                else:
                    value = f"{kind}:{evidence}"
                wire[key].append(value)
        wire["z"] = "c"
        return plan, wire

    def compact(document):
        return json.dumps(document, ensure_ascii=True, separators=(",", ":"))

    def synthetic(*parts):
        stage = f"E{len(parts) - 1}"
        return replace(source, original_description=parts[0], human_answers=parts[1:],
                       human_questions=tuple("¿Qué observa?" for _ in parts[1:]), final_stage=stage)

    def verify(plan, wire, expected, *, observed=source):
        audit = admit_osm_extraction(observed, plan, compact(wire))
        validation = audit["qwen"]["validation"]
        assert validation["semantically_valid"] == expected, validation
        if not expected:
            assert not audit["evidence"].decisions
        return {"validation": validation,
                "claim_decisions": {row.claim_id: row.status for row in audit["evidence"].decisions}}

    # Testigos escritos por el auditor. Nunca se usan como salida operativa.
    e3_plan, e3 = scenario(source, {
        "n": [("r3", "No forman un cruce convencional de cuatro calles")],
        "a": [("other", "No puedo confirmar si hay árboles ni decir de qué tipo son")],
        "e": [("other", "el espacio peatonal"), ("street", "Las calles"), ("intersection", "un cruce convencional de cuatro calles"),
              ("other", "una zona peatonal amplia"), ("building", "edificios de varias plantas"), ("building", "un edificio")],
        "r": [("unknown", "una zona peatonal amplia, rodeada de edificios de varias plantas", "4", "5", "!"),
              ("unknown", "Las calles son estrechas y desembocan en el espacio peatonal desde distintas direcciones", "2", "1", "!"),
              ("unknown", "Las calles son estrechas y desembocan en el espacio peatonal desde distintas direcciones. No forman un cruce convencional de cuatro calles",
               "2", "3", "!")],
    })
    multi_source = synthetic("Estoy dentro de un parque.",
                             "No hay un puente. Nunca cruzo el río. Tal vez haya un puesto. No sé si hay bancos.")
    multi_plan, multi = scenario(multi_source, {
        "n": [("e2", "No hay un puente"), ("r2", "Nunca cruzo el río")],
        "a": [("other", "Tal vez haya un puesto"), ("other", "No sé si hay bancos")],
        "e": [("park", "un parque"), ("bridge", "un puente"), ("river", "el río")],
        "r": [("inside", "Estoy dentro de un parque", "0", "1"),
              ("unknown", "Nunca cruzo el río", "0", "3", "!")],
    })
    active_source = synthetic("Estoy dentro de una plaza.")
    active_plan, active = scenario(active_source, {
        "e": [("square", "una plaza")], "r": [("inside", "Estoy dentro de una plaza", "0", "1")],
    })
    relation_source = synthetic("La avenida Olmo cruza la calle Tejo. Veo el puente a mi izquierda.")
    relation_plan, relation = scenario(relation_source, {
        "e": [("street", "La avenida Olmo", "Olmo"), ("street", "la calle Tejo", "Tejo"),
              ("bridge", "el puente")],
        "r": [("intersects", "La avenida Olmo cruza la calle Tejo", "1", "2"),
              ("left_of_observer", "Veo el puente a mi izquierda", "3", "0")],
    })
    rich_source = synthetic("Estoy entre un puente y una estación. El edificio Olmo tiene altura baja. Miro al norte, rumbo 15,5 grados.")
    rich_plan, rich = scenario(rich_source, {
        "e": [("bridge", "un puente"), ("station", "una estación"), ("building", "El edificio Olmo", "Olmo")],
        "r": [("between", "Estoy entre un puente y una estación", "0", "1,2")],
        "t": [("3", "El edificio Olmo tiene altura baja" if grounded else "altura baja", "altura", "baja")],
        "o": [("a", "Miro al norte, rumbo 15,5 grados", "15,5")],
    })
    valid = {
        "e3": verify(e3_plan, e3, True),
        "multiple": verify(multi_plan, multi, True, observed=multi_source),
        "containment": verify(active_plan, active, True, observed=active_source),
        "two_way_relation": verify(relation_plan, relation, True, observed=relation_source),
        "attributes_orientation_between": verify(rich_plan, rich, True, observed=rich_source),
    }
    assert "eligible" in valid["containment"]["claim_decisions"].values()
    multi_entity = multi["e"][1].split(":")[1]
    first_kind, first_span = multi["e"][0].split(":")
    cross = f"{first_kind}:{first_span.split('-')[0]}-{multi_entity.split('-')[-1]}"
    left = next(code for code, term in bounded.codebooks(active_plan["native_base_schema"])["r"].items()
                if term == "left_of_observer")
    invalid = {
        "wrong_negative_target": {**multi, "n": [multi["n"][0].replace("e2:", "e1:"), multi["n"][1]]},
        "unknown_index": {**multi, "n": [multi["n"][0].replace("e2:", "e9:"), multi["n"][1]]},
        "cross_turn": {**multi, "e": [cross, *multi["e"][1:]]},
        "overflow": {**multi, "z": "x"},
        "wrong_subject": {**multi, "r": [multi["r"][0].replace(":0:", ":3:"), multi["r"][1]]},
        "unsupported_direction": {**active, "r": [left + active["r"][0][1:]]},
        "duplicate_rows": {**multi, "e": [*multi["e"], multi["e"][0]]},
    }
    failed = {}
    for key, document in invalid.items():
        plan, observed = (active_plan, active_source) if key == "unsupported_direction" else (multi_plan, multi_source)
        try:
            failed[key] = verify(plan, document, False, observed=observed)
        except AssertionError as error:
            raise AssertionError(key) from error
    cases = {"e3": (e3_plan, e3), "multiple": (multi_plan, multi), "containment": (active_plan, active),
             "two_way_relation": (relation_plan, relation), "attributes_orientation_between": (rich_plan, rich)}
    extras = {}
    archived_v5 = archived_completion(case.with_name("f53-e3-cuda-qualification-20261201"))
    if grounded:
        uncertain_source = synthetic("Veo un puente tal vez bajo.")
        uncertain_plan, uncertain = scenario(uncertain_source, {
            "e": [("bridge", "un puente")],
            "a": [("other", "Veo un puente tal vez bajo", "e1")],
        })
        cases["linked_uncertainty"] = uncertain_plan, uncertain
        valid["linked_uncertainty"] = verify(uncertain_plan, uncertain, True, observed=uncertain_source)
        coordinated_source = synthetic("No hay un puente ni una iglesia. El edificio Olmo no tiene altura baja.")
        coordinated_plan, coordinated = scenario(coordinated_source, {
            "e": [("bridge", "un puente"), ("church", "una iglesia"), ("building", "El edificio Olmo", "Olmo")],
            "t": [("3", "El edificio Olmo no tiene altura baja", "altura", "baja")],
            "n": [("e1", "No hay un puente ni una iglesia"),
                  ("t1", "El edificio Olmo no tiene altura baja"),
                  ("e2", "No hay un puente ni una iglesia")],
        })
        cases["coordinated_negation_and_attribute"] = coordinated_plan, coordinated
        valid["coordinated_negation_and_attribute"] = verify(
            coordinated_plan, coordinated, True, observed=coordinated_source)
        unresolved_source = synthetic("No lo veo. Tal vez esté lejos.")
        unresolved_plan, unresolved = scenario(unresolved_source, {
            "n": [("_", "No lo veo")],
            "a": [("other", "Tal vez esté lejos")],
        })

        def changed(wire, field, index, value):
            rows = wire[field][:]
            rows[index] = value
            return {**wire, field: rows}

        codes = {word: code for code, word in bounded.codebooks(multi_plan["native_base_schema"])["r"].items()}
        n_anchor = multi["n"][0].split(":")[1]
        a_code, a_anchor = uncertain["a"][0].split(":")[:2]
        attribute = rich["t"][0]
        between = rich["r"][0]
        tests = {
            "attribute_entity_117": ("attributes_orientation_between", changed(rich, "t", 0, "117:" + attribute.split(":", 1)[1]), rich_source, True),
            "attribute_entity_zero": ("attributes_orientation_between", changed(rich, "t", 0, "0:" + attribute.split(":", 1)[1]), rich_source, True),
            "between_unknown_second_object": ("attributes_orientation_between", changed(rich, "r", 0, between.replace(":1,2:", ":1,9:")), rich_source, True),
            "unknown_relation_subject": ("containment", changed(active, "r", 0, active["r"][0].replace(":0:", ":117:")), active_source, True),
            "unknown_negation_target": ("multiple", changed(multi, "n", 0, f"r9:{n_anchor}"), multi_source, True),
            "unknown_ambiguity_target": ("linked_uncertainty", changed(uncertain, "a", 0, f"{a_code}:{a_anchor}:e2"), uncertain_source, True),
            "affirmative_negation_anchor": ("multiple", changed(multi, "n", 0, "e2:" + multi["e"][0].split(":")[1]), multi_source, True),
            "swapped_negation_anchors": ("multiple", {**multi, "n": multi["n"][::-1]}, multi_source, True),
            "wrong_uncertainty_anchor": ("linked_uncertainty", changed(uncertain, "a", 0, f"{a_code}:1:e1"), uncertain_source, True),
            "wrong_existing_attribute_entity": ("attributes_orientation_between", changed(rich, "t", 0, "1:" + attribute.split(":", 1)[1]), rich_source, False),
            "wrong_existing_ambiguity_entity": ("multiple", changed(multi, "a", 0, multi["a"][0] + ":e1"), multi_source, False),
            "wrong_existing_relation_subject": ("multiple", changed(multi, "r", 0, multi["r"][0].replace(":0:", ":3:")), multi_source, False),
            "duplicate_entity_same_anchor": ("containment", {**active, "e": [active["e"][0], "f:" + active["e"][0].split(":")[1]]}, active_source, False),
            "duplicate_entity_row": ("containment", {**active, "e": active["e"] * 2}, active_source, None),
            "unsupported_behind": ("containment", changed(active, "r", 0, codes["behind"] + active["r"][0][1:]), active_source, False),
            "unsupported_intersection": ("attributes_orientation_between", changed(rich, "r", 0, f'{codes["intersects"]}:0:1:' + between.split(":")[3]), rich_source, False),
            "duplicate_between_participant": ("attributes_orientation_between", changed(rich, "r", 0, between.replace(":1,2:", ":1,1:")), rich_source, False),
            "inverted_observer_roles": ("two_way_relation", changed(relation, "r", 1, relation["r"][1].replace(":3:0:", ":0:3:")), relation_source, False),
            "wrong_existing_negation_target": ("multiple", changed(multi, "n", 0, f"e1:{n_anchor}"), multi_source, False),
            "no_confirm_is_not_absence": ("multiple", {**multi, "e": [*multi["e"], "f:" + multi["a"][1].split(":")[1]]}, multi_source, False),
        }
        structural = {}
        for name, (case_name, wire, observed, blocked) in tests.items():
            extraction, _ = cases[case_name]
            failed[name] = verify(extraction, wire, False, observed=observed)
            if blocked is not None:
                structural[name] = {"case": case_name, "wire": compact(wire), "blocked": blocked}
        cases["unresolved_negation"] = unresolved_plan, unresolved
        failed["unresolved_negation"] = verify(unresolved_plan, unresolved, False, observed=unresolved_source)
        structural["unresolved_negation"] = {
            "case": "unresolved_negation", "wire": compact(unresolved), "blocked": False,
        }
        del cases["unresolved_negation"]
        extras = {"archived_v6": str(archived_completion(case)), "reference_controls": structural,
                  "unresolved_negation_plan": unresolved_plan}

    return {
        **extras,
        "source_scope_sha256": source_sha,
        "archived_completion": str(archived_v5),
        "historical_cpu_receipts": [
            str(case.parent / name / "final-functional-report.json") for name in
            ("mapillary-e3-refinement-final-20261201", "f53-e3-polarity-20261201")
        ],
        "controls": {key: {"extraction": plan, "wire": compact(raw)} for key, (plan, raw) in cases.items()},
        "semantic_checks": {"valid": valid, "rejected": failed},
    }


def archived_completion(case):
    scope = json.loads((case / "scope.json").read_bytes())
    return case / "expanded/operations" / scope["operation"]["operation_id"] / "execution/f53-completion.json"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("environment", type=Path)
    parser.add_argument("--grounded", action="store_true")
    args = parser.parse_args()
    print(json.dumps(controls(args.case.resolve(), args.environment.resolve(), grounded=args.grounded), ensure_ascii=False))
