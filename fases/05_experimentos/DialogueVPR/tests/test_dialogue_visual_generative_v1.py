import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
from jsonschema import Draft202012Validator

from research.dialogue_visual_generative_v1 import (
    VisualDialogueContractError,
    build_cached_visual_context,
    build_worker_request,
    fail_closed_stop,
    interpret_free_answer,
    questions_equivalent,
    select_diverse_candidates,
    validate_decision,
)
from src.tfg_phase0.crs import wgs84_to_epsg25830


def ranking():
    return {
        "gallery_id": "madrid-50m",
        "results": [
            {
                "rank": index,
                "candidate_id": f"candidate-{index:02d}",
                "latitude": 40.4100 + index * 0.0004,
                "longitude": -3.7100 + index * 0.0004,
                "cosine_similarity": 1 - index / 100,
            }
            for index in range(1, 21)
        ],
    }


def catalog():
    candidates = []
    for row in ranking()["results"]:
        easting, northing = wgs84_to_epsg25830(row["latitude"], row["longitude"])
        candidates.append({
                "candidate_id": row["candidate_id"],
                "latitude": row["latitude"],
                "longitude": row["longitude"],
                "generation": {
                    "center_easting_m": easting,
                    "center_northing_m": northing,
                },
            })
    return {"candidates": candidates}


def cache_asset(cache_root: Path, image_id: str, raw: bytes):
    images = cache_root / "images"
    metadata = cache_root / "metadata"
    images.mkdir(parents=True, exist_ok=True)
    metadata.mkdir(parents=True, exist_ok=True)
    path = images / f"{image_id}.jpg"
    path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    (metadata / f"{image_id}.json").write_text(
        json.dumps(
            {
                "image_id": image_id,
                "logical_path": f"images/{image_id}.jpg",
                "sha256": digest,
                "size_bytes": len(raw),
                "media_type": "image/jpeg",
                "license": "CC-BY-SA-4.0",
                "attribution": f"Mapillary {image_id}",
                "source_page_url": f"https://www.mapillary.com/app/?pKey={image_id}",
            }
        ),
        encoding="utf-8",
    )


def context_fixture(tmp_path: Path, image_count: int = 8):
    rows = ranking()["results"][:6]
    images = []
    for index in range(image_count):
        candidate = rows[index % len(rows)]
        image_id = str(1000 + index)
        cache_asset(tmp_path, image_id, f"fixture-{index}".encode())
        images.append(
            {
                "image_id": image_id,
                "latitude": candidate["latitude"],
                "longitude": candidate["longitude"],
                "orientation_degrees": None,
                "camera_type": "equirectangular",
                "sequence_id": f"sequence-{index}",
                "quality_score": 0.9 - index / 100,
                "width_px": 1024,
                "height_px": 768,
                "captured_at_epoch_ms": 1_700_000_000_000 + index,
            }
        )
    return build_cached_visual_context(
        session_id="fixture-session",
        iteration=0,
        description_original="Veo una plaza con fachadas distintas.",
        description_effective="I see a square with different facades.",
        history=[],
        ranking=ranking(),
        catalog=catalog(),
        inventory={"images": images},
        cache_root=tmp_path,
    )


def test_policy_and_profile_are_disabled_and_schemas_valid():
    root = Path(__file__).resolve().parents[4]
    policy = json.loads((root / "fases/05_experimentos/DialogueVPR/config/dialogue_visual_generative_offline_v1.json").read_text())
    profile = json.loads((root / "fases/05_experimentos/DialogueVPR/config/dialogue_visual_generative_profile.template.json").read_text())
    assert policy["enabled"] is False
    assert policy["serve_via_api"] is False
    assert policy["attach_to_d098_sessions"] is False
    assert policy["execution"]["automatic_retries"] == 0
    assert profile["approved"] is False
    assert profile["gpu_inference_permitted"] is False
    schema = json.loads((root / "schemas/dialogue_visual_generative_profile_v1.schema.json").read_text())
    Draft202012Validator(schema).validate(profile)


def test_candidate_selection_protects_top3_and_is_deterministic():
    first = select_diverse_candidates(ranking())
    second = select_diverse_candidates({**ranking(), "results": list(ranking()["results"])})
    assert first == second
    assert [row["rank"] for row in first[:3]] == [1, 2, 3]
    assert len(first) == 6
    assert all(row["rank"] <= 20 for row in first)


def test_builds_bounded_cached_context_without_gt_or_pixels(tmp_path):
    context = context_fixture(tmp_path)
    assert len(context["candidates"]) == 6
    assert 2 <= len(context["images"]) <= 8
    assert context["selection"]["protected_top3"] == 3
    assert context["protocol"] == {
        "ground_truth_used": False,
        "evaluation_metrics_used": False,
        "reference_images_used": False,
        "reserved_sets_used": False,
        "network_used": False,
        "pixels_used_for_selection": False,
        "vlm_outputs_used_for_selection": False,
        "ranking_scores_modified": False,
    }
    assert context["ranking"]["candidate_count"] == 20
    ranks = {row["candidate_id"]: row["rank"] for row in ranking()["results"]}
    assert any(ranks[row["candidate_id"]] > 6 for row in context["associations"])
    for association in context["associations"]:
        assert association["candidate_rank"] == ranks[association["candidate_id"]]
        assert association["within_round"] is True
    root = Path(__file__).resolve().parents[4]
    schema = json.loads((root / "schemas/dialogue_visual_generative_context_v1.schema.json").read_text())
    Draft202012Validator(schema).validate(context)


