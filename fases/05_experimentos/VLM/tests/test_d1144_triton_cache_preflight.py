import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]


def test_d1144_policy_is_isolated_and_gpu_disabled():
    policy = json.loads((ROOT / "fases/05_experimentos/VLM/config/d1144_triton_cache_policy.json").read_text())
    assert policy["root_filesystem_read_only"] is True
    assert policy["network_mode"] == "none"
    assert policy["environment"]["TRITON_CACHE_DIR"] == "/run/d1144-triton/cache"
    assert policy["triton_mount"]["filesystem"] == "tmpfs"
    assert policy["triton_mount"]["read_write"] is True
    assert not any(policy["constraints"].values())


def test_d1144_preflight_never_imports_torch_or_loads_models():
    source = (ROOT / "fases/05_experimentos/VLM/scripts/preflight_d1144_triton_cache.py").read_text()
    assert "import torch" not in source
    assert "from_pretrained" not in source
    assert "nvidia" not in source.casefold()
    assert "os.fsync" in source
    assert 'Path("/root/.triton").exists()' in source
    assert 'triton_mount["filesystem"] != "tmpfs"' in source


def test_d1144_wrapper_fails_before_delegating_and_has_no_fallback():
    source = (ROOT / "scripts/run_d1144_xgrammar_quality_gpu_worker.py").read_text()
    delegate = source.index("runpy.run_path")
    assert source.index("TRITON_CACHE_DIR") < delegate
    assert source.index("XGrammar D114.4 incompatible") < delegate
    assert "lmfe" not in source.casefold()
    assert "import torch" not in source
    assert "os.fsync" in source
    assert 'triton_mount["filesystem"] != "tmpfs"' in source
    assert "cache_runtime_check_only" in source
    assert "torch_module.cuda.is_initialized()" in source


def test_d1144_request_is_pending_and_bounded():
    request = json.loads((ROOT / "fases/05_experimentos/VLM/config/d1144_quality_gpu_recovery.request.json").read_text())
    assert request["status"] == "pending_explicit_authorization"
    assert request["approved"] is False and request["gpu_authorized"] is False
    assert request["execution"]["maximum_model_loads"] == 1
    assert request["execution"]["maximum_inferences"] == 62
    assert request["execution"]["retries"] == 0
    assert request["sample"]["failed_d1143_errors_reusable_as_visual_predictions"] is False
    assert not any(request["constraints"].values())
