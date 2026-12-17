import ast
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUN = Path("/tmp/opencode/dq-pilot10-gpu-load-v1")
TELEMETRY = json.loads((RUN / "telemetry.json").read_text())
RELEASE = json.loads((RUN / "release.json").read_text())
FINAL = json.loads(Path("/tmp/opencode/dq-pilot10-gpu-load-final-manifest.json").read_text())
AUTH_PATH = ROOT / "config/dq_pilot10_gpu_load_authorization.json"
CONSUMED = json.loads((ROOT / "config/dq_pilot10_gpu_load_authorization.consumed.json").read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_authorization_telemetry_release_chain():
    assert sha256(AUTH_PATH) == CONSUMED["authorization_sha256_before_execution"] == FINAL["authorization_sha256"]
    assert sha256(RUN / "telemetry.json") == CONSUMED["telemetry_sha256"] == FINAL["telemetry_sha256"]
    assert sha256(RUN / "release.json") == CONSUMED["release_sha256"] == FINAL["release_sha256"]
    assert CONSUMED["authorization_consumed"] is True and CONSUMED["reusable"] is False


def test_model_loaded_entirely_on_single_gpu_in_bf16_sdpa():
    model = TELEMETRY["model"]
    assert TELEMETRY["status"] == "MODEL_LOADED_NO_GENERATION"
    assert model["class"] == "Qwen2_5_VLForConditionalGeneration"
    assert model["parameter_count"] == 8292166656
    assert model["parameter_devices"] == ["cuda:0"]
    assert model["parameter_dtypes"] == ["torch.bfloat16"]
    assert model["buffer_devices"] == ["cuda:0"]
    assert model["attention"] == "sdpa" and model["training"] is False


def test_exactly_one_load_zero_inferences_and_no_generation():
    execution = TELEMETRY["execution"]
    assert execution == {"downloads": 0, "generate_called": False, "images_processed": 0, "inferences": 0, "model_loads": 1, "network_used": False, "processor_loaded": False, "queries_processed": 0, "training": False}
    source = (ROOT / "fases/05_experimentos/DialogueVPR/scripts/dq_pilot9_gpu_load_worker.py").read_text()
    tree = ast.parse(source)
    attributes = [node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
    assert "generate" not in attributes and "forward" not in attributes


def test_resources_and_warnings_are_recorded():
    resources = TELEMETRY["resources"]
    assert 88_000 <= resources["load_ms"] <= 90_000
    assert resources["cuda_peak_allocated_bytes"] == 16584355840
    assert resources["cuda_peak_reserved_bytes"] == 16588472320
    assert resources["process_peak_rss_bytes"] == 17572184064
    assert resources["host_minimum_available_bytes"] == 63435976704
    assert resources["memory_monitor_samples"] > 0
    assert TELEMETRY["warnings"] == []


def test_release_freed_process_cuda_allocator():
    assert RELEASE["status"] == "RESOURCES_RELEASED"
    assert RELEASE["cuda_allocated_after_release_bytes"] == 0
    assert RELEASE["cuda_reserved_after_release_bytes"] == 0
    assert RELEASE["generate_called"] is False and RELEASE["inferences"] == 0
    output = subprocess.check_output(["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"], text=True)
    assert output.strip() == ""


def test_platform_and_scope_are_exact():
    platform = TELEMETRY["platform"]
    assert platform == {"compute_capability": [12, 1], "cuda_build": "13.0", "device_name": "NVIDIA GB10", "machine": "aarch64", "python": "3.12.3", "torch": "2.11.0+cu130", "transformers": "5.9.0"}
    assert FINAL["validation_scope"] == "load_and_release_only_no_forward_no_generation"
    assert FINAL["protected_resources"] == {"docker_modified": False, "containers_modified": False, "volumes_modified": False, "buildkit_modified": False, "checkpoint_modified": False, "h27_modified": False}


def test_consumption_is_terminal():
    assert CONSUMED["model_loads"] == 1 and CONSUMED["inferences"] == 0
    assert CONSUMED["generate_called"] is False
    assert CONSUMED["additional_gpu_use_authorized"] is False
