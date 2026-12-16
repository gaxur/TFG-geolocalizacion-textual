import json

import pytest

from src.tfg_phase0.f5_geographic_extraction import literal_evidence_example, parse_resolve_and_validate_extraction
from src.tfg_phase0.f53_closure_evidence import closure_issues, polarity_scopes, structured_schema


def evidence(text, *, support="explicit"):
    return {"text": text, "support": support}


def relation(quote, *, negated=False, predicate="unknown"):
    return {"relation_id": "r1", "subject": "observer", "predicate": predicate,
            "object_ids": ["e1"], "negated": negated, "reference_frame": "none", "evidence": evidence(quote)}


def entity(quote):
    return {"entity_id": "e1", "type": "bridge", "name": None, "attributes": [],
            "negated": False, "evidence": evidence(quote)}


def ambiguity(quote):
    return {"ambiguity_id": "a1", "kind": "other", "description": "Incertidumbre declarada", "entity_ids": [],
            "relation_ids": [], "evidence": evidence(quote)}


def codes(text, *, structured=False, **fields):
    raw = json.dumps({**literal_evidence_example(), **fields})
    document, validation = parse_resolve_and_validate_extraction(text, "es", (), raw)
    if not validation["semantically_valid"]:
        return {row["code"] for row in validation["issues"]}
    return {row["code"] for row in closure_issues(text, document, structured=structured)}


@pytest.mark.parametrize("literal", ["No puedo determinar si hay un puente", "No sé si hay un puente",
                                     "No está claro si hay un puente", "Tal vez hay un puente"])
def test_uncertainty_is_an_ambiguity_without_an_existence_verdict(literal):
    assert not codes(literal, ambiguities=[ambiguity(literal)])
    assert codes(literal, entities=[entity("un puente")], ambiguities=[ambiguity(literal)]) == {
        "f53_uncertainty_asserted"}
    assert codes(literal) >= {"f53_uncertainty_unanchored"}


def test_standalone_unconfirmed_answer_requires_uncertainty_literal():
    literal = "No puedo confirmarlo"
    assert not codes(literal, structured=True, ambiguities=[ambiguity(literal)])
    assert codes(literal, structured=True) == {"f53_uncertainty_unanchored"}


def test_missing_attribute_type_does_not_assert_its_referent():
    literal = "No puedo precisar el tipo de puente"
    assert not codes(literal, structured=True, ambiguities=[ambiguity(literal)])
    assert codes(literal, structured=True, entities=[entity("puente")], ambiguities=[ambiguity(literal)]) == {
        "f53_uncertainty_asserted",
    }


def test_absence_of_confirmation_cannot_support_a_negative_claim():
    literal = "No puedo verificar si estoy junto al puente"
    assert codes(literal, entities=[entity("puente")],
                 relations=[relation(literal, negated=True)], ambiguities=[ambiguity(literal)],
                 negations=[{"negation_id": "n1", "target_kind": "relation", "target_id": "r1",
                             "evidence": evidence(literal)}]) >= {
        "f53_uncertainty_asserted", "f53_negation_without_literal_denial"}


def test_denial_of_unavailable_relationship_keeps_literal_unknown_and_negation():
    text = "No accedo por el puente"
    negated = {"negation_id": "n1", "target_kind": "relation", "target_id": "r1", "evidence": evidence(text)}
    assert not codes(text, entities=[entity("el puente")], relations=[relation(text, negated=True)], negations=[negated])
    assert codes(text, entities=[entity("el puente")], relations=[relation(text, predicate="inside")]) == {"negation_lost"}


def test_unrelated_negation_does_not_cover_a_positive_inversion():
    denied = "No accedo por el puente"
    affirmative = "La pasarela es estrecha"
    negation = {"negation_id": "n1", "target_kind": "relation", "target_id": "r1",
                "evidence": evidence(affirmative)}
    assert codes(f"{denied}. {affirmative}.", entities=[entity("el puente")],
                 relations=[relation(denied, negated=True)], negations=[negation]) == {
        "f53_negation_unanchored", "f53_negation_without_literal_denial"}


def test_each_denial_is_checked_even_if_another_is_correctly_represented():
    denied = "No accedo por el puente"
    next_denial = "Nunca cruzo el río"
    negation = {"negation_id": "n1", "target_kind": "relation", "target_id": "r1",
                "evidence": evidence(denied)}
    positive = {**relation("cruzo el río", predicate="intersects"), "relation_id": "r2"}
    assert codes(f"{denied}. {next_denial}.", entities=[entity("el puente")],
                 relations=[relation(denied, negated=True), positive], negations=[negation]) == {
        "f53_negation_unanchored", "f53_negation_asserted_positive"}


