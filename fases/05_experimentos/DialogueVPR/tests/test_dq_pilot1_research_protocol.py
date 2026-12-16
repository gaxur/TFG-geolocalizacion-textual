import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[4]
PROTOCOL = json.loads((ROOT / "fases/05_experimentos/DialogueVPR/config/dq_pilot1_research_transfer_protocol.json").read_text())
SCHEMA = json.loads((ROOT / "schemas/dq_pilot_host_outcome_v1.schema.json").read_text())


def test_protocol_keeps_official_reproduction_and_madrid_transfer_separate():
    assert PROTOCOL["method_identity"]["official_repository"]["commit"] == "61f101cd7078d97e592dc3730310c4187929ba12"
    assert PROTOCOL["method_identity"]["questioner_checkpoint"]["revision"] == "cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40"
    assert set(PROTOCOL["tracks"]) == {"OFFICIAL_REPRODUCTION", "MADRID_ZERO_SHOT_TRANSFER"}
    assert PROTOCOL["tracks"]["OFFICIAL_REPRODUCTION"]["madrid_or_ct2l_claim_permitted"] is False
    assert PROTOCOL["tracks"]["MADRID_ZERO_SHOT_TRANSFER"]["training_or_fine_tuning_permitted"] is False


def test_native_method_is_not_rewritten_as_direct_v3():
    native = PROTOCOL["native_method"]
    assert native["candidate_images"] == 4
    assert native["output_format"] == "<think>...</think><question>...</question>"
    assert native["native_stop_supported"] is False
    assert native["native_abstain_supported"] is False
    assert native["native_alternatives_supported"] is False
    assert PROTOCOL["host_terminal_policy"]["host_question_template_permitted"] is False
    assert PROTOCOL["host_terminal_policy"]["terminal_decisions_attributed_to_dq_pilot"] is False


def test_minimum_pilot_is_cpu_only_design_without_gt_or_sealed_sets():
    pilot = PROTOCOL["minimum_pilot"]
    execution = PROTOCOL["execution"]
    assert pilot["query_id"] == "H27" and pilot["selection_uses_ground_truth"] is False
    assert pilot["input_representation"] == "four individual Mapillary images in frozen candidate order"
    assert pilot["atlases_used"] is False and pilot["automatic_retries"] == 0
    assert all(execution[key] is False for key in ("network_permitted", "downloads_permitted", "gpu_permitted", "inference_permitted", "training_permitted", "fine_tuning_permitted", "h38_h61_opened", "i01_i20_used", "ct2l_e1_permitted"))


def outcome(action, reason, source):
    ask = action == "ASK"
    return {
        "schema_version": "1.0",
        "contract_version": "dq-pilot-host-outcome-v1",
        "action": action,
        "reason": reason,
        "decision_source": source,
        "native_stop_supported": False,
        "native_output_sha256": "a" * 64 if action != "STOP" else None,
        "candidate_refs": ["C1", "C2", "C3", "C4"] if ask else [],
        "image_refs": ["I1", "I2", "I3", "I4"] if ask else [],
        "native_question": "¿Qué forma tiene la entrada principal?" if ask else "",
        "public_question": "¿Qué forma tiene la entrada principal?" if ask else "",
        "semantic_review_required": ask,
        "perceptual_review_required": ask,
        "automatic_approval": False,
    }


def test_host_outcome_schema_distinguishes_native_ask_and_host_terminals():
    Draft202012Validator.check_schema(SCHEMA)
    validator = Draft202012Validator(SCHEMA)
    validator.validate(outcome("ASK", "NONE", "dq_pilot_native_question"))
    validator.validate(outcome("STOP", "INSUFFICIENT_VISUAL_COVERAGE", "atlas_pre_inference_gate"))
    abstain = outcome("ABSTAIN", "GROUNDING_UNVERIFIABLE", "atlas_post_inference_gate")
    abstain["native_question"] = "Is there a tower?"
    validator.validate(abstain)


def test_dq_pilot_cannot_claim_native_stop_or_automatic_approval():
    invalid = outcome("STOP", "INSUFFICIENT_VISUAL_COVERAGE", "dq_pilot_native_question")
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMA).validate(invalid)
    invalid = outcome("ASK", "NONE", "dq_pilot_native_question")
    invalid["automatic_approval"] = True
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMA).validate(invalid)
