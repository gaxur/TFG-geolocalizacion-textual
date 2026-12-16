import pytest
from importlib import import_module

compare_prefixes = import_module("fases.05_experimentos.Qwen.Analisis.qwen_prefix_audit").compare_prefixes


def prefix(original, english, answer, translation):
    return [dict(round=0, original=original, prefix=[english]),
            dict(round=1, original=answer, prefix=[english, translation])]


def test_repeated_referent_checked_in_its_own_turn():
    records = prefix("Veo un cartel.", "I see a poster.", "El cartel es verde.", "The sign is green.")
    first, last = compare_prefixes(records)
    assert first["references"][0]["concept"] == "sign"
    assert last["references"] == [dict(concept="sign", plural=False, matched=True, prior=[0],
                                       kind="coverage_changed")]
    assert "decision" not in first
    rows = prefix("Veo una puerta.", "I see a door.", "La puerta es roja.", "It is red.")
    assert not compare_prefixes(rows)[1]["references"][0]["matched"]


def test_reintroduction_and_abstention():
    rows = prefix("Veo una puerta.", "I see a door.", "La puerta es roja.", "The door is red.")
    rows.append(dict(round=2, original="No puedo verlo.", prefix=list(rows[-1]["prefix"])))
    assert all(not item["references"] for item in compare_prefixes(rows))
    assert not compare_prefixes(rows)[-1]["literal_issues"]
    rows[-1]["prefix"].append("There is no door.")
    assert compare_prefixes(rows)[-1]["literal_issues"][0]["kind"] == "uncertainty_added_fact"


@pytest.mark.parametrize("change", [{"round":2},{"prefix":["Wrong."]},{"prefix":"abc"},{"prefix":[""]}])
def test_bad_chain(change):
    rows = prefix("Veo un banco.", "I see a bench.", "El banco es rojo.", "The bench is red.")
    rows[1].update(change)
    with pytest.raises(ValueError):
        compare_prefixes(rows)


@pytest.mark.parametrize("original,english,equivalent", [
    ("Delante de mí hay una fuente.", "There is a fountain in front of me.", True),
    ("Detrás de la fuente veo una fachada con balcones.", "Behind the fountain, I see a facade with balconies.", True),
    ("El cartel es de madera.", "The sign is made of wood.", True),
    ("La puerta es de madera.", "The door is made of wood.", True),
    ("Delante de mí hay un banco.", "There is a bench in front of me.", True),
    ("Delante de mí hay un banco.", "There is a fountain in front of me.", False),
    ("Delante de mí hay una fuente.", "There is a fountain behind me.", False),
    ("El banco es de madera.", "The door is made of wood.", False),
    ("La puerta es de piedra.", "The door is made of wood.", False),
    ("La puerta es de madera.", "The door is not made of wood.", False),
    ("Detrás de la fuente veo una fachada con balcones.", "Behind the facade, I see a fountain with balconies.", False),
])
def test_local_equivalences(original, english, equivalent):
    row, = compare_prefixes([dict(round=0, original=original, prefix=[english])])
    assert bool(row["equivalent_issue_indices"]) == equivalent
    assert row["literal_issues"] or row["references"]
