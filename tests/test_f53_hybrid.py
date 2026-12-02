import json

import pytest

from src.tfg_phase0 import f53_hybrid as hybrid
from src.tfg_phase0.f5_geographic_extraction import literal_evidence_schema


@pytest.fixture(scope="module")
def base_schema():
    definitions = literal_evidence_schema()["$defs"]
    return {"properties": {
        rows: {"items": {"properties": {field: definitions[kind]["properties"][property_name]}}}
        for rows, field, kind, property_name in (
            ("e", "t", "entity", "type"), ("r", "p", "relation", "predicate"),
            ("a", "k", "ambiguity", "kind"),
        )
    }}


@pytest.mark.parametrize(("text", "route"), [
    ("Estoy dentro de un parque. Veo un camino y un estanque.", "deterministic"),
    ("Una avenida cruza una calle. No hay un puente.", "deterministic"),
    ("La calle Olmo no cruza la avenida Pino. Tal vez haya un edificio.", "deterministic"),
    ("Hola. Veo una estación. Veo muy poca vegetación.", "deterministic"),
    ("Me sitúo en un espacio peatonal, rodeado de edificios de dos plantas con fachadas de piedra.",
     "deterministic"),
    ("Las avenidas son anchas y desembocan en el espacio peatonal. No constituyen una intersección.",
     "deterministic"),
    ("Estoy dentro de una plaza. Desde esta zona se accede a varias calles.", "blocked"),
    ("Estoy dentro de un parque y no hay un puente.", "deterministic"),
    ("Veo un puente y tal vez haya una plaza.", "deterministic"),
    ("Un camino lleva hacia un parque y no hay un puente.", "blocked"),
    ("Un parque rodea un edificio y tal vez haya una plaza.", "blocked"),
    ("Veo una plaza. No lo veo.", "blocked"),
    ("Veo una plaza?", "blocked"),
    ("Hola. Veo muy poca vegetación.", "blocked"),
    ("Hay una plaza y una iglesia. Estoy junto a ella.", "candidate_selection"),
    ("Hay un jardín y un parque.\nEstoy allí.", "blocked"),
    ("Hay una plaza y una iglesia. Estoy junto a ella. Una calle lleva al río.", "blocked"),
])
def test_routes_fail_closed_on_unaccounted_evidence(base_schema, text, route):
    plan = hybrid.recognize(text, base_schema, version=hybrid.LEGACY_VERSION)
    report = hybrid.coverage(plan)
    assert hybrid.route(plan, report) == route
    for clause in report["clauses"]:
        start, end = clause["span"]
        assert text[start:end] == clause["literal"]


def test_candidate_catalog_requires_every_group_and_preserves_abstention(base_schema):
    text = "Hay una plaza y una iglesia. Estoy junto a ella. Hay un jardín y un parque. Estoy allí."
    plan = hybrid.recognize(text, base_schema)
    one, two = (group["id"] for group in plan["proposals"])
    packet = hybrid.selection_packet(text, plan)
    assert hybrid.selection_packet(text, hybrid.recognize(text, base_schema)) == packet
    assert packet["schema"]["required"] == [one, two]
    answer = {one: "?", two: "2"}
    wire, pending, choices = hybrid.apply_selection(plan, json.dumps(answer))
    assert len(wire["r"]) == 1
    assert not hybrid.coverage(plan, pending, choices)["complete"]
    answer[one] = "1"
    wire, pending, choices = hybrid.apply_selection(plan, json.dumps(answer))
    report = hybrid.coverage(plan, pending, choices)
    assert len(wire["r"]) == 2 and report["complete"]
    assert [row["choices"] for row in report["clauses"] if row["choices"]] == [
        {one: "1"}, {two: "2"},
    ]
    for invalid in ("{}", "[]", json.dumps({one: 1, two: "2"}), json.dumps({one: "3", two: "2"}),
                    f'{{"{one}":"1","{one}":"2","{two}":"2"}}'):
        with pytest.raises(ValueError):
            hybrid.apply_selection(plan, invalid)


def test_semantically_open_affirmation_cannot_hide_behind_literal_uncertainty(base_schema):
    text = "El parque rodea la plaza y tal vez haya un edificio."
    plan = hybrid.recognize(text, base_schema)
    report = hybrid.coverage(plan)
    assert plan["wire"]["a"]
    assert report["without_alternatives"]
    assert not report["complete"]


@pytest.mark.parametrize(("text", "reason"), [
    ("El edificio tiene altura no.", "unresolved_terminal_polarity"),
    ("Veo un puente No.", "unresolved_terminal_polarity"),
    ("Estoy dentro de un parque, con entrada no.", "unresolved_terminal_polarity"),
    ("Miro al norte, rumbo 180 grados.", "conflicting_orientation"),
    ("Desde este espacio se accede a varias avenidas.", "outside_rules"),
    ("Estoy dentro de un parque. Veo una plaza. Desde esta zona se accede a varias calles.", "outside_rules"),
    ("Estoy dentro de un parque.\nDesde este lugar se accede a varias calles.", "outside_rules"),
    ("Su fachada es menos elaborada que la de los edificios contiguos.", "outside_rules"),
    ("Algunos accesos están cubiertos por arcos.", "outside_rules"),
])
def test_contextual_coverage_keeps_missing_support_open(base_schema, text, reason):
    plan = hybrid.recognize(text, base_schema)
    report = hybrid.coverage(plan)
    assert hybrid.route(plan, report) == "blocked"
    assert report["pending"][-1]["kind"] == reason


def test_contextual_routes_keep_supported_spatial_links(base_schema):
    text = ("Estoy dentro de una plaza. Desde esta zona se accede a varias calles. "
            "Sobresale un edificio. Su aspecto es menos elaborado que el de los edificios contiguos.")
    plan = hybrid.recognize(text, base_schema)
    report = hybrid.coverage(plan)
    assert hybrid.route(plan, report) == "deterministic"
    assert report["clauses"][1]["trace"]["origin"]["literal"] == "una plaza"
    assert report["clauses"][3]["trace"]["object"]["literal"] == "los edificios contiguos"
    assert len(plan["wire"]["r"]) == 3


def test_access_possessor_does_not_change_admissible_projection(base_schema):
    text = ("Las avenidas desembocan en el espacio peatonal. "
            "Sus accesos están distribuidos entre edificios. Varios accesos tienen arcos.")
    plan = hybrid.recognize(text, base_schema)
    report = hybrid.coverage(plan)
    assert hybrid.route(plan, report) == "deterministic"
    assert not plan["proposals"]
    trace = report["clauses"][1]["trace"]
    assert not trace["selection_required"]
    assert [row["possessor"]["literal"] for row in trace["alternatives"].values()] == [
        "Las avenidas", "el espacio peatonal",
    ]
    assert {row["projection"] for row in trace["alternatives"].values()} == set(plan["wire"]["a"])
