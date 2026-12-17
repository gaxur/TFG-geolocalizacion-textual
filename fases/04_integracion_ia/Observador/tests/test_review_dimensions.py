"""Contrastes mínimos del alcance de una enumeración en el revisor exterior."""
import json
from unittest.mock import MagicMock

import pytest

from inspect import getsource
from types import ModuleType

from scripts import personal_review_worker
from scripts.personal_review_ledger import reviewer_source
from src.tfg_phase0.dq_observation_ledger import ObservationLedger, _initial_dimension_premise, literal_review_correction


def attributed(request):
    ledger = ObservationLedger(request["description"], request["turns"])
    return _initial_dimension_premise(ledger, request["question"])


@pytest.fixture
def worker(monkeypatch):
    import sys
    module = ModuleType("test_review_assembled")
    monkeypatch.setitem(sys.modules, module.__name__, module)
    source = getsource(personal_review_worker)
    if not hasattr(personal_review_worker, "literal_review_correction"):
        source = reviewer_source(source, spatial=True, bounded_open=True, premise_control=True,
                                 exterior_evidence=True, strict_review=True)
    assert source.count("def literal_review_correction(") == 1
    assert source.count("def _initial_dimension_premise(") == 1
    exec(compile(source, "functional-review-ledger.py", "exec"), module.__dict__)
    return module

ORIGINAL = "Estoy junto a un cruce de calles. Hay pasos de peatones, varios árboles en las aceras y un edificio alto enfrente."
FLOORS = "¿Cuántas plantas tiene el edificio alto enfrente?"
MATERIAL = "¿Qué material predomina en el edificio alto enfrente?"


def record(description=ORIGINAL, question=FLOORS):
    return {"description": description, "turns": [], "question": question, "image_refs": ["I1", "I2"]}


@pytest.mark.parametrize("text, question", [
    (ORIGINAL, FLOORS), (ORIGINAL, MATERIAL),
    ("Hay bancos y un muro alto.", "¿De qué material es el muro alto?"),
    ("Observo bolardos y un puente ancho.", "¿De qué material es el puente ancho?"),
    ("Veo una torre alta.", "¿Qué color tiene la torre alta?"),
    ("Hay farolas y un edificio bajo.", "¿Qué forma tiene el edificio bajo?"),
])
def test_literal_singular_last_member(text, question):
    request = record(text, question)
    support = attributed(request)
    assert support and support["evidence"][0]["literal"] in text
    assert support["confirmed_modifier"] in question and support["property"] not in support["known_properties"]
    assert literal_review_correction(request, "P", spatial=True, premise_control=True, exterior_evidence=True) == support
    assert request == record(text, question)


@pytest.mark.parametrize("source", [
    "Hay foto de bancos y un edificio alto enfrente.", "Hay árboles y quizá veo bancos y un edificio alto enfrente.",
    "Veo una escena con árboles y un edificio alto enfrente.", "Hay edificios y un edificio alto enfrente.",
    "Hay bancos y un edificio alto enfrente. Tiene dieciocho pisos.",
    "No veo bancos y un edificio alto enfrente.", "Quizá hay bancos y un edificio alto enfrente.",
    "Hay bancos o un edificio alto enfrente.", "Veo bancos y otro edificio alto enfrente.",
    "Hay casas y dos edificios altos enfrente.", "Hay árboles. Un edificio alto enfrente.",
    "Hay bancos y un edificio alto enfrente de la fuente.", "Hay árboles y un edificio alto.",
    "Hay árboles y una farola alta enfrente.", "Hay un edificio, árboles y un edificio alto enfrente.",
    "Hay árboles junto a un edificio alto enfrente.", "Veo edificios y un edificio alto enfrente.",
    "Hay bancos y un edificio alto enfrente de tres pisos.", "Tiene cinco pisos. " + ORIGINAL,
    ORIGINAL + " Tiene ocho plantas.", ORIGINAL + " Está hecho de granito.",
    ORIGINAL + " Me di la vuelta.", ORIGINAL + " No distingo la fachada.",
    ORIGINAL + " Rectifico.", ORIGINAL.replace("edificio", "edificio de ladrillo"),
    "Hay una foto de árboles y un edificio alto enfrente.", "Hay una sombra y un edificio alto enfrente.",
])
def test_inconclusive_list_does_not_change_the_decision(source):
    for question in (FLOORS, MATERIAL):
        assert attributed(record(source, question)) is None


@pytest.mark.parametrize("question", [
    "¿Cuántas plantas tiene el edificio?", "¿Qué color tiene el edificio alto?",
    "¿De qué material es el edificio alto a mi derecha?", "¿Qué forma tiene el edificio bajo enfrente?",
    "¿Ves el edificio alto enfrente?", "¿Qué tipo de tiendas hay dentro del edificio alto enfrente?",
    "¿Qué forma tiene la fachada del edificio alto enfrente?", "¿Cuántos habitantes tiene el edificio alto enfrente?",
    "¿De qué época es el edificio alto enfrente?", "¿Cuántas plantas tiene la edificio alto enfrente?",
    "¿Tiene cinco pisos el edificio alto enfrente?", FLOORS + " ¿Y su color?",
])
def test_no_shortening_new_attributes_or_options(question):
    assert attributed(record(question=question)) is None


