import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ENV = load("dq_dev622_environment", "scripts/dq_dev622_environment.py")
RUNNER = load("run_dq_dev622_visual_campaign", "scripts/run_dq_dev622_visual_campaign.py")


@pytest.mark.parametrize("key,bad", [("HOME", "/tmp/dq621-home"), ("HF_HOME", "/tmp/dq621-huggingface"), ("TORCHINDUCTOR_CACHE_DIR", "/tmp/dq621-torchinductor")])
def test_wrong_frozen_environment_rejected(key, bad):
    observed = ENV.effective_environment()
    observed[key] = bad
    with pytest.raises(ValueError, match="entorno efectivo"):
        ENV.validate_effective_environment(observed)


def test_complete_frozen_environment_passes():
    expected = ENV.effective_environment()
    assert ENV.validate_effective_environment(expected) == expected
    assert expected["HOME"] == "/tmp/dq66-home"
    assert expected["TRITON_CACHE_DIR"] == "/run/dq66-triton/cache"


def test_launcher_and_worker_share_policy_not_literal_environment(tmp_path):
    command = RUNNER.docker_command(mode="validate", campaign_root=tmp_path, pilot=tmp_path, authorization=tmp_path / "auth", images=tmp_path, model=tmp_path, xgrammar_site=tmp_path, run_root=tmp_path, cohort_root=tmp_path)
    for key, value in ENV.effective_environment().items():
        assert f"{key}={value}" in command
    source = (ROOT / "scripts/run_dq_dev622_visual_campaign.py").read_text()
    assert "/tmp/dq66-home" not in source and "environment_arguments()" in source


def test_launcher_worker_divergence_rejected():
    worker_environment = ENV.effective_environment()
    launcher_environment = {**worker_environment, "HOME": "/tmp/divergent"}
    with pytest.raises(ValueError, match="entorno efectivo"):
        ENV.validate_effective_environment(launcher_environment)


def test_wrong_runner_and_protocol_identity_rejected(tmp_path, monkeypatch):
    campaign = tmp_path / "campaign"
    cohort = tmp_path / "cohort"
    for path in (campaign, cohort, tmp_path / "pilot", tmp_path / "images", tmp_path / "model", tmp_path / "site"):
        path.mkdir()
    for name in ("xgrammar", "xgrammar-0.2.1.dist-info", "tvm_ffi", "apache_tvm_ffi-0.1.9.dist-info"):
        (tmp_path / "site" / name).mkdir()
    (campaign / "manifest.json").write_text(json.dumps({"runner_sha256": "wrong"}))
    for name in ("visual-protocol.json", "cohort.json", "rankings-manifest.json"):
        (cohort / name).write_text("{}")
    auth = tmp_path / "auth.json"
    auth.write_text(json.dumps({"status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False}))
    monkeypatch.setattr(RUNNER.subprocess, "run", lambda *args, **kwargs: type("R", (), {"stdout": RUNNER.IMAGE_ID})())
    with pytest.raises(ValueError, match="identidad del runner"):
        RUNNER.validate_host(mode="validate", campaign_root=campaign, pilot=tmp_path / "pilot", authorization=auth, images=tmp_path / "images", model=tmp_path / "model", xgrammar_site=tmp_path / "site", run_root=tmp_path / "new", cohort_root=cohort)


def test_preexisting_output_rejected_before_authorization(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    with pytest.raises(ValueError, match="output"):
        RUNNER.validate_host(mode="validate", campaign_root=tmp_path, pilot=tmp_path, authorization=tmp_path / "missing", images=tmp_path, model=tmp_path, xgrammar_site=tmp_path, run_root=run, cohort_root=tmp_path)


def test_consumed_and_missing_authorization_rejected():
    with pytest.raises(ValueError, match="histórica o consumida"):
        RUNNER.validate_authorization({"status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False, "authorization_consumed": True}, mode="validate")
    with pytest.raises(ValueError, match="ausente"):
        RUNNER.validate_authorization(None, mode="validate")


def test_validate_command_never_requests_gpu_and_execute_would():
    root = Path("/tmp/placeholder")
    validate = RUNNER.docker_command(mode="validate", campaign_root=root, pilot=root, authorization=root, images=root, model=root, xgrammar_site=root, run_root=root, cohort_root=root)
    execute = RUNNER.docker_command(mode="execute", campaign_root=root, pilot=root, authorization=root, images=root, model=root, xgrammar_site=root, run_root=root, cohort_root=root)
    assert "--gpus" not in validate
    assert execute[3:5] == ["--gpus", "all"]
    assert "/workspace/integrated/scripts/run_dq_dev622_visual_container.py" in validate


def test_pending_request_cannot_enter_execute():
    with pytest.raises(ValueError, match="incompatible"):
        RUNNER.validate_authorization({"status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False}, mode="execute")
