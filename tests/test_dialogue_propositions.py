import pytest

from src.tfg_phase0.dialogue_propositions import compare


@pytest.mark.parametrize(("source", "target", "status"), [
    ("Se puede entrar por el arco.", "Access through the arch is possible.", "equivalent"),
    ("Desde la plaza, se puede llegar al jardín por el puente.",
     "From the square, one can reach the garden via the bridge.", "equivalent"),
    ("No se puede entrar por el arco.", "Access through the arch is possible.", "mismatch"),
    ("Se puede entrar por el arco.", "Access through the bridge is possible.", "mismatch"),
    ("Desde este espacio se puede acceder a varias calles más estrechas a través de distintos pasos entre los edificios.",
     "From this space, access to several narrower streets is possible through various passageways behind the buildings.",
     "mismatch"),
    ("Quizás haya un árbol.", "Perhaps there is one tree.", "equivalent"),
    ("Quizás haya un árbol.", "There is a tree.", "mismatch"),
    ("Hay un árbol.", "Perhaps there is a tree.", "mismatch"),
    ("No hay árboles. Hay bancos.", "There are benches. There are no trees.", "equivalent"),
    ("No hay árboles. Hay bancos.", "There are trees. There are no benches.", "mismatch"),
    ("Hay tres árboles.", "There are two trees.", "mismatch"),
    ("Hay tres árboles.", "There are trees.", "mismatch"),
    ("Hay árboles.", "There are trees. There are benches.", "mismatch"),
    ("Hay árboles. Hay bancos.", "There are trees.", "mismatch"),
    ("Hay árboles.", "", "mismatch"),
    ("Hay árboles. Hay árboles.", "There are trees. There are trees.", "mismatch"),
    ("La torre está al lado del puente.", "The tower is beside the bridge.", "equivalent"),
    ("La torre está al lado del puente.", "The tower is next to the garden.", "mismatch"),
    ("La torre está al lado del puente.", "The bridge is next to the tower.", "equivalent"),
    ("La torre está detrás del puente.", "The bridge is behind the tower.", "mismatch"),
    ("La torre está detrás del puente.", "The tower is in front of the bridge.", "mismatch"),
    ("La torre está junto al puente.", "The tower is beside the bridge.", "equivalent"),
    ("Eso está detrás del puente.", "It is behind the bridge.", "unresolved"),
    ("Me equivoqué, hay tres árboles.", "There are three trees.", "unresolved"),
    ("Hay árboles. ¿Hay bancos?", "There are trees.", "unresolved"),
    ("Las calles no forman un cruce de tres calles, sino que sus accesos están distribuidos de manera regular detrás de los edificios.",
     "The streets do not form a three-way intersection, but their accesses are distributed regularly behind the buildings.",
     "equivalent"),
    ("No forman un cruce de tres calles, sino que sus accesos están distribuidos de manera regular detrás de los edificios.",
     "They do not form a three-way intersection, but their accesses are distributed regularly behind the buildings.",
     "unresolved"),
    ("Las calles son anchas y llegan a la plaza desde la misma dirección. "
     "No forman un cruce de tres calles, sino que sus accesos están distribuidos de manera regular detrás de los edificios.",
     "The streets are wide and lead to the square from the same direction. "
     "They do not form a three-way intersection, but their accesses are distributed irregularly behind the buildings.",
     "mismatch"),
])
def test_equivalence_requires_both_directions_of_coverage(source, target, status):
    result = compare(source, [target])
    assert result["status"] == status
    for text, key in ((source, "source"), (target, "target")):
        for item in result[key]:
            span = item["span"]
            assert span["literal"] == text[span["start"]:span["end"]]


def test_previously_asserted_fact_can_block_an_equivalent_translation():
    result = compare("Hay tres árboles.", ["There are three trees."],
                     prior_sources=["No hay árboles."], active_units=["There are no trees."])
    assert result["status"] == "conflict"
    assert result["missing"] == result["unsupported"] == []


def test_prior_facts_can_block_a_semantic_duplicate():
    result = compare("Hay árboles.", ["There are trees."],
                     prior_sources=["Hay árboles."], active_units=["There are trees."])
    assert result["status"] == "mismatch"
    assert result["duplicate"]


def test_unknown_prior_scope_cannot_authorize_append():
    result = compare("Hay bancos.", ["There are benches."],
                     prior_sources=["En este tramo lo que parecían bancos eran esculturas."],
                     active_units=["What appeared to be benches in this area were sculptures."])
    assert result["status"] == "unresolved"
    assert result["unparsed_prior_sources"] and result["unparsed_active_units"]


def test_access_and_epistemic_modalities_are_separate():
    result = compare("Se puede entrar por el arco. Quizás haya un árbol.",
                     ["Access through the arch is possible.", "There is a tree."])
    assert result["status"] == "mismatch"
    assert [row["proposition"]["modality"] for row in result["source"]] == ["physical", "epistemic"]
    assert result["missing"][0]["modality"] == "epistemic"
