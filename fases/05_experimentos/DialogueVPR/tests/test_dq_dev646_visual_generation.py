import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from research.ndev_syn_visual_annotation_v1 import (
    NdevSynVisualError,
    annotation_schema,
    build_prompt,
    build_review_package,
    finalize_raw_annotation,
    validate_annotation,
)

ROOT = Path(__file__).resolve().parents[4]


def valid_payload():
    return {
        "status": "PROPOSED",
        "observations": [
            {"claim_id": "C1", "status": "OBSERVED", "category": "road_geometry", "text_es": "La calle es estrecha y continúa recta", "permanent": True, "grounding": {"image_alias": "ESCENA", "region": "center", "visual_basis_es": "Los bordes de la calzada convergen hacia el fondo"}},
            {"claim_id": "C2", "status": "OBSERVED", "category": "facade_or_building", "text_es": "Hay edificios de varias plantas a ambos lados", "permanent": True, "grounding": {"image_alias": "ESCENA", "region": "whole_scene", "visual_basis_es": "Dos frentes edificados delimitan lateralmente la vía"}},
            {"claim_id": "C3", "status": "AMBIGUOUS", "category": "intersection", "text_es": "Podría abrirse otra calle al fondo", "permanent": False, "grounding": {"image_alias": "ESCENA", "region": "background", "visual_basis_es": "El final visible queda parcialmente oculto"}},
        ],
        "description_es": "Estoy en una calle estrecha que continúa recta, con edificios de varias plantas a ambos lados.",
        "description_claim_ids": ["C1", "C2"],
        "limitations_es": ["El fondo de la calle no se distingue con claridad"],
    }


def test_schema_prompt_and_grounding_contract():
    assert not list(Draft202012Validator.check_schema(annotation_schema()) or [])
    prompt = build_prompt()
    assert "solo JSON válido" in prompt and "AMBIGUOUS" in prompt and "NOT_VERIFIABLE" in prompt
    annotation = validate_annotation(valid_payload())
    assert annotation["approved"] is False
    assert annotation["human_review_required"] is True
    assert annotation["description_sha256"] == hashlib.sha256(valid_payload()["description_es"].encode()).hexdigest()
    assert annotation_schema()["oneOf"][0]["properties"]["observations"]["maxItems"] == 3
    assert "máximo 3 observaciones" in prompt


@pytest.mark.parametrize("mutate,reason", [
    (lambda row: row["description_claim_ids"].append("C3"), "description_uses_unconfirmed_claim"),
    (lambda row: row.update(description_es="La imagen Mapillary muestra una calle y dos edificios permanentes."), "description_internal_leak"),
    (lambda row: row["observations"][0].update(text_es="Hay coches en la calle"), "temporary_marked_permanent"),
])
def test_contract_rejects_ungrounded_leaky_or_temporary_descriptions(mutate, reason):
    payload = valid_payload(); mutate(payload)
    with pytest.raises(NdevSynVisualError) as error:
        validate_annotation(payload)
    assert any(row == reason or row.endswith(f":{reason}") for row in error.value.reasons)


def test_raw_first_preserves_valid_and_rejected_outputs(tmp_path):
    valid_root = tmp_path / "valid"
    proposal = finalize_raw_annotation(output_root=valid_root, query_id="NDEV-SYN-001", raw=json.dumps(valid_payload(), ensure_ascii=False), output_tokens=100, maximum_new_tokens=512, termination_reason="stop_token", image_sha256="a" * 64)
    assert (valid_root / "raw-output.json").is_file() and (valid_root / "proposal.json").is_file()
    assert proposal["approved"] is False and proposal["eligible_for_dataset_freeze"] is False
    rejected = valid_payload(); rejected["description_claim_ids"].append("C3")
    rejected_root = tmp_path / "rejected"
    with pytest.raises(NdevSynVisualError):
        finalize_raw_annotation(output_root=rejected_root, query_id="NDEV-SYN-002", raw=json.dumps(rejected, ensure_ascii=False), output_tokens=100, maximum_new_tokens=512, termination_reason="stop_token", image_sha256="b" * 64)
    assert (rejected_root / "raw-output.json").is_file() and (rejected_root / "failure.json").is_file()
    assert not (rejected_root / "proposal.json").exists()


