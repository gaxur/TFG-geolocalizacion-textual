import pytest

from src.tfg_phase0 import dialogue_proposition_history as history
from src.tfg_phase0 import dialogue_text_blocks as blocks


def candidate(state, source, english, question="¿Qué otro detalle observas?"):
    turn = len(state["events"])
    return blocks.proposal(
        state,
        [blocks.literal_turn(question, source)] if turn else [],
        [{"turn": turn, "units": [{"text": literal, "replaces": []} for literal in english]}],
        origin={
            "kind": "qwen_native", "producer": "Qwen/Qwen3-8B", "variant": blocks.CARTOGRAPHIC,
            "prompt_version": blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION if turn else blocks.CARTOGRAPHIC_PROMPT_VERSION,
            "native_output_sha256": "1" * 64, "prompt_sha256": "2" * 64,
        },
    )


def advance(state, proposal):
    receipt = history.assess(state, proposal)
    assert receipt["decision"] == "admitted"
    return {**state, "events": [*state["events"], {
        "proposal": proposal, "arm": "flexible" if state["events"] else "common",
    }]}, receipt


@pytest.fixture
def landscape():
    state = blocks.begin_cartographic("development", "Hay dos árboles. La torre está junto al puente.")
    return advance(state, candidate(state, None, ["The bridge is beside the tower. There are two trees."]))[0]


def test_full_dialogue_replays_all_previous_units_and_binds_answers():
    state = blocks.begin_cartographic("development", "Estoy en un patio amplio. Hay dos árboles.")
    state, first = advance(state, candidate(state, None, ["There are two trees.", "I am in a spacious courtyard."]))
    state, second = advance(state, candidate(state, "La fuente está detrás del jardín.",
                                             ["The fountain is behind the garden."]))
    state, third = advance(state, candidate(state, "Quizás haya un árbol. La torre está junto al puente.",
                                            ["The bridge is next to the tower. Perhaps there is one tree."]))
    proposal = candidate(state, "No está delante del puente.", ["The tower is not in front of the bridge."],
                         "¿Dónde está la torre?")
    receipt = history.assess(state, proposal)
    assert receipt["decision"] == "admitted"
    assert [item["after"] for item in receipt["history"]] == [first["after"], second["after"], third["after"]]
    assert receipt["unaffected_units"] == third["after"]
    assert all(receipt["after"][key] == value for key, value in third["after"].items())
    assert receipt["active_fact_count"] == 7
    assert receipt["source"][0]["fact"]["arguments"] == ("the tower", "the bridge")
    assert history.assess(state, proposal) == receipt


@pytest.mark.parametrize(("source", "english", "decision", "reason"), [
    ("Hay tres árboles.", ["There are three trees."], "rejected", "contradiction"),
    ("No hay árboles.", ["There are no trees."], "rejected", "contradiction"),
    ("Hay dos árboles.", ["There are two trees."], "rejected", "semantic_duplicate"),
    ("La fuente está detrás del puente.", ["The fountain is behind the garden."], "rejected", "semantic_delta_mismatch"),
    ("Hay bancos. Hay árboles.", ["There are benches."], "rejected", "semantic_delta_mismatch"),
    ("Hay bancos.", ["There are benches. There are trees."], "rejected", "semantic_delta_mismatch"),
    ("Quizás haya un árbol.", ["There is a tree."], "rejected", "semantic_delta_mismatch"),
    ("No hay bancos. Hay árboles.", ["There are benches. There are no trees."], "rejected", "semantic_delta_mismatch"),
    ("La fuente está detrás del puente.", [], "rejected", "semantic_delta_mismatch"),
    ("Corrijo: dije que hay cuatro árboles, pero hay tres árboles.", ["There are three trees."],
     "unresolved", "unresolved_correction_scope"),
    ("Corrijo: dije que hay dos árboles, pero hay bancos.", ["There are benches."],
     "unresolved", "unresolved_correction_scope"),
    ("No es eso, es el otro.", ["The other one."], "unresolved", "uncovered_literal"),
    ("No puedo confirmar si hay árboles ni decir de qué tipo son.", ["There are no trees."],
     "rejected", "semantic_delta_mismatch"),
])
def test_rejection_preserves_the_checkpoint(landscape, source, english, decision, reason):
    receipt = history.assess(landscape, candidate(landscape, source, english))
    assert (receipt["decision"], receipt["reason"]) == (decision, reason)
    assert receipt["checkpoint"] == receipt["before"]


