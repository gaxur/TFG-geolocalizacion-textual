import json
from pathlib import Path

import pytest

from tfg_phase0 import dialogue_fidelity_candidate as fidelity
from tfg_phase0 import dialogue_text_blocks as blocks
from tfg_phase0 import qwen_cartographic_blocks as original
from tfg_phase0 import qwen_fidelity_candidate as prompt


INDEPENDENT = json.loads((Path(__file__).resolve().parents[4] / "fases/04_integracion_ia/Qwen/tests/fixtures/qwen_fidelity_independent.json").read_bytes())


@pytest.mark.parametrize("case", INDEPENDENT, ids=lambda case: case["id"])
def test_independent_assessment(case):
    result = fidelity.assess(case["source"], case["target"], prior_sources=case.get("prior", ()),
                             active_units=case.get("active", {}))
    assert result["decision"] == case["decision"]
    if "reason" in case:
        assert result["reason"] == case["reason"]
    if result["decision"] == "apply_correction":
        assert result["replace"] == ["0.1"]


def test_legacy_e0_shape_and_protected_names_are_reused():
    state = blocks.begin_cartographic("fixture", "Veo un portón cerca de Fuente del Olmo.")
    names = {0: ["Fuente del Olmo"]}
    candidate = prompt.operation_input(state, [], protected_toponyms=names)
    baseline = prompt.baseline_input(candidate, stage="E0")
    assert baseline == original.operation_input(state, [], arm="common", protected_toponyms=names,
                                               provenance={prompt.MARKER: prompt.VERSION})
    assert candidate["prompt_sha256"] != baseline["prompt_sha256"]
    assert "Fuente del Olmo" not in candidate["prompt"]
    result = blocks.decode_cartographic(candidate["request"],
        '[{"turn":0,"units":[{"text":"I see a gate near __TOPONYM_000__.","replaces":[]}]}]')
    assert result[0]["units"][0]["text"].endswith("Fuente del Olmo.")
    with pytest.raises(blocks.BlockError, match="prompt candidato"):
        prompt.baseline_input({**candidate, "prompt": candidate["prompt"] + " "}, stage="E0")


def test_prompt_for_flexible_round_uses_native_units_format():
    state = blocks.begin_cartographic("fixture", "Hay árboles en la plaza.")
    request = blocks.cartographic_request(state, [], arm="common")
    proposal = blocks.cartographic_proposal(state, [], request, producer="fixture",
        raw_output='[{"turn":0,"units":[{"text":"There are trees in the plaza.","replaces":[]}]}]')
    review = blocks.operational_admission(state, proposal)
    state = blocks.accept(state, proposal, review, arm="common")
    turns = [blocks.literal_turn("¿Qué ves?", "No veo fuentes.")]
    candidate = prompt.operation_input(state, turns)
    assert prompt.baseline_input(candidate, stage="E1")["request"]["turn_indices"] == [1]
    assert blocks.decode_cartographic(candidate["request"], '[{"text":"I cannot see fountains."}]') == [
        {"turn": 1, "units": [{"text": "I cannot see fountains.", "replaces": []}]}]
    assert "No veo fuentes." in candidate["prompt"]


def test_correction_needs_a_unique_reference_and_preserves_its_marker():
    source = "Corrijo. Hay cuatro puertas."
    prior = ["Hay tres puertas.", "Hay cinco puertas."]
    active = {"0.1": "There are three doors.", "0.2": "There are five doors."}
    assert fidelity.assess(source, ["Correction: There are four doors."], prior_sources=prior,
                           active_units=active)["reason"] == "CORRECTION_UNVERIFIED"
    assert fidelity.assess(source, ["There are four doors."], prior_sources=prior[:1],
                           active_units={"0.1": active["0.1"]})["reason"] == "CORRECTION_UNVERIFIED"
