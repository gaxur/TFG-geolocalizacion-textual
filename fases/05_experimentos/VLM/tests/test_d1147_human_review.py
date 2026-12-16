import json
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[4]
DELIVERY = Path("/tmp/opencode/d1147-human-review-delivery-v1")
CUSTODIAL = Path("/tmp/opencode/d1147-human-review-custodial-v1")


def test_d1147_schemas_and_delivery_are_blind():
    submission_schema = json.loads((ROOT / "schemas/d1147_visual_diagnostic_submission.schema.json").read_text())
    final_schema = json.loads((ROOT / "schemas/d1146_visual_diagnostic_review.schema.json").read_text())
    Draft202012Validator.check_schema(submission_schema)
    Draft202012Validator.check_schema(final_schema)
    assert len(list((DELIVERY / "media").glob("*.jpg"))) == 26
    assert not (DELIVERY / "ledger.json").exists()
    html = (DELIVERY / "annotate.html").read_text()
    for forbidden in ('"image_sha256"', '"human_label"', '"model_defects"', ">PASS<", ">FAIL<", ">ABSTAIN<", '"candidate_id"', '"latitude"', '"longitude"'):
        assert forbidden not in html


def test_d1147_custodial_validator_with_synthetic_mechanics(tmp_path):
    ledger = json.loads((CUSTODIAL / "ledger.json").read_text())
    submission = {
        "schema_version": "1.0",
        "contract_version": "d1147-visual-diagnostic-submission-v1",
        "fixture_id": ledger["fixture_id"],
        "status": "submitted_pending_custodial_validation",
        "reviewer_pseudonym": "synthetic-mechanics-only",
        "reviewed_at_utc": "2026-11-17T21:00:00Z",
        "blinding_attestation": {"per_image_model_outputs_seen": False, "per_image_prior_human_labels_seen": False, "per_image_scientific_results_seen": False, "candidate_or_geographic_context_seen": False},
        "records": [
            {"review_id": row["review_id"], "normal_panorama_distortion": "uncertain", "stitching_error": "uncertain", "compression_artifact": "uncertain", "blur": "uncertain", "local_overexposure": "uncertain", "global_overexposure": "uncertain", "occlusion": "uncertain", "scene_interpretability": "uncertain", "diagnostic_conclusion": "uncertain", "evidence_es": "Dato sintético exclusivo para probar schema y exportación", "image_rendered": True, "review_status": "reviewed"}
            for row in ledger["records"]
        ],
    }
    submission_path, output_path = tmp_path / "submission.json", tmp_path / "validated.json"
    submission_path.write_text(json.dumps(submission) + "\n")
    subprocess.run([sys.executable, '-m', 'fases.05_experimentos.VLM.scripts.validate_d1147_human_review', "--submission", str(submission_path), "--ledger", str(CUSTODIAL / "ledger.json"), "--delivery-root", str(DELIVERY), "--output", str(output_path)], check=True, capture_output=True, text=True)
    validated = json.loads(output_path.read_text())
    assert len(validated["records"]) == 26
    assert {row["image_sha256"] for row in validated["records"]} == {row["image_sha256"] for row in ledger["records"]}
    assert all("review_id" not in row for row in validated["records"])
