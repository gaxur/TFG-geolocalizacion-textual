import hashlib
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from research.dq_pilot_zero_shot_v1 import (
    DQPilotHostError,
    build_native_messages,
    host_terminal,
    parse_native_output,
    select_instruction,
    validate_native_question,
)

ROOT = Path(__file__).resolve().parents[4]
ART = Path("/tmp/opencode/dq-pilot2-h27-v1")
MODEL = Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce")
SCHEMA = json.loads((ROOT / "schemas/dq_pilot_host_outcome_v1.schema.json").read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_official_code_and_lightweight_checkpoint_identity():
    manifest = json.loads((ART / "manifest.json").read_text())
    assert manifest["code"]["commit"] == "61f101cd7078d97e592dc3730310c4187929ba12"
    assert manifest["code"]["tree"] == "9b5c69311aa117e93a31a51906f3db9db2019a53"
    assert manifest["checkpoint"]["revision"] == "cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40"
    assert manifest["checkpoint"]["expected_total_weight_bytes"] == 16584333312
    assert manifest["checkpoint"]["weights_complete"] is False
    assert all(not row["present"] for row in manifest["checkpoint"]["actual_shards"].values())
    assert (MODEL / "config.json").is_file() and (MODEL / "tokenizer.json").is_file()


def test_h27_panel_order_integrity_and_no_privileged_blind_fields():
    request = json.loads((ART / "request.json").read_text())
    blind = json.loads((ART / "blind/package.json").read_text())
    private = json.loads((ART / "private-lineage.json").read_text())
    assert blind["candidate_order"] == ["C1", "C2", "C3", "C4"]
    assert blind["image_order"] == ["I1", "I2", "I3", "I4"]
    assert [row["ct2l_rank"] for row in private["records"]] == [1, 2, 3, 12]
    assert [row["image_id"] for row in private["records"]] == ["1077819482712344", "633353605560805", "1073198773173279", "164032475645528"]
    for row in request["images"]:
        assert sha256(ART / "blind" / row["logical_path"]) == row["sha256"]
    assert blind["ranking_scores_exposed"] is False and blind["ground_truth_used"] is False
    blind_text = (ART / "blind/package.json").read_text().casefold()
    assert all(term not in blind_text for term in ('"candidate_id"', '"image_id"', '"ct2l_rank"', '"ct2l_score"', '"latitude"', '"longitude"', "1077819482712344", "633353605560805", "1073198773173279", "164032475645528"))


def test_native_prompt_is_official_structure_and_deterministic():
    index, instruction = select_instruction(42)
    assert index == 2
    built = build_native_messages(image_refs=["I1", "I2", "I3", "I4"], dialogue_history="Witness: descripción", seed=42)
    assert built["instruction_index"] == 2
    user = built["messages"][1]["content"]
    assert [item["image_ref"] for item in user if item["type"] == "image"] == ["I1", "I2", "I3", "I4"]
    assert [item["text"] for item in user if item["type"] == "text"][0] == instruction
    assert "Dialogue History:\nWitness: descripción" in [item["text"] for item in user if item["type"] == "text"][-1]
    assert "STOP" not in json.dumps(built) and "ABSTAIN" not in json.dumps(built)


def test_native_parser_separates_private_reasoning_and_public_question():
    parsed = parse_native_output("<think>Compare facades carefully.</think><question>Is the entrance arched?</question>")
    assert parsed == {"reasoning_internal": "Compare facades carefully.", "question": "Is the entrance arched?"}
    result = validate_native_question("<think>Compare facades carefully.</think><question>Is the entrance arched?</question>", history_questions=[], outcome_schema=SCHEMA)
    assert result["action"] == "ASK" and result["public_question"] == "Is the entrance arched?"
    assert result["reasoning_public"] is False and result["automatic_approval"] is False
    assert "Compare facades" not in result["public_question"]


@pytest.mark.parametrize("raw,reason", [
    ("<think>x</think><question></question>", "native_output:question_empty"),
    ("<question>Is it arched?</question>", "native_output:format_invalid"),
    ("<think>x</think><question>Is there a person?</question>", "question:temporary"),
    ("<think>x</think><question>Which candidate image has an arch?</question>", "question:internal_reference"),
])
def test_invalid_native_questions_are_rejected_without_rewrite(raw, reason):
    with pytest.raises(DQPilotHostError) as error:
        validate_native_question(raw, history_questions=[], outcome_schema=SCHEMA)
    assert reason in error.value.reasons


def test_redundancy_and_host_terminals_are_separate_from_native_model():
    raw = "<think>x</think><question>Is the entrance arched?</question>"
    with pytest.raises(DQPilotHostError) as error:
        validate_native_question(raw, history_questions=["Is the entrance arched?"], outcome_schema=SCHEMA)
    assert "question:redundant" in error.value.reasons
    stop = host_terminal(action="STOP", reason="INSUFFICIENT_VISUAL_COVERAGE", native_raw=None, outcome_schema=SCHEMA)
    abstain = host_terminal(action="ABSTAIN", reason="GROUNDING_UNVERIFIABLE", native_raw=raw, outcome_schema=SCHEMA)
    assert stop["decision_source"] == "atlas_pre_inference_gate" and stop["native_output_sha256"] is None
    assert abstain["decision_source"] == "atlas_post_inference_gate" and abstain["native_output_sha256"]
    assert stop["native_stop_supported"] is abstain["native_stop_supported"] is False


def test_processor_cpu_preflight_and_gpu_request_remain_non_executable():
    processor = json.loads((ART / "processor-cpu-preflight.json").read_text())
    authorization = json.loads((ART / "authorization.request.json").read_text())
    assert processor["gpu_used"] is False and processor["model_weights_loaded"] is False
    assert processor["image_grid_thw"] == [[1, 54, 74], [1, 54, 74], [1, 54, 74], [1, 36, 74]]
    assert processor["request_sha256"] == sha256(ART / "request.json")
    assert authorization["approved"] is False and authorization["gpu_authorized"] is False
    assert authorization["status"] == "BLOCKED_CHECKPOINT_WEIGHTS_MISSING_NOT_AUTHORIZED"
    Draft202012Validator.check_schema(SCHEMA)