@pytest.mark.parametrize("text, question", [
    ("Hay farolas y una farola.", "¿Qué forma tiene la farola?"),
    ("Hay árboles y una fuente.", "¿Cuántas plantas tiene la fuente?"),
    ("Hay señales y un edificio de cinco pisos.", "¿Cuántas plantas tiene el edificio de cinco pisos?"),
    ("Hay bancos y una puerta azul.", "¿De qué color es la puerta azul?"),
    ("Hay coches y un muro de madera.", "¿De qué material es el muro de madera?"),
    ("Hay coches y una estatua en el interior.", "¿Qué forma tiene la estatua en el interior?"),
])
def test_no_ambiguity_known_values_or_interior(text, question):
    assert attributed(record(text, question)) is None


def test_history_requires_full_review(worker):
    request = record()
    request["turns"].append({"question": FLOORS, "answer": "No lo distingo.", "clarifications": []})
    assert attributed(request) is None
    assert worker.explicit_attribute_findings(request, premise_rejected=True)[0] == "R"


@pytest.mark.parametrize("code", ["P", "G", "H", "F", "L"])
def test_only_premise_can_change_and_still_requires_novelty_and_contrast(monkeypatch, code, worker):
    """Simula el transporte. No inicia servidor, modelo, reserva ni escritura."""
    import ctypes
    monkeypatch.setattr(ctypes, "CDLL", MagicMock(return_value=MagicMock(prctl=MagicMock(side_effect=[0, 1]))))
    server = MagicMock()
    server.__enter__.return_value.poll.return_value = None
    monkeypatch.setattr(worker.subprocess, "Popen", MagicMock(return_value=server))
    fake_path = MagicMock()
    fake_path.is_socket.return_value = True
    monkeypatch.setattr(worker, "Path", lambda _: fake_path)
    connection = MagicMock()
    connection.getresponse.return_value.status = 200
    monkeypatch.setattr(worker, "connect", lambda: connection)
    data = record()
    fake_path.read_bytes.return_value = json.dumps(data).encode()
    result = {}
    fake_path.write_text.side_effect = lambda text: result.update(json.loads(text))
    monkeypatch.setattr(worker, "contrast_views", lambda path, refs: (refs, []))
    calls = []

    def classify(instruction, *args, **kwargs):
        if instruction.startswith(worker.VALIDITY):
            instruction = worker.VALIDITY
        calls.append(instruction)
        return {worker.VALIDITY: {"dictamen": code, "explicacion": "Dictamen inicial."},
                worker.NOVELTY: {"repetido": False, "cita_anterior": ""},
                worker.CONTRAST: {"estado1": "", "estado2": "", "difieren_en_el_atributo": False}}[instruction]

    monkeypatch.setattr(worker, "classify", classify)
    worker.main()
    if code == "P":
        assert result["code"] == "B"
        assert result["correccion_premisa"] == {"original_code": "P", "original_basis": "Dictamen inicial.",
                                                 "evidence": attributed(data)}
        assert calls == [worker.VALIDITY, worker.NOVELTY, worker.CONTRAST]
    else:
        assert result["code"] == code and calls == [worker.VALIDITY]


def test_other_unanswered_referent_preserves_the_original_attribute():
    request = record(question="¿Qué color es el edificio alto enfrente?")
    turn = {"round": 1, "question": "¿Cómo están dispuestos los pasos?",
            "answer": "No distingo ese detalle.", "clarifications": []}
    request["turns"].append(turn)
    evidence = attributed(request)
    assert evidence["property"] == "color" and evidence["confirmed_modifier"] == "alto enfrente"
    assert evidence["evidence"][0]["turn"] == 0


@pytest.mark.parametrize("override", [
    {"answer": "No distingo ese detalle. El edificio es rojo."},
    {"answer": "No sé, creo que es marrón."}, {"answer": "Están alineados."},
    {"question": "¿De qué color es el edificio?"}, {"question": "¿Qué color es el edificio alto enfrente?"},
    {"question": "¿Cómo se ven los pasos y el edificio?"}, {"clarifications": ["¿Y el edificio?"]},
    {"answer": "Me he girado."}, {"answer": "Rectifico."},
])
def test_no_implicit_extension_to_a_changed_history(override):
    request = record(question="¿Qué color es el edificio alto enfrente?")
    turn = {"round": 1, "question": "¿Cómo están dispuestos los pasos?",
            "answer": "No distingo ese detalle.", "clarifications": []}
    request["turns"] = [{**turn, **override}]
    assert attributed(request) is None


@pytest.mark.parametrize("required", ["spatial", "premise_control", "exterior_evidence"])
def test_scoped_premise_requires_enabled_profile(required):
    flags = dict(spatial=True, premise_control=True, exterior_evidence=True)
    flags[required] = False
    assert literal_review_correction(record(), "P", **flags) is None
