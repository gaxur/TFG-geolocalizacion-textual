import json
from pathlib import Path

import pytest

from tfg_phase0 import dialogue_text_blocks as blocks
from tfg_phase0 import qwen_fidelity_constrained as candidate


CASES = json.loads((Path(__file__).resolve().parents[4] / "tests/fixtures/qwen_fidelity_constrained_e0.json").read_bytes())


def native(units):
    return json.dumps([{"turn": 0, "units": [{"text": unit, "replaces": []} for unit in units]}])


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_accepts_faithful_e0_and_rejects_referent_or_visibility_loss(case):
    inp = candidate.operation_input(blocks.begin_cartographic("fixture", case["source"]), [])
    assert candidate.baseline_input(inp, stage="E0")["prompt"] != inp["prompt"]
    assert candidate.assess(inp, native(case["reference"]))["decision"] == "admit"
    if case["id"] == "tower-wall":
        changed = native(case["reference"]).replace("The wall", "A wall")
        assert candidate.assess(inp, changed)["decision"] == "terminal"
    else:
        for original, changed in (("I see a door.", "There is a door."),
                                  ("I cannot see fountains.", "There are no fountains.")):
            verdict = candidate.assess(inp, native(case["reference"]).replace(original, changed))
            assert verdict["category"] == "semantic_error"


@pytest.mark.parametrize("raw", [
    '{"turn":0,"units":[{"text":"I see a tower.","replaces":[]}]}',
    "[]",
    '[{"turn":0,"units":[]}]',
    '[{"turn":0,"units":[{"text":"I see a tower.","replaces":["0.1"]}]}]',
    '[{"turn":1,"units":[{"text":"I see a tower.","replaces":[]}]}]',
    '[{"turn":0,"units":[{"text":"I see a tower.","replaces":[]}],"source":"fixture"}]',
    '[{"turn":0,"turn":0,"units":[{"text":"I see a tower.","replaces":[]}]}]',
    '[{"turn":0,"units":[{"text":"I see a tower.","replaces":[]}]}',
])
def test_rejects_invalid_e0_shape(raw):
    inp = candidate.operation_input(blocks.begin_cartographic("fixture", "Veo una torre."), [])
    with pytest.raises(blocks.BlockError, match="array restringido E0"):
        candidate.decode(inp["request"], raw)


def test_restores_protected_names_and_accepts_both_key_orders():
    inp = candidate.operation_input(blocks.begin_cartographic("fixture", "Veo la Fuente del Olmo."), [],
                                    protected_toponyms={0: ["Fuente del Olmo"]})
    raw = ' [ {"units":[{"replaces":[],"text":"I see __TOPONYM_000__ at the \\"café\\"."}],"turn":0}]\n'
    assert candidate.decode(inp["request"], raw)[0]["units"][0]["text"] == 'I see Fuente del Olmo at the "café".'
