"""Contrastes de fragmentos de desarrollo. No crean expedientes ni llaman a modelos."""
import pytest

from src.tfg_phase0.qwen_bilingual_alignment import exterior_alignment as align


@pytest.mark.parametrize("es,en,bad", [
    ("El edificio es de ladrillo.", "The building is made of brick.", "The building is made of wood."),
    ("El edificio tiene ocho plantas.", "The building has eight floors.", "The building has seven floors."),
    ("Los bancos son marrones.", "The benches are brown.", "The banks are brown."),
    ("Los bancos están en fila.", "The benches are in a row.", "The benches are in a circle."),
    ("Estoy junto a un cruce de calles.", "I am next to a street intersection.", "I am at a street intersection."),
    ("A mi derecha hay dos árboles.", "On my right there are two trees.", "On the right there are two trees."),
    ("Hay dos plátanos de sombra.", "There are two plane trees.", "There are two trees."),
    ("El sendero es curvo.", "The path is curved.", "The path is straight."),
    ("El paseo es recto.", "The walkway is straight.", "The path is straight."),
    ("La calle es recta.", "The street is straight.", "The street seems straight."),
    ("La estatua tiene forma humana.", "The statue has a human shape.", "The statue has no human shape."),
])
def test_full_coverage_and_no_extras(es, en, bad):
    from src.tfg_phase0.qwen_bilingual_alignment import _align_pair
    assert _align_pair(es, en)
    for changed in (bad, en + " No.", en[:-1] + " on my right.", "No " + en):
        assert not _align_pair(es, changed)
    for changed in ("No " + es, "Quizá " + es, es + " No."):
        assert not _align_pair(changed, en)


def test_no_factual_bank_disambiguation_from_plaza():
    es = "Estoy en una plaza con bancos y una estatua."
    en = "I am in a square with benches and a statue."
    assert not align(es, [en], [], {})
    assert not align("La estatua tiene forma humana.", ["The statue has a human shape."], [es], {"0.1": en})


def test_history_preserves_routes_and_abstention():
    es = ["Estoy en un paseo ancho rodeado de árboles. A un lado hay una zona de césped y se ve un sendero más pequeño.",
          "El sendero es curvo.", "No distingo ese detalle."]
    active = {"0.1": "I am on a wide walkway surrounded by trees.",
              "0.2": "On one side there is a grassy area and a smaller path is visible.", "1.1": "The path is curved."}
    def check(prior=es, prefix=active, en="The walkway is straight."):
        return align("El paseo es recto.", [en], prior, prefix)
    assert check()["prefix_units"] == 3
    assert not check(en="The path is straight.")
    assert not check(prefix={**active, "2.1": "No."})
    assert not check(prefix={**active, "1.1": "The walkway is curved."})
    assert not check(prefix=dict(reversed(active.items())))
    assert not check(prior=[*es[:-1], "No distingo ese detalle. El paseo es recto."])
    assert not check(prior=es[:1])
    assert not check(prefix={**active, "0.2": active["0.2"].replace("smaller", "small")})
    assert not check(prefix={**active, "0.1": active["0.1"].replace("wide", "narrow")})


def test_repeated_attribute_does_not_override_comparator():
    assert not align("La calle es recta.", ["The street is straight."],
                     ["Estoy en una calle estrecha.", "La calle es curva."],
                     {"0.1": "I am on a narrow street.", "1.1": "The street is curved."})


def test_split_requires_different_routes_and_count():
    es = "Estoy en un sendero del parque que se divide en dos caminos cerca de una pequeña construcción."
    en = "I am on a trail in the park that splits into two paths near a small structure."
    assert align(es, [en], [], {})
    for mutation in (en.replace("two", "three"), en.replace("near", "by"), en.replace("trail", "walkway"),
                     en.replace("trail", "path"), en.replace("on a trail", "in a trail")):
        assert not align(es, [mutation], [], {})
