"""Criterios predeclarados sobre texto sintético independiente."""

import json

import pytest

from src.tfg_phase0.dialogue_osm_extraction import prepare_extraction
from src.tfg_phase0.hybrid_osm_extraction import finalize_hybrid_extraction
from src.tfg_phase0.osm_geometry_verifier import RefinementResult


CASES = (
    ("Estoy en una plaza.", (), "inside", "eligible"),
    ("Me encuentro dentro de un parque.", (), "inside", "eligible"),
    ("Estoy situada en el interior de un jardín.", (), "inside", "eligible"),
    ("Me encuentro cerca de una plaza.", (), "near", "unverifiable"),
    ("Veo una plaza.", (), None, None),
    ("Hay un parque enfrente.", (), None, None),
    ("Tengo una plaza a mi derecha.", (), None, None),
    ("No estoy dentro del parque.", (), None, None),
    ("Quizá estoy en un parque.", (), None, None),
    ("Estoy en una plaza o en un parque.", (), None, None),
    ("Estoy en ese jardín.", (), None, None),
    ("Estoy en una plaza. Veo un parque y un puente.", (), "inside", "eligible"),
    ("Estoy en una plaza. Estoy junto a un parque.", (), None, None),
    ("Estoy dentro de un parque.", ("Me corrijo, estoy fuera.",), None, None),
    ("Estoy dentro de un parque.", ("No, ya salí.",), None, None),
    ("Estoy dentro de un parque.", ("La fuente es de piedra.",), "inside", "eligible"),
    ("Contó que estaba aquí. Estoy cerca de un jardín si no me equivoco.", (), None, None),
    ("El diario dice: «Es tarde. Estoy en una plaza».", (), None, None),
    ("Estoy en una plaza. Rectifico, junto al puente.", (), None, None),
    ("Es un ejemplo hipotético. Estoy en una plaza.", (), None, None),
    ("La nota dice 'Es tarde. Estoy en una plaza.'", (), None, None),
)


def compare(text, answers=(), raw='{"e":[],"r":[]}', *, independent_literal=False):
    refinement = RefinementResult(text, text, answers, f"E{len(answers)}", {}, tuple(map(str, range(50))),
                                  human_questions=("¿Puedes precisar?",) * len(answers))
    plan = prepare_extraction(refinement, "synthetic", compact=True)
    return finalize_hybrid_extraction(refinement, plan, raw, independent_literal=independent_literal)


@pytest.mark.parametrize("text,answers,predicate,status", CASES)
def test_original_location_acceptance(text, answers, predicate, status):
    result = compare(text, answers)
    if predicate is None:
        assert not result["deterministic"].claims
        assert result["evidence"] == result["qwen"]["evidence"]
        assert result["fallback"] == "no_eligible_osm_claim"
        return
    assert result["deterministic_validation"]["semantically_valid"]
    [row] = result["evidence"].decisions
    assert (row.claim.relation, row.status) == (predicate, status)
    unit = result["deterministic_provenance"][row.claim_id]
    start, stop = unit["source_span"]
    assert unit["turn"] == 0 and unit["evidence"] == text[start:stop]
    assert unit["literal_unit_id"].startswith("original-sha256:")
    assert result["fallback"] == (None if status == "eligible" else "no_eligible_osm_claim")


@pytest.mark.parametrize("text,entity,area,selected_source", (
    ("Estoy dentro de un parque.", "un parque", "park", "qwen"),
    ("Estoy en una plaza.", "una plaza", "square", "deterministic"),
))
def test_duplicate_contributes_one_claim(text, entity, area, selected_source):
    raw = json.dumps({
        "e": [{"t": area, "q": entity}],
        "r": [{"p": "inside", "s": 0, "o": [1], "q": text[:-1]}],
    })
    result = compare(text, raw=raw)
    [claim] = result["evidence"].claims
    assert (claim.claim_id == "r1") == (selected_source == "qwen")
    assert sorted(row.status for row in result["evidence"].decisions) == ["duplicate", "eligible"]
    assert result["deterministic"].decisions[0].status == "eligible"
    assert result["qwen"]["evidence"].decisions[0].status in ("eligible", "unverifiable")


def test_malformed_model_result_keeps_exact_fallback():
    result = compare("Estoy dentro de un parque.", raw='{"e":')
    assert result["deterministic"].decisions[0].status == "eligible"
    assert result["evidence"] == result["qwen"]["evidence"]
    assert result["fallback"] == "no_eligible_osm_claim"


