"""Pruebas de contraste en desarrollo, sin cargar el modelo."""
import pytest
from src.tfg_phase0 import qwen_literal_preservation as q


@pytest.mark.parametrize("es,en", [
    ("Veo una casa de tres plantas.", "I see a three-story house."),
    ("Hay una casa junto al banco.", "There is a house next to the bench."),
    ("Enfrente veo un edificio.", "In front of me I see a building."),
    ("Veo un banco de madera y un cartel de metal.", "I see a wooden bench and a metal sign."),
    ("La casa es de ladrillo rojo.", "The house is made of red brick."),
    ("Estoy a 1,5 kilómetros.", "I am 1.5 kilometers away."),
    ("Veo un edificio de una planta.", "I see a one-storey building."),
    ("A mi derecha hay un cartel.", "There is a sign to my right."),
    ("No veo el cartel.", "I do not see the sign."),
    ("Quizá hay un puente.", "Perhaps there is a bridge."),
    ("Quizá se ve el banco.", "The bench may be visible."),
    ("Hay plátanos de sombra.", "There are plane trees."),
    ("Una rampa baja desde la puerta.", "A ramp descends from the door."),
])
def test_literal_alignment(es, en):
    assert not q.compare(es, [en])
    for n in q.notes(es):
        assert es[slice(*n["span"])] == n["literal"]


@pytest.mark.parametrize("es,en,issue", [
    ("Veo una casa de tres plantas.", "I see a two-story house.", "quantity_or_unit"),
    ("Veo una casa de tres plantas.", "I see three houses.", "quantity_or_unit"),
    ("A unos 50 metros.", "About 50 kilometers away.", "quantity_or_unit"),
    ("Hay un cartel rojo.", "There is a blue sign.", "attribute_review"),
    ("El cartel es rojo y el banco azul.", "The sign is blue and the bench red.", "attribution"),
    ("Veo un banco de madera y un cartel de metal.", "I see a metal bench and a wooden sign.", "binding"),
    ("A mi derecha hay un cartel.", "There is a sign to my left.", "direction"),
    ("Hay una casa junto al banco.", "There is a house behind the bench.", "binding"),
    ("No veo el cartel.", "I see the sign.", "negation"),
    ("Creo que hay un puente.", "There is a bridge.", "uncertainty"),
    ("Veo la casa.", "There is a house.", "visibility"),
    ("Hay plátanos de sombra.", "There are shade trees.", "specificity"),
    ("Una rampa baja desde aquí.", "A low ramp descends from here.", "extra_height"),
    ("Veo la casa. Hay un banco.", "I see the house.", "unit_count"),
])
def test_evidence_veto(es, en, issue):
    assert issue in {f["kind"] for f in q.compare(es, [en])}
    assert q.annotate({"decision": "admit"}, es, [en])["decision"] == "terminal"
    verdict = {"decision": "terminal", "reason": "SEMANTIC_MISMATCH"}
    assert q.annotate(verdict, es, [en])["reason"] == "SEMANTIC_MISMATCH"


def test_abstention_and_accumulation():
    base = ["I see a sign."]
    for value in ("No puedo verlo.", "No sé.", "No puedo confirmarlo.", "No lo sé"):
        assert not q.audit_update(base, base, value)
        assert q.audit_update(base, [], value)
        assert q.audit_update(base, base + ["It is blue."], value)
    assert q.audit_update(base, base + base, "Veo un cartel.")
    assert q.audit_update(base, base, "Veo una casa.")
    assert not q.audit_update(base, base + ["I see a house."], "Veo una casa.")
    assert q.compare("Veo El Retiro.", ["I see The Retreat."], protected=["El Retiro"])
    assert not q.compare("Veo El Retiro.", ["I see El Retiro."], protected=["El Retiro"])
    assert not q.notes("No veo la casa.")


def test_perception_negation_scoped_to_observer():
    es = "No distingo bien el color del firme."
    en = "I cannot clearly distinguish the color of the surface."
    assert not q.compare(es, [en])
    issues = q.compare(es, ["The color of the surface is not clearly distinguishable."])
    assert "perception" in {r["kind"] for r in issues}
    assert not q.notes("No distingo la puerta.")


def test_modifiers_must_stay_in_their_turn():
    prev = ["There is a narrow path."]
    es = "No distingo bien el color del firme del camino estrecho."
    lost = "I cannot clearly distinguish the color of the path surface."
    good = "I cannot clearly distinguish the color of the narrow path surface."
    assert any(h["literal"] == "estrecho" and h["role"] == "width" for h in q.notes(es))
    assert q.audit_update(prev, prev+[lost], es)
    assert not q.audit_update(prev, prev+[good], es)
    assert q.compare("Veo un banco pequeño.", ["I see a bench."])
    assert not q.compare("Veo un banco pequeño.", ["I see a small bench."])


def test_specific_number_and_finish_are_bound_without_replacing_source():
    es = "Hay una fila de plátanos de sombra. La fachada es de revoco."
    prompt = q.reinforce(es, es)
    assert prompt.startswith(es) and "plane trees" in prompt and "rendered" in prompt
    assert not q.compare(es, ["There is a row of plane trees.", "The facade is rendered."])
    assert "specificity" in {r["kind"] for r in q.compare("Veo plátanos de sombra.", ["I see a plane tree."])}
    assert "finish_as_structure" in {r["kind"] for r in q.compare(
        "La pared es de revoco.", ["The wall is made of plaster."])}
    assert not q.compare("La pared es de revoco.", ["The wall has a plaster finish."])


def test_negative_perception_does_not_inject_a_positive_verb():
    for text in ["No lo veo.", "No la distingo.", "No se ve la señal."]:
        assert not any(n["role"]=="visibility" for n in q.notes(text))
    assert "visibility_scope" in {r["kind"] for r in q.compare("No veo la torre.", ["There is no tower."])}
    assert not q.compare("No veo la torre.", ["I do not see the tower."])
    assert not q.compare("No puedo ver la torre.", ["I cannot see the tower."])
    assert not q.compare("No se ve el banco.", ["The bench is not visible."])
    # Una afirmación explícita de incapacidad es más fuerte que «no veo».
    assert not any(v["kind"] == "visibility_scope" for v in q.compare(
        "No veo la torre.", ["I cannot see the tower."]))


def test_indirect_uncertainty_requires_a_corresponding_complement():
    es = "No distingo si hay otra entrada."
    assert not q.compare(es, ["I cannot tell whether there is another entrance."])
    assert "visibility_scope" in {i["kind"] for i in q.compare(es, ["There is no other entrance."])}
    text = "Veo una casa pero no distingo el balcón."
    assert "visibility_scope" in {i["kind"] for i in q.compare(text, ["I see a house but there is no balcony."])}
