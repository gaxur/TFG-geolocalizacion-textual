from importlib import import_module
import pytest

candidate = import_module("fases.04_integracion_ia.DialogueVPR.dialogue_proposition_history_v3")
from src.tfg_phase0 import dialogue_text_blocks as blocks


def assess(source, *english):
    state = blocks.begin_cartographic("offline-candidate-e0", source)
    proposal = blocks.proposal(
        state, [], [{"turn": 0, "units": [{"text": unit, "replaces": []} for unit in english]}],
        origin={
            "kind": "qwen_native", "producer": "Qwen/Qwen3-8B", "variant": blocks.CARTOGRAPHIC,
            "prompt_version": blocks.CARTOGRAPHIC_PROMPT_VERSION,
            "native_output_sha256": "1" * 64, "prompt_sha256": "2" * 64,
        },
    )
    return candidate.assess(state, proposal)


@pytest.mark.parametrize(("source", "english", "predicates"), [
    ("Me encuentro al lado de un muro.", ["I am beside a wall."], ["next_to"]),
    ("No estoy junto al puente.", ["I am not next to the bridge."], ["next_to"]),
    ("Quizá esté junto a un arco.", ["I may be beside an arch."], ["next_to"]),
    ("Surge una columna alta de vapor de la arena, con dos bancos delante.",
     ["A tall plume of steam emerges from the sand.", "There are two benches in front of the plume of steam."],
     ["emerges_from", "in_front_of"]),
    ("De la chimenea emerge una columna baja de humo, con arbustos detrás de la columna de humo.",
     ["A short column of smoke rises from the chimney with shrubs behind the column of smoke."],
     ["emerges_from", "behind"]),
    ("Del suelo no sale una columna alta de vapor.",
     ["A tall plume of steam does not rise from the ground."], ["emerges_from"]),
])
def test_bilingual_event_and_observer_constructions(source, english, predicates):
    result = assess(source, *english)
    assert result["decision"] == "admitted"
    assert [row["fact"]["predicate"] for row in result["source"]] == predicates
    assert result["active_fact_count"] == len(predicates)
    for row in result["source"]:
        span = row["span"]
        assert source[span["start"]:span["end"]] == span["literal"]


@pytest.mark.parametrize("english", [
    "A tall plume of steam emerges from the ground with two benches in front of the plume of steam.",
    "A short plume of steam emerges from the sand with two benches in front of it.",
    "A tall plume of steam emerges from the sand with two benches behind it.",
    "A tall plume of steam emerges from the sand with three benches in front of it.",
    "A tall plume of steam emerges from the sand.",
])
def test_detects_changes_to_origin_height_direction_quantity_and_omissions(english):
    result = assess("De la arena emerge una columna alta de vapor, con dos bancos delante.", english)
    assert result["decision"] == "rejected"
    assert result["reason"] == "semantic_delta_mismatch"
    assert result["checkpoint"] == {}


@pytest.mark.parametrize(("source", "english"), [
    ("De la chimenea sale una columna de humo, con arbustos detrás.",
     "A column of smoke rises from the chimney with shrubs behind it."),
    ("Quizá de la arena salga una columna baja de vapor, con bancos delante.",
     "Perhaps a short column of steam rises from the sand with benches in front of it."),
    ("Estoy junto a un edificio desconocido.", "I am beside an unknown building."),
    ("Del agua sale un chorro. Hay árboles detrás.",
     "A jet rises from the water. There are trees behind it."),
    ("Del agua sale un chorro. De la fuente emerge un chorro de agua. Hay árboles detrás del chorro.",
     "A jet rises from the water. A water jet emerges from the fountain. There are trees behind the jet."),
])
def test_veto_survives_unknown_language_and_ambiguous_reference(source, english):
    result = assess(source, english)
    assert result["decision"] == "unresolved"
    assert result["reason"] == "uncovered_literal"
    assert result["checkpoint"] == {}


def test_polarity_and_uncertainty_are_not_interchangeable():
    source = "Quizás no esté junto al lago."
    fidelity = assess(source, "Perhaps I am not beside the lake.")
    assert fidelity["decision"] == "admitted"
    assert fidelity["source"][0]["fact"]["modality"] == "epistemic"
    assert fidelity["source"][0]["fact"]["negated"] is True
    assert assess(source, "I may not be beside the lake.")["decision"] == "admitted"
    assert assess(source, "I am not beside the lake.")["decision"] == "rejected"
    assert assess(source, "Perhaps I am beside the lake.")["decision"] == "rejected"
