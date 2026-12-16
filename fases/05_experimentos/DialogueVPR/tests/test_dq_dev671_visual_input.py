import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from research.dialoguevpr_visual_direct_v3 import DirectV3Error, build_request, review_schema, schema, validate
from importlib import import_module

dialoguevpr_visual_input_v3 = import_module("fases.05_experimentos.DialogueVPR.research.dialoguevpr_visual_input_v3")
VisualInputError = dialoguevpr_visual_input_v3.VisualInputError
select_views = dialoguevpr_visual_input_v3.select_views

ROOT = Path(__file__).resolve().parents[4]
ART = Path("/tmp/opencode/dq-dev671-h37-visual-input-v1")


def groups():
    return {
        "A": [{"image_alias": "A-PANO", "role": "panorama", "yaw_deg": None}],
        "B": [{"image_alias": "B-PANO", "role": "panorama", "yaw_deg": None}],
    }


def terminal(action):
    return {
        "action": action,
        "reason": "GROUNDING_UNVERIFIABLE",
        "evidence_A": "",
        "evidence_B": "",
        "visual_difference": "",
        "alternative_A": "",
        "alternative_B": "",
        "neutral_answer": "NONE",
        "public_question": "",
    }


def ask():
    return {
        "action": "ASK",
        "reason": "NONE",
        "evidence_A": "Una intersección de varios corredores organiza el espacio urbano",
        "evidence_B": "Un corredor lineal continuo organiza el espacio urbano",
        "visual_difference": "Convergencia de varios corredores frente a continuidad lineal",
        "alternative_A": "Convergen varios corredores",
        "alternative_B": "Continúa un solo corredor",
        "neutral_answer": "No puedo determinarlo",
        "public_question": "¿Convergen varios corredores o continúa un solo corredor?",
    }


def test_contract_fixtures_ask_stop_abstain():
    request = build_request(image_groups=groups(), configuration="PANO")
    result = validate(ask(), request=request, description_original="Veo edificios")
    assert result["semantic_coherence_automatically_approved"] is False
    assert result["perceptual_review_required"] is True
    assert validate(terminal("STOP"), request=request, description_original="")["action"] == "STOP"
    assert validate(terminal("ABSTAIN"), request=request, description_original="")["action"] == "ABSTAIN"
    Draft202012Validator.check_schema(schema())
    Draft202012Validator.check_schema(review_schema())


def test_contract_rejects_temporary_absence_and_incomplete_json():
    request = build_request(image_groups=groups(), configuration="PANO")
    payload = ask()
    payload["evidence_A"] = "Una persona está delante"
    with pytest.raises(DirectV3Error) as error:
        validate(payload, request=request, description_original="")
    assert "grounding:evidence_A_temporary" in error.value.reasons
    payload = ask()
    payload["evidence_B"] = "No hay cruce"
    with pytest.raises(DirectV3Error):
        validate(payload, request=request, description_original="")
    incomplete = ask()
    incomplete.pop("public_question")
    with pytest.raises(DirectV3Error) as error:
        validate(incomplete, request=request, description_original="")
    assert error.value.reasons[0].startswith("schema:")


def test_selection_is_symmetric_ordered_and_fail_closed():
    package = json.loads((ART / "blind/package.json").read_text())
    multi = select_views(package["records"], "MULTI_4")
    assert [row["yaw_deg"] for row in multi["A"]] == [0, 90, 180, 270]
    assert len(multi["A"]) == len(multi["B"]) == 4
    contaminated = [dict(row) for row in package["records"]]
    contaminated[0]["rank"] = 1
    with pytest.raises(VisualInputError):
        select_views(contaminated, "PANO")


def test_materialized_integrity_traceability_and_no_gt_or_ranking():
    manifest = json.loads((ART / "manifest.json").read_text())
    package = json.loads((ART / "blind/package.json").read_text())
    experiment = json.loads((ART / "experiment.json").read_text())
    review = json.loads((ART / "blind/review.template.json").read_text())
    assert manifest["gpu_used"] is False and manifest["models_used"] is False
    assert experiment["first_pilot"] == ["PANO", "ATLAS_4"]
    assert experiment["inferences_first_pilot"] == 2
    assert review["automatic_promotion"] is False
    assert set(review["comparisons"]) == {"PANO", "ATLAS_4"}
    for record in package["records"]:
        path = ART / "blind" / record["logical_path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]
        assert record["candidate_group"] in {"A", "B"}
    assert package["ground_truth_used"] is False and package["rankings_used"] is False
    blind_text = (ART / "blind/package.json").read_text().casefold()
    assert all(term not in blind_text for term in ("latitude", "longitude", '"rank"', '"score"', "mapillary", "164032475645528", "1103156960095151"))


def test_2048_acquirer_refuses_pending_authorization_without_network(tmp_path):
    env = dict(os.environ)
    env.pop("MAPILLARY_ACCESS_TOKEN", None)
    env["https_proxy"] = "http://127.0.0.1:9"
    result = subprocess.run(
        [
            sys.executable,
            '-m', 'fases.05_experimentos.DialogueVPR.scripts.acquire_dq_dev671_mapillary_2048',
            "--authorization",
            str(ROOT / "config/dq_dev671_mapillary_2048_authorization.request.json"),
            "--output-root",
            str(tmp_path / "out"),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "no se abrió red" in result.stderr
    assert not (tmp_path / "out").exists()


def test_historical_variants_are_unchanged():
    assert hashlib.sha256((ROOT / "research/dialoguevpr_visual_direct_v2.py").read_bytes()).hexdigest() == "e497605088c96ab1a2d8da598ecb5ac969285e307df0ec6512172f1f24d58114"
    assert hashlib.sha256((ROOT / "fases/05_experimentos/DialogueVPR/research/dialoguevpr_visual_v9d_r4.py").read_bytes()).hexdigest() == "6b86c9f3f46633769e5b6663023f1cc79c8ef9bf597e35fee8da28f39e074bc0"