def test_explicit_correction_retires_unique_unit_and_preserves_its_other_facts(landscape):
    source = "Corrijo: dije que hay dos árboles, pero hay tres árboles. Hay bancos."
    missing = history.assess(landscape, candidate(landscape, source, ["There are three trees. There are benches."]))
    assert missing["reason"] == "semantic_delta_mismatch"
    assert [fact["predicate"] for fact in missing["missing"]] == ["next_to"]
    proposal = candidate(landscape, source, ["There are three trees. The tower is next to the bridge.",
                                             "There are benches."])
    state, receipt = advance(landscape, proposal)
    assert set(receipt["retire"]) == {"0.1"}
    assert set(receipt["after"]) == {"1.1", "1.2"}
    assert receipt["corrected_proposition"]["quantity"] == "2"
    assert receipt["active_fact_count"] == 3
    for row in receipt["source"]:
        span = row["span"]
        assert span["literal"] == source[span["start"]:span["end"]]
    next_proposal = candidate(state, "La fuente está delante del jardín.", ["The fountain is in front of the garden."])
    assert history.assess(state, next_proposal)["decision"] == "admitted"


def test_unaffected_unit_is_committed_by_original_hash():
    state = blocks.begin_cartographic("development", "Hay dos árboles. Hay bancos.")
    state, first = advance(state, candidate(state, None, ["There are two trees.", "There are benches."]))
    proposal = candidate(state, "Corrijo: dije que hay dos árboles, pero hay tres árboles.", ["There are three trees."])
    receipt = history.assess(state, proposal)
    assert receipt["decision"] == "admitted"
    assert receipt["after"]["0.2"] == first["after"]["0.2"]
    assert set(receipt["retire"]) == {"0.1"}


def test_prior_fidelity_cannot_be_substituted_by_old_approval():
    state = blocks.begin_cartographic("development", "Hay dos árboles.")
    translated = candidate(state, None, ["There are three trees."])
    state["events"].append({"arm": "common", "proposal": translated,
                            "review": {"decision": "accepted", "reviewer": "archived"}})
    receipt = history.assess(state, candidate(state, "Hay bancos.", ["There are benches."]))
    assert receipt["reason"] == "unverified_history"
    assert receipt["history"][0]["reason"] == "semantic_delta_mismatch"


def test_question_reference_without_active_support_is_unresolved(landscape):
    proposal = candidate(landscape, "Está detrás del jardín.", ["The fountain is behind the garden."],
                         "¿Dónde está la fuente?")
    assert history.assess(landscape, proposal)["reason"] == "uncovered_literal"


def test_lexical_overlap_does_not_allow_altering_history(landscape):
    proposal = candidate(landscape, "Hay bancos.", ["There are benches."])
    landscape["events"][0]["proposal"]["output"][0]["units"][0]["text"] = "There are two trees."
    with pytest.raises(blocks.BlockError, match="stale_text_context"):
        history.assess(landscape, proposal)


def test_distinct_english_units_can_preserve_referent_and_modifiers():
    literal = ("Destaca un edificio de fachada blanca con elementos decorativos de piedra clara alrededor de las ventanas. "
               "Su diseño es menos ornamentado que el de los edificios contiguos.")
    state = blocks.begin_cartographic("development", literal)
    receipt = history.assess(state, candidate(state, None, [
        "A building with a white facade stands out, featuring decorative elements of light stone around the windows.",
        "Its design is less ornate than that of the adjacent buildings.",
    ]))
    assert receipt["decision"] == "admitted"
    assert receipt["active_fact_count"] == 4
