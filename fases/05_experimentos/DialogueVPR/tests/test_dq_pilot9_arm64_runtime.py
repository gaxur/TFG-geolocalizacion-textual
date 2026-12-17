import ast
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
VENV = Path("/tmp/opencode/venvs/dq-pilot-arm64-v1")
CPU = Path("/tmp/opencode/dq-pilot9-runtime-v1/cpu-preflight.json")
MODEL = Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce")
RUNTIME = json.loads((ROOT / "config/dq_pilot9_arm64_runtime.json").read_text())
AUTH = json.loads((ROOT / "config/dq_pilot9_gpu_load_authorization.request.json").read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_thin_venv_reuses_runtime_without_pip_or_package_copies():
    assert (VENV / "pyvenv.cfg").is_file()
    assert not (VENV / "bin/pip").exists()
    pth = VENV / "lib/python3.12/site-packages/dq_pilot_reuse_runtime.pth"
    assert pth.read_text().strip() == "/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages"
    assert RUNTIME["storage"]["packages_downloaded"] == RUNTIME["storage"]["packages_installed"] == 0
    assert RUNTIME["storage"]["torch_duplicated"] is False and RUNTIME["storage"]["checkpoint_duplicated"] is False


def test_runtime_versions_and_transformers_decision_are_explicit():
    assert RUNTIME["versions"]["torch"] == "2.11.0+cu130"
    assert RUNTIME["versions"]["transformers"] == "5.9.0"
    decision = RUNTIME["transformers_decision"]
    assert decision["official_release_pin"] == "4.55.2"
    assert decision["checkpoint_declared_version"] == "4.57.1"
    assert decision["selected_local_version"] == "5.9.0"
    assert decision["equivalence_to_official_release_claimed"] is False
    assert decision["gpu_weight_load_compatibility_proven"] is False


def test_cpu_preflight_validates_h27_processor_and_meta_model_without_weights():
    report = json.loads(CPU.read_text())
    assert report["status"] == "DQ_PILOT_ARM64_CPU_PREFLIGHT_PASS"
    assert report["runtime_sha256"] == sha256(ROOT / "config/dq_pilot9_arm64_runtime.json")
    assert report["checkpoint_manifest_sha256"] == sha256(MODEL / "atlas-checkpoint-manifest.json")
    assert report["h27"]["image_order"] == ["I1", "I2", "I3", "I4"]
    assert report["h27"]["input_tokens"] == 3967
    assert report["h27"]["pixel_values_shape"] == [14652, 1176]
    assert report["h27"]["image_grid_thw"] == [[1, 54, 74], [1, 54, 74], [1, 54, 74], [1, 36, 74]]
    assert report["meta_model"]["parameter_count"] == 8292166656
    assert report["meta_model"]["parameter_devices"] == ["meta"]
    assert report["execution"] == {"downloads": 0, "generate_called": False, "gpu_used": False, "inferences": 0, "network_used": False, "weights_loaded": False}


def test_chat_template_is_checkpoint_exact():
    report = json.loads(CPU.read_text())
    assert report["chat_template"]["tokenizer_matches_file"] is True
    assert report["chat_template"]["file_sha256"] == sha256(MODEL / "chat_template.jinja")
    assert report["chat_template"]["rendered_characters"] == 1397


def test_gpu_worker_has_no_generate_call_or_query_image_arguments():
    source_path = ROOT / "fases/05_experimentos/DialogueVPR/scripts/dq_pilot9_gpu_load_worker.py"
    tree = ast.parse(source_path.read_text())
    called_attributes = [node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
    assert "generate" not in called_attributes
    source = source_path.read_text()
    assert 'add_argument("--request"' not in source
    assert 'add_argument("--images"' not in source
    assert "AutoProcessor" not in source
    assert 'generate_called": False' in source


def test_gpu_request_is_pending_and_strictly_load_only():
    assert AUTH["approved"] is False and AUTH["gpu_authorized"] is False
    assert AUTH["runtime_sha256"] == sha256(ROOT / "config/dq_pilot9_arm64_runtime.json")
    assert AUTH["checkpoint_manifest_sha256"] == sha256(MODEL / "atlas-checkpoint-manifest.json")
    assert AUTH["cpu_preflight_sha256"] == sha256(CPU)
    assert AUTH["worker_sha256"] == sha256(ROOT / "fases/05_experimentos/DialogueVPR/scripts/dq_pilot9_gpu_load_worker.py")
    assert AUTH["model_loads"] == 1 and AUTH["inferences"] == 0
    assert all(AUTH[key] is False for key in ("generate_permitted", "queries_permitted", "images_permitted", "network_permitted", "downloads_permitted", "training_permitted"))


def test_worker_validate_only_finishes_without_gpu_or_outputs(tmp_path):
    env = dict(os.environ)
    env["CUDA_VISIBLE_DEVICES"] = ""
    output = tmp_path / "no-output"
    result = subprocess.run(
        [
            str(VENV / "bin/python"),
            str(ROOT / "fases/05_experimentos/DialogueVPR/scripts/dq_pilot9_gpu_load_worker.py"),
            "--runtime", str(ROOT / "config/dq_pilot9_arm64_runtime.json"),
            "--model-root", str(MODEL),
            "--authorization", str(ROOT / "config/dq_pilot9_gpu_load_authorization.request.json"),
            "--output-root", str(output),
            "--validate-only",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["status"] == "VALIDATION_PASS_NO_GPU"
    assert not output.exists()