def test_review_package_never_auto_approves(tmp_path):
    campaign = tmp_path / "campaign"; campaign.mkdir(); query = campaign / "NDEV-SYN-001"
    finalize_raw_annotation(output_root=query, query_id="NDEV-SYN-001", raw=json.dumps(valid_payload(), ensure_ascii=False), output_tokens=80, maximum_new_tokens=512, termination_reason="stop_token", image_sha256="a" * 64)
    assets = {"assets": [{"query_id": "NDEV-SYN-001", "logical_path": "images/a.jpg", "sha256": "a" * 64, "size_bytes": 1, "license": "CC-BY-SA-4.0", "attribution": "author", "source_page_url": "https://example.invalid"}]}
    package = build_review_package(campaign_root=campaign, assets=assets)
    assert package["status"] == "PENDING_INDEPENDENT_HUMAN_REVIEW"
    assert package["records"][0]["review"] is None
    assert package["records"][0]["proposal"]["approved"] is False


def test_review_package_preserves_rejected_raw_without_promoting_claims(tmp_path):
    campaign = tmp_path / "campaign"; query = campaign / "NDEV-SYN-001"; query.mkdir(parents=True)
    raw = {"query_id": "NDEV-SYN-001", "image_sha256": "a" * 64, "raw": "{", "stage": "generated_before_any_parse_or_validation"}
    failure = {"query_id": "NDEV-SYN-001", "status": "validation_rejected", "raw_output_preserved": True, "reasons": ["JSONDecodeError"]}
    (query / "raw-output.json").write_text(json.dumps(raw)); (query / "failure.json").write_text(json.dumps(failure))
    assets = {"assets": [{"query_id": "NDEV-SYN-001", "logical_path": "images/a.jpg", "sha256": "a" * 64, "size_bytes": 1, "license": "CC-BY-SA-4.0", "attribution": "author", "source_page_url": "https://example.invalid"}]}
    package = build_review_package(campaign_root=campaign, assets=assets)
    assert package["status"] == "REJECTED_OUTPUTS_DIAGNOSTIC_REVIEW_ONLY"
    assert package["records"][0]["proposal"] is None and package["records"][0]["validation_failure"]["status"] == "validation_rejected"


def test_real_assets_are_six_and_private_context_is_absent():
    assets = json.loads((ROOT / "config/ndev_syn_v1_visual_generation_assets.json").read_text())
    assert len(assets["assets"]) == 6
    assert [row["query_id"] for row in assets["assets"]] == [f"NDEV-SYN-{index:03d}" for index in range(1, 7)]
    assert len({row["sha256"] for row in assets["assets"]}) == 6
    forbidden = {"latitude", "longitude", "candidate_id", "ranking", "epsg25830", "gt", "distance_to_gt_m"}
    assert all(not (set(row) & forbidden) for row in assets["assets"])
    assert assets["ground_truth_included"] is assets["coordinates_included"] is assets["candidate_identity_included"] is assets["ranking_included"] is False


def test_gpu_request_is_zero_budget_and_worker_gates_before_torch(tmp_path):
    request = json.loads((ROOT / "fases/05_experimentos/DialogueVPR/config/ndev_syn_v1_visual_generation_gpu.request.json").read_text())
    assert request["approved"] is False and request["gpu_authorized"] is False
    assert request["effective_authorized_budget"] == {"maximum_model_loads": 0, "maximum_inferences": 0}
    worker = (ROOT / "scripts/qwen3_vl_ndev_syn_description_worker.py").read_text()
    assert worker.index("validate_inputs(args)") < worker.index("import torch")
    assert "maximum_model_loads\": 1" in worker and "inference_count not in {1, 6}" in worker
    assert "for record, asset, path in paths" in worker
    assert "validation_rejected_no_retry" in worker
