from dataclasses import replace
import json

from src.tfg_phase0.compact_osm_extraction import COMPACT_FORMAT, COMPACT_PROMPT_VERSION
from src.tfg_phase0.dialogue_osm_extraction import finalize_extraction, prepare_extraction
from src.tfg_phase0.f5_geographic_extraction import literal_evidence_example
from src.tfg_phase0.osm_geometry_verifier import RefinementResult


def test_literal_turn_binding_and_automatic_neutrality():
    original = "Veo edificios."
    answer = "Estoy dentro de un parque."
    question = "¿Hay una fuente violeta?"
    refinement = RefinementResult(original, "", (answer,), "E1", {}, tuple(map(str, range(50))),
                                  human_questions=(question,))
    plan = prepare_extraction(refinement, "fixture")
    assert question not in plan["prompt"]
    assert plan["generation"]["max_attempts"] == 1
    entity = {"entity_id": "e1", "type": "park", "name": None, "negated": False, "attributes": [],
              "evidence": {"text": "un parque", "support": "explicit"}}
    relation = {"relation_id": "r1", "subject": "observer", "object_ids": ["e1"], "predicate": "inside",
                "reference_frame": "none", "negated": False, "evidence": {"text": answer, "support": "explicit"}}
    raw = {**literal_evidence_example(), "entities": [entity], "relations": [relation]}
    result = finalize_extraction(refinement, plan, json.dumps(raw))
    assert result["fallback"] is None and len(result["claim_ids"]["r1"]) == 64
    [claim] = result["evidence"].claims
    assert claim.source_turn == 1 and claim.source_span == (len(original) + 1, len(original) + 1 + len(answer))
    raw["relations"][0] = {**relation, "evidence": {"text": question, "support": "explicit"}}
    result = finalize_extraction(refinement, plan, json.dumps(raw))
    assert result["fallback"] and not result["evidence"].claims
    assert finalize_extraction(refinement, plan, '{"entities": null}')["fallback"]
    negative = replace(refinement, human_answers=("No estoy dentro de un parque.",))
    result = finalize_extraction(negative, prepare_extraction(negative, "fixture"), json.dumps({
        **raw, "relations": [{**relation, "negated": True, "evidence": {
            "text": negative.human_answers[0], "support": "explicit"}}],
        "negations": [{"negation_id": "n1", "target_kind": "relation", "target_id": "r1",
                       "evidence": {"text": negative.human_answers[0], "support": "explicit"}}],
    }))
    assert result["fallback"] and all(row.uncertain for row in result["evidence"].claims)


def test_compact_format_expands_ids_and_preserves_literal_admission():
    refinement = RefinementResult("Veo edificios.", "", ("Estoy dentro de un parque.",), "E1",
                                  {}, tuple(map(str, range(50))))
    plan = prepare_extraction(refinement, "fixture", compact=True)
    document = {"e": [{"t": "park", "q": "un parque"}],
                "r": [{"p": "inside", "s": 0, "o": [1], "q": "Estoy dentro de un parque"}]}
    native = json.dumps(document)
    result = finalize_extraction(refinement, plan, native)
    assert result["validation"]["semantically_valid"] and result["fallback"] is None
    [claim] = result["evidence"].claims
    assert claim.source_turn == 1
    assert claim.text == refinement.human_answers[0][:-1]
    assert result["evidence"].extraction["entities"][0]["entity_id"] == "e1"
    assert result["evidence"].extraction["relations"][0]["object_ids"] == ["e1"]
    invalid = [
        native[:-1],
        '{"e":[],"e":[],"r":[]}',
        json.dumps({**document, "e": [{"t": "park", "q": "un parque", "n": "Nombre inventado"}]}),
        json.dumps({**document, "r": [{**document["r"][0], "o": [2]}]}),
        json.dumps({**document, "r": [{**document["r"][0], "q": "Estoy dentro de una iglesia"}]}),
        json.dumps({**document, "r": [document["r"][0], document["r"][0]]}),
    ]
    for raw in invalid:
        rejected = finalize_extraction(refinement, plan, raw)
        assert not rejected["validation"]["semantically_valid"]
        assert not rejected["evidence"].claims


