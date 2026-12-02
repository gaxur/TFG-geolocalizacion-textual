import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path("/tmp/opencode/dq-dev672-h37-mapillary-2048-v1")
VISUAL = Path("/tmp/opencode/dq-dev672-h37-visual-input-v1")
PILOT = Path("/tmp/opencode/dq-dev672-h37-direct-v3-pilot-v1")
LOW_CACHE = Path("/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/data/cache/mapillary/images")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_authorization_is_exact_and_cache_has_two_verified_assets():
    authorization = json.loads((ROOT / "config/dq_dev672_mapillary_2048_authorization.json").read_text())
    manifest = json.loads((CACHE / "manifest.json").read_text())
    assert authorization["image_ids"] == ["164032475645528", "1103156960095151"]
    assert authorization["requested_field"] == "thumb_2048_url"
    assert authorization["maximum_downloads"] == 2
    assert authorization["constraints"]["automatic_retries"] == 0
    assert authorization["constraints"]["alternative_endpoints_permitted"] is False
    assert len(manifest["records"]) == 2 and manifest["automatic_retries"] == 0
    assert manifest["authorization_sha256"] == sha256(ROOT / "config/dq_dev672_mapillary_2048_authorization.json")
    assert "fbcdn" not in (CACHE / "manifest.json").read_text().casefold()
    for record in manifest["records"]:
        path = CACHE / record["logical_path"]
        assert sha256(path) == record["sha256"]
        assert record["downloaded_resolution"] == [2048, 1024]
        assert record["source_resolution_reported"] == [5660, 2830]
        with Image.open(path) as image:
            image.verify()


def test_historical_1024_assets_remain_unchanged():
    assert sha256(LOW_CACHE / "164032475645528.jpg") == "f4b126b126b9bf14d37862bc9c93726b12f67154ec459798881364c92b001862"
    assert sha256(LOW_CACHE / "1103156960095151.jpg") == "8f68c78817a4074ce52ed006a3fedaf662812c17095d12c6fd7a8c577821eae7"


def test_highres_derivatives_and_atlases_are_integral_and_traced():
    manifest = json.loads((VISUAL / "manifest.json").read_text())
    package = json.loads((VISUAL / "blind/package.json").read_text())
    assert manifest["derived_perspectives"] == 8 and manifest["derived_atlases"] == 2
    assert manifest["gpu_used"] is False and manifest["models_used"] is False
    perspectives = [row for row in package["records"] if row["role"] == "rectilinear_perspective"]
    atlases = [row for row in package["records"] if row["role"] == "rectilinear_atlas_4"]
    assert len(perspectives) == 8 and len(atlases) == 2
    for record in package["records"]:
        path = VISUAL / "blind" / record["logical_path"]
        assert sha256(path) == record["sha256"]
    assert all(row["resolution"] == [2048, 2048] for row in perspectives)
    assert all(row["parameters"]["yaw_deg"] in [0.0, 90.0, 180.0, 270.0] for row in perspectives)
    assert all(row["parameters"]["horizontal_fov_deg"] == 90.0 for row in perspectives)
    assert all(row["resolution"] == [4096, 4096] for row in atlases)


def test_blind_comparison_has_both_resolutions_without_private_ids():
    package_text = (VISUAL / "blind/package.json").read_text()
    package = json.loads(package_text)
    assert package["automatic_quality_preference"] is False
    assert len(package["groups"]) == 2
    assert all(len(group["pairs"]) == 5 for group in package["groups"])
    assert "164032475645528" not in package_text and "1103156960095151" not in package_text
    assert all(term not in package_text.casefold() for term in ("latitude", "longitude", '"rank"', '"score"'))
    assert (VISUAL / "blind/quality-review.html").is_file()
    assert json.loads((VISUAL / "blind/review.template.json").read_text())["automatic_promotion"] is False


def test_direct_v3_pilot_is_highres_hash_bound_and_gpu_blocked():
    manifest = json.loads((PILOT / "manifest.json").read_text())
    request = json.loads((PILOT / "request.json").read_text())
    context = json.loads((PILOT / "host-validation-context.json").read_text())
    authorization = json.loads((PILOT / "authorization.request.json").read_text())
    assert request["configuration"] == "ATLAS_4_HIGHRES" and len(request["images"]) == 2
    assert request["constraints"]["description_sent_to_model"] is False
    assert request["constraints"]["history_sent_to_model"] is False
    assert context["sent_to_visual_model"] is False and context["rankings_used"] is False
    assert context["description_original"] not in request["prompt"]
    assert manifest["budget"] == {"maximum_model_loads": 1, "maximum_multimodal_inferences": 1, "input_atlases": 2, "maximum_new_tokens": 512, "automatic_retries": 0, "fallbacks": 0, "batching": False}
    assert manifest["effective_budget"] == {"model_loads": 0, "multimodal_inferences": 0}
    assert authorization["approved"] is False and authorization["gpu_authorized"] is False
    assert authorization["constraints"]["human_answers_permitted"] is False
    assert authorization["constraints"]["ct2l_e1_permitted"] is False
    for row in request["images"]:
        assert sha256(PILOT / row["logical_path"]) == row["sha256"]


def test_worker_validate_only_compiles_xgrammar_without_gpu(tmp_path):
    env = dict(os.environ)
    env["CUDA_VISIBLE_DEVICES"] = ""
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/qwen3_vl_direct_v3_worker.py"),
            "--campaign-root", str(PILOT),
            "--authorization", str(PILOT / "authorization.request.json"),
            "--model-root", "/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8",
            "--output-root", str(tmp_path / "must-not-exist"),
            "--validate-only",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["status"] == "VALIDATION_PASS_NO_GPU"
    assert not (tmp_path / "must-not-exist").exists()


def test_worker_refuses_pending_gpu_authorization(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/qwen3_vl_direct_v3_worker.py"),
            "--campaign-root", str(PILOT),
            "--authorization", str(PILOT / "authorization.request.json"),
            "--model-root", "/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8",
            "--output-root", str(tmp_path / "must-not-exist"),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0 and "no autorizada" in result.stderr
    assert not (tmp_path / "must-not-exist").exists()