@pytest.mark.parametrize("raw", (
    '{"e":',
    '{"e":[{"t":"park","q":"un parque"}],"r":[{"p":"around","s":0,"o":[1],"q":"Estoy dentro de un parque"}]}',
    '{"e":[{"t":"park","q":"un parque inventado"}],"r":[]}',
    None,
))
def test_independent_literal_stays_separate_when_model_is_rejected(raw):
    admitted = compare("Estoy dentro de un parque.", raw=raw, independent_literal=True)
    assert not admitted["qwen"]["validation"]["semantically_valid"]
    assert not admitted["qwen"]["evidence"].claims
    assert admitted["qwen"]["raw_output"] == raw
    assert admitted["evidence"] == admitted["deterministic"]
    assert admitted["evidence"].claims[0].claim_id == "deterministic-observer-es/v1#r1"
    assert admitted["fallback"] is None

    blocked = compare("Estoy dentro de un parque.", ("Rectifico, estoy fuera.",), raw,
                      independent_literal=True)
    assert not blocked["evidence"].claims
    assert blocked["fallback"] == "no_eligible_osm_claim"


@pytest.mark.parametrize("text,answers,expected", (
    ("Estoy situada dentro de un parque cercado. Veo un puente.", (), ("inside", "eligible")),
    ("Me sitúo en una plaza peatonal. A lo lejos hay un jardín.", (), ("inside", "eligible")),
    ("Yo estoy cerca de un jardín pequeño.", (), ("near", "unverifiable")),
    ("Hay un jardín y un parque. Estoy allí.", (), None),
    ("Al otro lado queda una plaza. Estoy junto a ella.", (), None),
    ("Estoy dentro de un parque. Veo una plaza.", ("Allí estaba antes. Ahora estoy fuera.",), None),
    ("Desde el puente veo una plaza. Hay un parque al fondo.", (), None),
    ("No estoy en una plaza; solo veo una desde la estación.", (), None),
    ("Estoy en una plaza o quizás en un jardín.", (), None),
    ("Estoy en una plaza. Veo un banco.", ("Tiene respaldo de madera.",), ("inside", "eligible")),
))
def test_independent_location_holdout(text, answers, expected):
    result = compare(text, answers)
    actual = tuple((row.claim.relation, row.status) for row in result["evidence"].decisions)
    assert actual == ((expected,) if expected else ())
    if expected is None or expected[1] != "eligible":
        assert result["fallback"] == result["qwen"]["fallback"] == "no_eligible_osm_claim"


@pytest.mark.parametrize("name", (None, "plaza"))
def test_independent_sources_merge_same_generic_literal(name):
    entity = {"t": "square", "q": "una plaza"}
    if name is not None:
        entity["n"] = name
    raw = json.dumps({"e": [entity], "r": [
        {"p": "inside", "s": 0, "o": [1], "q": "Estoy dentro de una plaza"},
        {"p": "next_to", "s": 0, "o": [1], "q": "Los bancos están alrededor"},
    ]})
    result = compare("Estoy dentro de una plaza. Los bancos están alrededor.", raw=raw,
                     independent_literal=True)
    assert result["qwen"]["validation"]["semantically_valid"]
    rows = result["evidence"].decisions
    assert [row.status for row in rows] == ["duplicate", "unverifiable", "eligible"]
    canonical = rows[-1].claim
    assert canonical.target.name is None
    assert canonical.target.any_tags == (("place", "square"),)
    assert [row["producer"] for row in result["equivalent_sources"][canonical.claim_id]] == ["deterministic", "qwen"]


def test_proper_name_remains_in_its_literal_selector():
    answer = "Me encuentro dentro de la plaza Mayor."
    text = "Veo una plaza. " + answer
    raw = json.dumps({"e": [{"t": "square", "q": "la plaza Mayor", "n": "plaza Mayor"}], "r": [
        {"p": "inside", "s": 0, "o": [1], "q": answer[:-1]},
    ]})
    result = compare(text, raw=raw, independent_literal=True)
    assert result["qwen"]["validation"]["semantically_valid"]
    [claim] = result["evidence"].claims
    assert claim.target.name == "plaza Mayor"
    assert not result["equivalent_sources"]
