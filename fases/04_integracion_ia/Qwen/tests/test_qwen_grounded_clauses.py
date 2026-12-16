import json

import pytest

from tfg_phase0 import dialogue_text_blocks as blocks
from tfg_phase0 import qwen_cartographic_blocks as cartographic
from tfg_phase0 import qwen_cartographic_normalization as normalization


def apply(state, texts, *, answer=None):
    turn = len(state["events"])
    arm = "flexible" if turn else "common"
    turns = [blocks.literal_turn("¿Qué puedes confirmar?", answer)] if turn else []
    inp = cartographic.operation_input(state, turns, arm=arm, units_only=bool(turn),
                                       units_prompt_version=blocks.GROUNDED_UNITS_PROMPT_VERSION)
    cartographic.validate_input(inp, stage=f"E{turn}")
    units = [{"text": text} for text in texts]
    raw = json.dumps(units if turn else [{"turn": 0, "units": [{**u, "replaces": []} for u in units]}])
    proof = {**normalization.format_binding(inp["request"]), "parser_can_end": True,
             "observed_eos_allowed": True, "stop_reason": "eos"}
    receipt = normalization.assess_verified(inp, raw, proof)
    if receipt["admitted_units"] is None:
        return receipt, state
    proposal = blocks.cartographic_proposal(state, turns, inp["request"], raw_output=receipt["corrected_output"] or raw,
                                            producer="qwen-grammar-fixture")
    history, active = blocks._replay(state)
    review = normalization.review(proposal, active, state["original"]["literal"], history)
    assert review["decision"] == "admitted" and review["verdict"] == receipt["final_verdict"]
    return receipt, blocks.accept(state, proposal, review, arm=arm)


ES = "Veo un edificio con una fachada blanca y una cafetería con una puerta roja."
EN = "I see a building with a white facade and a cafe with a red door."


def test_composed_interpretation_replays_through_four_turns_with_exact_spans():
    source = ES + " Hay árboles."
    receipt, state = apply(blocks.begin_cartographic("development", source), [EN, "There are trees."])
    rows = receipt["final_verdict"]["grounded_clauses"]
    for row in rows:
        a, b = row["source_span"]
        c, d = row["target_span"]
        assert source[a:b] == row["source"]
        assert receipt["admitted_units"][row["unit"]][c:d] == row["target"]
    state = json.loads(json.dumps(state))
    blocks._replay(state)
    for answer, texts in (
        ("Veo un jardín con un pabellón pequeño.", ["I see a garden with a small pavilion."]),
        ("No puedo confirmarlo.", []),
        ("Veo un puente de piedra.", ["I see a stone bridge."]),
    ):
        receipt, state = apply(state, texts, answer=answer)
        assert receipt["admitted_units"] == texts
        state = json.loads(json.dumps(state))
        blocks._replay(state)
    assert len(state["events"]) == 4
    query = blocks.prepare_retrieval(state, lambda s: len(s.split()))
    assert query["text"] == " ".join(blocks.active_units(state).values())


@pytest.mark.parametrize("candidate", [
    "I see a cafe with a white facade and a building with a red door.",
    "I see a building with a red facade and a cafe with a white door.",
    "I see a building with a white facade and a cafe.",
    "I see a building with a white facade and a large cafe with a red door.",
    "I cannot see a building with a white facade and a cafe with a red door.",
    "I cannot confirm whether there is a building with a white facade and a cafe with a red door.",
    "I see the building with a white facade and a cafe with a red door.",
    "I see a building with a white facade or a cafe with a red door.",
])
def test_unfaithful_compositions_are_rejected_without_rewriting(candidate):
    receipt, state = apply(blocks.begin_cartographic("development", ES), [candidate])
    assert receipt["admitted_units"] is None and not receipt["changes_applied"] and not state["events"]


def test_new_profile_binds_each_unit_and_old_prompt_replays():
    source = "Veo un puente. Veo una torre."
    state = blocks.begin_cartographic("development", source)
    receipt, _ = apply(state, ["I see a tower.", "I see a bridge."])
    assert receipt["admitted_units"] is None
    with pytest.raises(blocks.BlockError):
        apply(state, ["I see a bridge. I see a tower."])
    old = cartographic.operation_input(state, [], arm="common")
    cartographic.validate_input(old, stage="E0")
    assert old["request"]["prompt_version"] == blocks.CARTOGRAPHIC_PROMPT_VERSION
    assert "fragment_count" not in old["request"]


def test_uncertain_reply_and_conflicting_property_are_not_promoted():
    _, state = apply(blocks.begin_cartographic("development", ES), [EN])
    for answer, texts in (
        ("No puedo confirmarlo.", ["I cannot confirm the color of the tower."]),
        ("La puerta es blanca.", ["The door is white."]),
    ):
        receipt, after = apply(state, texts, answer=answer)
        assert receipt["admitted_units"] is None and after == state
