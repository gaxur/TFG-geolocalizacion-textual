import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError


ROOT = Path(__file__).resolve().parents[4]


def test_d1143_annotation_schema_and_request_are_fail_closed():
    schema = json.loads((ROOT / "schemas/mapillary_quality_human_annotation_d1143.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    commit_schema = json.loads((ROOT / "schemas/mapillary_quality_human_annotation_commit_d1143.schema.json").read_text())
    Draft202012Validator.check_schema(commit_schema)
    request = json.loads((ROOT / "config/d1143_quality_validation_gpu.request.json").read_text())
    assert request["approved"] is False
    assert request["gpu_authorized"] is False
    assert request["status"] == "blocked_pending_human_annotation_and_explicit_authorization"
    assert request["sample"]["reused_predictions"] == 12
    assert request["sample"]["maximum_physical_inferences"] == 62
    assert request["generation"] == {
        "engine": "xgrammar-0.2.1",
        "do_sample": False,
        "maximum_new_tokens": 96,
        "maximum_model_loads": 1,
        "maximum_calls_per_image": 1,
        "retries": 0,
    }
    assert not any(request["gates"].values())
    assert not any(request["constraints"].values())


def test_d1143_builder_contains_no_model_execution_or_network_client():
    source = (ROOT / "fases/05_experimentos/VLM/scripts/prepare_d1143_quality_validation.py").read_text()
    forbidden = ("from_pretrained", "torch", "requests", "httpx", "urllib", "docker")
    assert all(token not in source for token in forbidden)
    assert '"CACHE_ONLY_PENDING_HUMAN_ANNOTATION"' in source
    assert '"automatic_metrics_are_not_human_labels": True' in source


def test_d1143_annotation_validator_has_exact_fixture_gate():
    source = (ROOT / "fases/05_experimentos/VLM/scripts/validate_d1143_human_annotation.py").read_text()
    assert "set(actual) != set(expected_ids)" in source
    assert "annotation_commitment" in source
    assert all(token not in source for token in ("from_pretrained", "torch", "requests", "httpx"))


def _annotation(fixture):
    return {
        "schema_version": "1.0",
        "contract_version": "d1143-mapillary-quality-human-annotation-v2",
        "fixture_id": fixture["fixture_id"],
        "status": "submitted_pending_validation",
        "reviewer_pseudonym": "reviewer-test",
        "reviewed_at_utc": "2026-11-17T19:00:00Z",
        "blinding_attestation": {
            "new_image_model_outputs_seen": False,
            "new_image_prior_human_labels_seen": False,
            "external_geographic_context_seen": False,
            "scientific_parent_artifacts_seen_during_review": False,
        },
        "records": [
            {
                "blind_view_id": row["blind_view_id"],
                "technical_quality": "acceptable",
                "defects": [],
                "severity": "NONE",
                "observability": "FULL",
                "reason_es": None,
                "image_rendered": True,
                "review_status": "reviewed",
            }
            for row in fixture["views"]
        ],
    }


def test_d1143_schema_rejects_incoherent_human_labels():
    fixture = json.loads(Path("/tmp/opencode/d1143-mapillary-quality-validation-v1/blind-annotation/fixture.json").read_text())
    annotation = _annotation(fixture)
    annotation["records"][0].update(technical_quality="reject", severity="NONE", reason_es="defecto")
    schema = json.loads((ROOT / "schemas/mapillary_quality_human_annotation_d1143.schema.json").read_text())
    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(annotation)


def test_d1143_validator_creates_reproducible_commit(tmp_path):
    custodial = Path("/tmp/opencode/d1143-mapillary-quality-validation-v1")
    fixture = json.loads((custodial / "blind-annotation/fixture.json").read_text())
    annotation_path = tmp_path / "annotation.json"
    annotation_path.write_text(json.dumps(_annotation(fixture), sort_keys=True) + "\n")
    output = tmp_path / "commit"
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "fases/05_experimentos/VLM/scripts/validate_d1143_human_annotation.py"),
            "--custodial-root",
            str(custodial),
            "--annotation",
            str(annotation_path),
            "--output-root",
            str(output),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    commit = json.loads((output / "human-annotation-commit.json").read_text())
    assert commit["record_count"] == 24
    assert commit["contaminated"] is False
    assert commit["status"] == "committed_before_new_model_outputs"
    assert (output / "CHECKSUMS.sha256").is_file()


def test_d1143_delivery_script_avoids_reserved_and_implicit_dom_globals():
    source = (ROOT / "fases/05_experimentos/VLM/scripts/prepare_d1143_annotation_delivery.py").read_text()
    assert "export.onclick" not in source
    assert "cards.innerHTML" not in source
    assert "status.textContent" not in source
    assert "who.value" not in source
    assert "submitButton.addEventListener" in source


def test_d1143_gpu_worker_is_bounded_and_preserves_d114_contract():
    worker = (ROOT / "scripts/run_d1143_quality_gpu_worker.py").read_text()
    wrapper = (ROOT / "scripts/run_d1143_xgrammar_quality_gpu_worker.py").read_text()
    assert '"maximum_inferences": 62' in worker
    assert '"retries": 0' in worker
    assert 'fixture["view_count"] != 62' in worker
    assert "quality_observation_prompt" in worker
    assert "process_quality_generation" in worker
    assert "max_new_tokens=96" in worker
    assert '"human_labels_used": False' in worker
    assert 'lineage_keys = {"sample_manifest_sha256", "human_commit_sha256", "d1142_run_sha256", "d1142_commit_sha256"}' in worker
    assert "xgrammar_completed" in wrapper and "985" in wrapper
    assert all(token not in worker for token in ("requests", "httpx", "urllib"))