def test_neutral_or_uncertain_polarity_preserves_literal_span_contract():
    assert codes("El puente es alto", entities=[entity("puente alto")]) == {"evidence_not_literal"}
    assert not codes("El puente es alto", entities=[entity("El puente")])


@pytest.mark.parametrize(("text", "expected"), [
    ("Hay un puente", []),
    ("El pavimento es de piedra", []),
    ("No solo hay árboles", []),
    ("No hay un puente", [("negated", "No hay un puente")]),
    ("No puedo confirmar si hay un puente", [("unconfirmed", "No puedo confirmar si hay un puente")]),
    ("No sé si hay un puente y no quedan bancos", [("unconfirmed", "No sé si hay un puente y no quedan bancos")]),
    ("No hay un puente ni papeleras", [("negated", "No hay un puente ni papeleras")]),
    ("No hay un puente y quizá haya bancos", [("negated", "No hay un puente"), ("uncertain", "quizá haya bancos")]),
    ("No hay bancos y no quedan puestos", [("negated", "No hay bancos"), ("negated", "no quedan puestos")]),
    ("Hay bancos. No hay bancos.", [("negated", "No hay bancos")]),
    ("Puede que no haya árboles", [("uncertain", "Puede que no haya árboles")]),
])
def test_polarity_scope_preserves_the_literal_without_imputing_information(text, expected):
    assert [(item.kind, text[item.start:item.end]) for item in polarity_scopes(text)] == expected


@pytest.mark.parametrize(("text", "minimum"), [
    ("Hay árboles", (None, None)),
    ("No hay árboles", (1, None)),
    ("No sé si hay árboles", (None, 1)),
    ("No hay bancos. Quizá hay árboles", (1, 1)),
    ("No hay bancos y no quedan puestos. Quizá hay árboles. Tal vez haya arbustos.", (2, 2)),
])
def test_required_arrays_and_conditional_minimums(text, minimum):
    base = {"required": ["e", "r"], "properties": {"n": {}, "a": {"items": {"required": ["k"]}}}}
    updated = structured_schema(base, tuple(polarity_scopes(text)))
    assert updated["required"] == ["e", "r", "n", "a"] and base["required"] == ["e", "r"]
    assert updated["properties"]["a"]["items"]["required"] == ["k", "q"]
    assert tuple(updated["properties"][key].get("minItems") for key in ("n", "a")) == minimum


def test_negative_relation_cannot_assert_absence_of_its_entity_or_link_an_unrelated_object():
    denied = "No accedo por el puente"
    text = f"{denied}. Detrás está el río."
    absence = {"negation_id": "n1", "target_id": "e1", "target_kind": "entity", "evidence": evidence(denied)}
    assert "f53_negation_entity_scope_unproven" in codes(
        text, structured=True, entities=[{**entity("el puente"), "negated": True}], negations=[absence])
    non_relation = {**absence, "target_id": "r1", "target_kind": "relation"}
    assert "f53_negative_relation_object_unanchored" in codes(
        text, structured=True, entities=[entity("el río")], relations=[relation(denied, negated=True)],
        negations=[non_relation])

    unrelated_marker = "No accedo por el puente sin descender del autobús"
    assert "f53_negation_entity_scope_unproven" in codes(
        unrelated_marker, structured=True, entities=[{**entity("el puente"), "negated": True}],
        negations=[{**absence, "evidence": evidence(unrelated_marker)}])


def test_duplicate_literal_and_unmentioned_evidence_remain_rejected():
    assert codes("El puente gira. Se ve el puente.", structured=True,
                 entities=[entity("el puente"), entity("puente")]) == {"evidence_not_unique"}
    assert codes("El puente gira.", structured=True, entities=[entity("el río")]) == {"evidence_not_literal"}


def test_one_quote_crossing_two_clauses_cannot_cover_two_denials():
    literal = "No accedo por el puente y no cruzo el río"
    negation = {"negation_id": "n1", "target_id": "r1", "target_kind": "relation", "evidence": evidence(literal)}
    issues = codes(literal, structured=True, entities=[entity("el puente")],
                   relations=[relation("No accedo por el puente", negated=True)], negations=[negation])
    assert issues >= {"f53_negation_span_crosses_scope", "f53_negation_unanchored"}
