from importlib import import_module
from hashlib import sha256
import json
from pathlib import Path

import pytest

from src.tfg_phase0 import dialogue_proposition_history as v2

v3 = import_module("fases.04_integracion_ia.DialogueVPR.dialogue_proposition_history_v3")
from src.tfg_phase0 import dialogue_text_blocks as blocks


FIXTURES = Path(__file__).resolve().parents[4] / "tests/fixtures"


def propose(state, english, *, question=None, answer=None):
    turn = len(state["events"])
    return blocks.proposal(
        state, [blocks.literal_turn(question, answer)] if turn else [],
        [{"turn": turn, "units": [{"text": literal, "replaces": []} for literal in english]}],
        origin={"kind": "qwen_native", "producer": "Qwen/Qwen3-8B", "variant": blocks.CARTOGRAPHIC,
                "prompt_version": blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION if turn else blocks.CARTOGRAPHIC_PROMPT_VERSION,
                "native_output_sha256": "1"*64, "prompt_sha256": "2"*64},
    )


def test_new_bilingual_controls_and_explicit_correction():
    raw = (FIXTURES / "pgx_bilingual_cases.json").read_bytes()
    source = json.loads(raw)
    decisions = {}
    for case in source["cases"]:
        state = blocks.begin_cartographic(case["case_id"], case["source"])
        verdict = v3.assess(state, propose(state, case["translation"]))
        decisions[case["case_id"]] = {key: verdict[key] for key in ("decision", "reason")}

    corrections = {}
    for case in source["explicit_correction"]:
        state = blocks.begin_cartographic(case["case_id"], case["initial"])
        initial = propose(state, case["translation"])
        assert v2.assess(state, initial)["decision"] == "admitted"
        state["events"].append({"proposal": initial, "arm": "common"})
        change = propose(state, case["next_translation"], question=case["question"], answer=case["answer"])
        corrected = v2.assess(state, change)
        assert list(corrected["retire"]) == ["0.1"]
        assert "0.2" in corrected["unaffected_units"]
        with pytest.raises(blocks.BlockError) as error:
            v3.assess(state, change)
        corrections[case["case_id"]] = {"operational_v2": corrected["decision"], "candidate_v3_e0": str(error.value)}

    labels = json.loads((FIXTURES / "pgx_bilingual_labels.json").read_bytes())
    assert labels["input_sha256"] == sha256(raw).hexdigest()
    assert labels["scientific_independence"] is False
    assert decisions == labels["labels"]
    assert corrections == labels["explicit_correction"]
