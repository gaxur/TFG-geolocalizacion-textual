"""Orden del objetivo, independiente de las respuestas todavía no publicadas."""
import pytest

from scripts.personal_dq_fallback import reserve_question
from src.tfg_phase0 import dq_semantic_targets as context
from src.tfg_phase0.dq_observation_ledger import ObservationLedger
from src.tfg_phase0.dq_semantic_targets import eligible_targets, selected_target, target_utility


def choose(source, turns=(), images=("a", "b"), **extra):
    return selected_target(dict(
        iterative_context=dict(original=source, turns=turns), question_recovery={},
        images=[dict(image_ref=f"I{i}", sha256=k*64) for i,k in enumerate(images, 1)],
        **extra))


@pytest.mark.parametrize("source, entity, attribute", [
    ("Hay un paseo ancho rodeado de árboles.", "paseo", "forma"),
    ("Veo una estatua y varios edificios.", "escultura", "forma"),
    ("Veo un edificio lejano.", "edificio", "color"),
    ("Veo un edificio al fondo.", "edificio", "color"),
    ("Veo un edificio.", "edificio", "plantas"),
])
def test_public_contrast(source, entity, attribute):
    first = choose(source)
    assert (first.entity, first.attribute) == (entity, attribute)
    assert first == choose(source, answer="ignorar", facts={"detalle": "ignorar"}, ground_truth=None)
    other = choose(source, images=("b", "a"))
    assert (other.entity, other.attribute) == (first.entity, first.attribute)


def test_same_content_does_not_double_coverage():
    source = "Veo bancos."
    ledger = ObservationLedger(source)
    def score(images):
        panel = [dict(image_ref=f"I{i}", sha256=k*64) for i,k in enumerate(images, 1)]
        target = next(t for t in eligible_targets(ledger, panel) if t.attribute == "disposición")
        return target_utility(ledger, target)
    assert score("a") == score("aa") < score("ab")


def test_fallback_uses_shared_order_but_requires_a_safe_template():
    payload = dict(original="Veo un camino y varios bancos.", history=[],
                   panel={"images": [{"rank": 1, "sha256": "e" * 64}]})
    first = reserve_question(context, payload, [])
    assert first["property"] == "forma"
    payload["history"] = [{"question": first["question"], "answer": "El camino es recto."}]
    second = reserve_question(context, payload, [])
    assert second["referent"] == "banco:plural" and second["property"] == "color"
    assert second["level"] == "B" and not second["checks"]["discriminative"]
    assert second["model_calls"] == 0
    assert second == reserve_question(context, dict(payload, facts={"color": "azul"}), [])
    assert second != reserve_question(context, payload, [second["question"]])


def test_group_width_does_not_presuppose_a_shared_measurement():
    ledger = ObservationLedger("Veo varias aceras.")
    panel = [dict(image_ref="I1", sha256="d" * 64), dict(image_ref="I2", sha256="f" * 64)]
    width = next(t for t in eligible_targets(ledger, panel) if t.attribute == "anchura")
    singular = ObservationLedger("Veo un camino.")
    other = next(t for t in eligible_targets(singular, panel) if t.attribute == "anchura")
    assert target_utility(ledger, width)[0] < target_utility(singular, other)[0]


def test_no_quota_or_penalty_for_unanswered_property():
    q = "¿Cuántas plantas tiene el edificio?"
    for answer in ("No distingo ese detalle.", "Tiene cuatro plantas."):
        next_target = choose("Veo un edificio.", [dict(question=q, answer=answer)])
        assert (next_target.entity, next_target.attribute) == ("edificio", "material")
    assert not choose("Veo un edificio.", images=())