def test_missing_coverage_is_explicit_and_does_not_drop_candidate(tmp_path):
    context = context_fixture(tmp_path, image_count=2)
    assert len(context["candidates"]) == 6
    assert sum(row["coverage_status"] == "insufficient_evidence" for row in context["candidates"]) >= 4
    assert len(context["images"]) == 2


def test_forbidden_gt_and_reserved_sets_fail_closed(tmp_path):
    with pytest.raises(VisualDialogueContractError):
        build_cached_visual_context(
            session_id="fixture",
            iteration=0,
            description_original="texto",
            description_effective="text",
            history=[],
            ranking={**ranking(), "ground_truth": "candidate-01"},
            catalog=catalog(),
            inventory={"images": []},
            cache_root=tmp_path,
        )
    poisoned = ranking()
    poisoned["results"][0]["note"] = "H38"
    with pytest.raises(VisualDialogueContractError):
        select_diverse_candidates(poisoned)


def test_answer_interpretation_preserves_literal_and_uncertainty():
    unknown = interpret_free_answer(" No lo sé. ")
    unseen = interpret_free_answer("No puedo verlo desde aquí.")
    stop = interpret_free_answer("Quiero terminar el diálogo.")
    correction = interpret_free_answer("Me corrijo: era una torre roja.")
    assert unknown["kind"] == "unknown" and not unknown["negative_evidence_permitted"]
    assert unseen["kind"] == "unobservable" and unseen["blocks_equivalent_follow_up"]
    assert stop["kind"] == "stop"
    assert correction["kind"] == "correction"
    assert unknown["literal"] == "No lo sé."


def test_worker_request_is_one_call_offline_and_schema_valid(tmp_path):
    request = build_worker_request(context_fixture(tmp_path))
    assert len(request["images"]) <= 8
    assert request["generation"]["do_sample"] is False
    assert request["constraints"]["maximum_inferences"] == 1
    assert request["constraints"]["automatic_retries"] == 0
    root = Path(__file__).resolve().parents[4]
    schema = json.loads((root / "schemas/dialogue_visual_generative_worker_request_v1.schema.json").read_text())
    Draft202012Validator(schema).validate(request)


def test_validates_ask_grounding_and_rejects_repeated_or_leaking_question(tmp_path):
    context = context_fixture(tmp_path)
    candidates = [row["slot_id"] for row in context["candidates"][:2]]
    images = [row["image_id"] for row in context["images"][:2]]
    decision = {
        "schema_version": "1.0",
        "contract_version": "dialogue-visual-generative-decision-v1",
        "action": "ASK",
        "question": "¿Puedes ver una fachada con arcos? Si no lo sabes o no puedes comprobarlo, indícalo.",
        "intent_summary": "Distinguir fachadas visibles.",
        "candidate_contrast": [{"candidate_ids": candidates, "image_ids": images, "visual_claim": "Las fachadas visibles difieren.", "evidence_status": "visible"}],
        "expected_answer_type": "free_text",
        "abstention_reason": None,
    }
    assert validate_decision(decision, context)["action"] == "ASK"
    leaking = {**decision, "question": f"¿Estás en {context['candidates'][0]['candidate_id']}? Si no lo sabes, indícalo."}
    with pytest.raises(VisualDialogueContractError):
        validate_decision(leaking, context)
    repeated_context = {**context, "history": [{"question": decision["question"], "answer_literal": "No lo sé."}]}
    with pytest.raises(VisualDialogueContractError):
        validate_decision(decision, repeated_context)


def test_stop_is_strict_and_fail_closed():
    stop = fail_closed_stop("NO_CACHED_IMAGES")
    context = {"candidates": [], "images": [], "history": []}
    assert validate_decision(stop, context) == stop
    assert fail_closed_stop("not-valid")["abstention_reason"] == "OUTPUT_INVALID"
    assert questions_equivalent("¿Ves una torre alta?", "¿Puedes ver una torre alta?")


def test_new_offline_code_does_not_enter_hashed_runtime_trees():
    root = Path(__file__).resolve().parents[4]
    assert not (root / "src/tfg_phase0/dialogue_visual_generative_v1.py").exists()
    assert not (root / "backend/atlas_api/dialogue_visual_generative.py").exists()
    approval = json.loads((root / "config/freetext_application_approval_d098.json").read_text())
    assert approval["constraints"]["vlm_permitted"] is False


def test_worker_template_blocks_before_context_model_or_output(tmp_path):
    root = Path(__file__).resolve().parents[4]
    missing = tmp_path / "missing.json"
    result = subprocess.run(
        [
            sys.executable,
            str(root / "fases/05_experimentos/DialogueVPR/scripts/qwen3_vl_visual_question_worker.py"),
            "--profile",
            str(root / "fases/05_experimentos/DialogueVPR/config/dialogue_visual_generative_profile.template.json"),
            "--policy",
            str(root / "fases/05_experimentos/DialogueVPR/config/dialogue_visual_generative_offline_v1.json"),
            "--inventory",
            str(missing),
            "--cache-manifest",
            str(missing),
            "--context",
            str(missing),
            "--request",
            str(missing),
            "--authorized-root",
            str(tmp_path),
            "--model-root",
            str(tmp_path / "model"),
            "--output-root",
            str(tmp_path / "output"),
            "--validate-only",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout)["abstention_reason"] == "POLICY_BLOCKED"
    assert not (tmp_path / "output").exists()
