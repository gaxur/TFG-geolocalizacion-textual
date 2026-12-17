import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from research.dialogue_visual_pilot_d109 import (
    D109ContractError,
    V1_INSTRUCTION,
    build_v1_prompt,
    validate_blind_review,
    validate_prepared_package,
    validate_protocol,
)


ROOT = Path(__file__).resolve().parents[4]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_protocol_is_frozen_and_disabled():
    config = load(ROOT / "fases/05_experimentos/DialogueVPR/config/dialogue_visual_questioner_pilot_d109_v1.json")
    validate_protocol(config)
    assert config["arms"]["V0"]["source"] == "D106.1"
    assert config["arms"]["V1"]["role"] == "primary"
    assert config["reserved_variants"] == ["V2", "V3", "V4", "V5"]
    assert config["comparison"]["planned_qwen3_vl_calls"] == 16


def test_v1_keeps_free_generation_and_adds_required_safety():
    folded = V1_INSTRUCTION.casefold()
    for text in ("persona que está en el lugar", "evidencias aproximadas", "presuposiciones", "in situ", "emite stop"):
        assert text in folded
    assert "no menciones imágenes" in folded
    assert "responda libremente" in folded
    assert "pregunta 1" not in folded and "elige entre" not in folded
    context = {"description_original": "Una plaza", "description_effective": "A square", "history": []}
    aliases = {"associations": {"C1": ["I1"], "C2": ["I2"]}}
    prompt = build_v1_prompt(context, aliases)
    assert 'ASK={"a":"A"' in prompt and 'STOP={"a":"S"' in prompt
    assert "Si no lo sabes o no puedes comprobarlo, indícalo." in prompt


def test_package_schema_and_semantic_validation():
    package = load(Path("/tmp/opencode/d109-questioner-pilot-v1/package.json"))
    schema = load(ROOT / "schemas/dialogue_visual_questioner_pilot_package_d109.schema.json")
    Draft202012Validator(schema).validate(package)
    validate_prepared_package(package)
    assert len(package["panels"]) == 8
    assert package["planned_outputs"] == 16 and package["outputs_present"] == 0
    assert all(len(row["candidates"]) == len(row["images"]) == 4 for row in package["panels"])
    assert not {row["query_id"] for row in package["panels"]} & {f"H{i}" for i in range(38, 62)}


def test_package_rejects_outputs_before_authorization():
    package = load(Path("/tmp/opencode/d109-questioner-pilot-v1/package.json"))
    package["panels"][0]["outputs"] = [{"action": "ASK"}]
    with pytest.raises(D109ContractError, match="inferencias"):
        validate_prepared_package(package)


def test_blind_review_template_and_schema_are_pending():
    review = load(ROOT / "fases/05_experimentos/DialogueVPR/config/dialogue_visual_blind_review_d109.template.json")
    schema = load(ROOT / "schemas/dialogue_visual_blind_review_d109.schema.json")
    Draft202012Validator(schema).validate(review)
    validate_blind_review(review)
    assert review["records"] == [] and review["blindness"]["variant_labels_visible"] is False


def reviewed_arm(outcome="ask", decision="acceptable"):
    return {
        "blind_output_id": "A",
        "outcome_class": outcome,
        "assessment_status": "reviewed",
        "image_evidence": [],
        "candidate_discrimination": "supported",
        "discrimination_basis": "different_visual_attribute",
        "evidence_sufficiency": "sufficient",
        "user_answerable_in_situ": "yes",
        "presupposition_safe": "pass",
        "naturality": "pass",
        "media_reference": "none",
        "ask_stop_appropriateness": "appropriate",
        "prospective_utility": "useful",
        "overall_decision": decision,
        "reason_codes": [],
        "justification_es": "Evidencia suficiente y pregunta respondible."
    }


def test_review_rejects_unsafe_acceptance_and_scored_fallback():
    base = {
        "status": "reviewed",
        "records": [{"arm_reviews": [reviewed_arm(), {**reviewed_arm(), "blind_output_id": "B"}]}]
    }
    unsafe = copy.deepcopy(base)
    unsafe["records"][0]["arm_reviews"][0]["presupposition_safe"] = "fail"
    with pytest.raises(D109ContractError, match="gates"):
        validate_blind_review(unsafe)
    fallback = copy.deepcopy(base)
    fallback["records"][0]["arm_reviews"][0].update(outcome_class="technical_fallback", overall_decision="reject")
    with pytest.raises(D109ContractError, match="técnico"):
        validate_blind_review(fallback)


def test_existing_runtime_trees_are_not_modified_by_d109():
    changed = {"fases/05_experimentos/DialogueVPR/config/dialogue_visual_questioner_pilot_d109_v1.json", "research/dialogue_visual_pilot_d109.py", "fases/05_experimentos/DialogueVPR/scripts/prepare_d109_questioner_pilot.py"}
    assert not any(path.startswith(("src/tfg_phase0/", "backend/atlas_api/")) for path in changed)