def test_compact_preserves_relations_and_negation_without_inventing_observer_containment():
    text = "Mi perro está dentro de un parque. Vivo al sur de Gran Vía y no hay un puente."
    refinement = RefinementResult(text, "", (), "E0", {}, tuple(map(str, range(50))))
    plan = prepare_extraction(refinement, "fixture", compact=True)
    document = {
        "e": [{"t": "park", "q": "un parque"}, {"t": "street", "n": "Gran Vía", "q": "Gran Vía"},
              {"t": "bridge", "q": "un puente"}],
        "r": [{"p": "inside", "s": 0, "o": [1], "q": "Mi perro está dentro de un parque"},
              {"p": "south_of", "s": 0, "o": [2], "q": "Vivo al sur de Gran Vía"}],
        "n": [{"t": "e", "i": 3, "q": "no hay un puente"}],
    }
    result = finalize_extraction(refinement, plan, json.dumps(document))
    assert result["validation"]["semantically_valid"]
    assert result["fallback"] == "no_eligible_osm_claim"
    extraction = result["evidence"].extraction
    assert extraction["relations"][1]["reference_frame"] == "cardinal"
    assert extraction["entities"][2]["negated"]
    assert extraction["negations"][0]["target_id"] == "e3"
    no_negation = replace(refinement, original_description=text.split(" y no")[0])
    positive = {**document, "e": document["e"][:2]}
    positive.pop("n")
    result = finalize_extraction(no_negation, prepare_extraction(no_negation, "fixture", compact=True),
                                 json.dumps(positive))
    assert result["validation"]["semantically_valid"] and result["fallback"] == "no_eligible_osm_claim"


def test_spatial_prompt_keeps_compact_contract_and_conservative_admission():
    text = (
        "Veo una plaza desde el mirador. Estoy cerca de un parque. "
        "La calle Abedul cruza la avenida Arce. La vía Aliso conduce hacia el jardín. "
        "El puente Sauce está al oeste de la estación Fresno."
    )
    refinement = RefinementResult(text, "", (), "E0", {}, tuple(map(str, range(50))))
    plan = prepare_extraction(refinement, "fixture", compact=True, compact_version=COMPACT_PROMPT_VERSION)
    previous = prepare_extraction(refinement, "fixture", compact=True)
    assert plan["prompt_version"] == COMPACT_PROMPT_VERSION
    assert previous["prompt_version"] == COMPACT_FORMAT
    assert plan["prompt_sha256"] != previous["prompt_sha256"]
    for key in ("native_format", "native_schema", "schema", "generation"):
        assert plan[key] == previous[key]

    entities = [
        ("square", "una plaza"), ("park", "un parque"), ("street", "La calle Abedul"),
        ("street", "la avenida Arce"), ("street", "La vía Aliso"), ("park", "el jardín"),
        ("bridge", "El puente Sauce"), ("station", "la estación Fresno"),
    ]
    document = {
        "e": [{"t": kind, "q": quote} for kind, quote in entities],
        "r": [
            {"p": "near", "s": 0, "o": [2], "q": "Estoy cerca de un parque"},
            {"p": "intersects", "s": 3, "o": [4], "q": "La calle Abedul cruza la avenida Arce"},
            {"p": "unknown", "s": 5, "o": [6], "q": "La vía Aliso conduce hacia el jardín", "u": True},
            {"p": "west_of", "s": 7, "o": [8], "q": "El puente Sauce está al oeste de la estación Fresno"},
        ],
    }
    result = finalize_extraction(refinement, plan, json.dumps(document))
    assert result["validation"]["semantically_valid"]
    assert result["fallback"] == "no_eligible_osm_claim"
    relations = result["evidence"].extraction["relations"]
    assert [relation["predicate"] for relation in relations] == ["near", "intersects", "unknown", "west_of"]
    assert relations[1]["subject"] == "e3" and relations[1]["object_ids"] == ["e4"]
    assert relations[2]["evidence"]["support"] == "linguistic_interpretation"
    assert relations[3]["reference_frame"] == "cardinal"
    assert finalize_extraction(refinement, previous, json.dumps(document))["evidence"] == result["evidence"]
