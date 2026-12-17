import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUN = Path("/tmp/opencode/dq-pilot11-h27-generation-v1")
REVIEW = Path("/tmp/opencode/dq-pilot11-h27-review-v2")
RAW = json.loads((RUN / "raw-output.json").read_text())
OUTCOME = json.loads((RUN / "host-outcome.json").read_text())
TELEMETRY = json.loads((RUN / "telemetry.json").read_text())
RELEASE = json.loads((RUN / "release.json").read_text())
VALIDATION = json.loads((RUN / "validation-report.json").read_text())
FINAL = json.loads(Path("/tmp/opencode/dq-pilot11-h27-generation-final-manifest.json").read_text())
CONSUMED = json.loads((ROOT / "config/dq_pilot11_h27_generation_authorization.consumed.json").read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_authorization_and_artifact_chain():
    auth = ROOT / "config/dq_pilot11_h27_generation_authorization.json"
    assert sha256(auth) == CONSUMED["authorization_sha256_before_execution"] == FINAL["authorization_sha256"]
    assert sha256(RUN / "raw-output.json") == CONSUMED["raw_output_sha256"] == FINAL["raw_output_sha256"]
    assert sha256(RUN / "host-outcome.json") == CONSUMED["host_outcome_sha256"] == FINAL["host_outcome_sha256"]
    assert sha256(RUN / "telemetry.json") == CONSUMED["telemetry_sha256"] == FINAL["telemetry_sha256"]
    assert sha256(RUN / "release.json") == CONSUMED["release_sha256"] == FINAL["release_sha256"]


def test_exactly_one_generate_call_and_frozen_input():
    execution = TELEMETRY["execution"]
    assert execution["model_loads"] == execution["generate_calls"] == execution["queries"] == execution["dialogue_rounds"] == 1
    assert execution["images"] == 4 and execution["automatic_retries"] == execution["fallbacks"] == 0
    assert execution["answerer"] is execution["cmpl"] is execution["ct2l_e1"] is False
    assert TELEMETRY["input"] == {"query_id": "H27", "image_order": ["I1", "I2", "I3", "I4"], "images": 4, "input_tokens": 3967, "pixel_values_shape": [14652, 1176], "image_grid_thw": [[1, 54, 74], [1, 54, 74], [1, 54, 74], [1, 36, 74]]}
    tree = ast.parse((ROOT / "fases/05_experimentos/DialogueVPR/scripts/dq_pilot11_h27_generation_worker.py").read_text())
    attributes = [node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
    assert attributes.count("generate") == 1


def test_raw_output_tokens_and_native_format_are_preserved():
    assert RAW["generate_calls"] == 1 and RAW["generated_tokens"] == len(RAW["generated_token_ids"]) == 465
    assert RAW["last_token_id"] == 151645 and RAW["termination_reason"] == "eos_or_stop_token"
    assert RAW["raw_output_sha256"] == hashlib.sha256(RAW["raw_output"].encode()).hexdigest()
    assert RAW["raw_output_sha256"] == OUTCOME["native_output_sha256"]
    assert RAW["raw_output"].lstrip().startswith("<think>") and RAW["raw_output"].rstrip().endswith("</question>")
    match = re.search(r"<question>(.*?)</question>", RAW["raw_output"], re.DOTALL)
    assert match and match.group(1).strip() == OUTCOME["public_question"]


def test_reasoning_is_private_and_question_is_literal():
    internal = json.loads((RUN / "internal-reasoning.json").read_text())
    question = "What specific feature can be seen on the building to the left of the witness?"
    assert internal["public"] is False and internal["scientific_evidence"] is False
    assert OUTCOME["native_question"] == OUTCOME["public_question"] == FINAL["question"] == question
    assert internal["reasoning_internal"] not in OUTCOME["public_question"]
    assert OUTCOME["automatic_approval"] is False


def test_host_validation_separates_format_from_perception():
    assert VALIDATION["status"] == "FORMAT_AND_TEXT_SAFETY_VALID_PERCEPTUAL_REVIEW_PENDING"
    validators = VALIDATION["validators"]
    assert validators["native_xml_format"]["status"] == "PASS"
    assert validators["single_complete_question"]["status"] == "PASS"
    assert validators["ground_truth_coordinates_ranks_absent"]["status"] == "PASS"
    assert validators["visual_grounding"]["status"] == "PENDING_PERCEPTUAL_REVIEW"
    assert validators["discriminative_capacity"]["status"] == "PENDING_PERCEPTUAL_REVIEW"
    assert validators["user_answerable"]["status"] == "PENDING_PERCEPTUAL_REVIEW"
    assert validators["semantic_novelty"]["status"] == "PENDING_HUMAN_REVIEW"


def test_telemetry_and_release():
    assert TELEMETRY["generation"]["generated_tokens"] == 465
    assert TELEMETRY["generation"]["do_sample"] is False and TELEMETRY["generation"]["num_beams"] == 1
    assert TELEMETRY["generation"]["termination_reason"] == "eos_or_stop_token"
    assert TELEMETRY["resources"]["cuda_peak_allocated_bytes"] == 17489911296
    assert TELEMETRY["warnings"] == []
    assert RELEASE["status"] == "RESOURCES_RELEASED" and RELEASE["generate_calls"] == RELEASE["inferences"] == 1
    assert subprocess.check_output(["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"], text=True).strip() == ""


def test_review_package_is_blind_and_not_completed():
    manifest = json.loads((REVIEW / "manifest.json").read_text())
    package = json.loads((REVIEW / "blind/package.json").read_text())
    assert manifest["status"] == "HUMAN_REVIEW_PREPARED_NOT_COMPLETED"
    assert manifest["internal_reasoning_exposed"] is False and manifest["ground_truth_used"] is False
    assert package["question"] == OUTCOME["public_question"] and package["automatic_approval"] is False
    text = (REVIEW / "blind/package.json").read_text().casefold()
    assert all(term not in text for term in ("candidate_id", "image_id", "ct2l_rank", "latitude", "longitude", "reasoning_internal"))


def test_authorization_is_consumed_and_dialogue_did_not_continue():
    assert CONSUMED["authorization_consumed"] is True and CONSUMED["reusable"] is False
    assert CONSUMED["additional_generation_authorized"] is False
    assert CONSUMED["human_answer_used"] is False and CONSUMED["ct2l_e1_used"] is False
    assert FINAL["human_answer_authorized"] is False and FINAL["ct2l_e1_authorized"] is False
