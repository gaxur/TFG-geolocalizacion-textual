import hashlib
import importlib.util
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
LAUNCHER = PROJECT / "scripts/run_dq_dev66_visual_docker.py"


def module():
    spec = importlib.util.spec_from_file_location("dq66_launcher", LAUNCHER)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def command(tmp_path, mode="validate"):
    launch = module()
    for name in ("pilot", "images", "model", "run"):
        (tmp_path / name).mkdir()
    auth = tmp_path / "authorization.json"
    auth.write_text("{}")
    site = Path("/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages")
    return launch.docker_command(mode=mode, pilot=tmp_path / "pilot", authorization=auth,
                                 images=tmp_path / "images", model=tmp_path / "model",
                                 xgrammar_site=site, run_root=tmp_path / "run")


def test_cache_is_private_exec_tmpfs_while_general_tmp_stays_noexec(tmp_path):
    values = command(tmp_path)
    tmpfs = [values[index + 1] for index, value in enumerate(values) if value == "--tmpfs"]
    assert "/tmp:rw,noexec,nosuid,nodev,size=4g" in tmpfs
    assert "/run/dq66-triton:rw,exec,nosuid,nodev,size=256m" in tmpfs
    assert "TRITON_CACHE_DIR=/run/dq66-triton/cache" in values
    assert "--network" in values and values[values.index("--network") + 1] == "none"
    assert "--read-only" in values and values[values.index("--cap-drop") + 1] == "ALL"
    assert "--privileged" not in values and "apparmor=unconfined" not in " ".join(values)


def test_inputs_are_read_only_and_only_output_is_host_writable(tmp_path):
    values = command(tmp_path)
    mounts = [values[index + 1] for index, value in enumerate(values) if value == "-v"]
    assert len(mounts) == 10 and sum(value.endswith(":rw") for value in mounts) == 1
    assert all(value.endswith((":ro", ":rw")) for value in mounts)
    assert not any("triton" in value.casefold() and value.endswith(":rw") for value in mounts)


def test_validate_has_no_gpu_and_execute_only_adds_gpu(tmp_path):
    validate = command(tmp_path, "validate")
    execute_root = tmp_path / "second"
    execute_root.mkdir()
    launch = module()
    site = Path("/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages")
    execute = launch.docker_command(mode="execute", pilot=tmp_path / "pilot", authorization=tmp_path / "authorization.json",
                                    images=tmp_path / "images", model=tmp_path / "model", xgrammar_site=site, run_root=execute_root)
    assert "--gpus" not in validate and execute[3:5] == ["--gpus", "all"]
    assert all(not value.startswith("/home/dataai/Projects/.venv/bin/python") for value in execute)


def test_container_checks_exec_mount_and_shared_object_before_worker():
    source = (PROJECT / "scripts/run_dq_dev66_visual_container.py").read_text()
    delegate = source.index("runpy.run_path")
    assert source.index("shared_object_probe") < delegate
    assert source.index('"noexec" in triton_options') < delegate
    assert source.index('"noexec" not in tmp_options') < delegate
    assert "ctypes.CDLL" in source and "TRITON_CACHE_DIR" in source


def test_launcher_prepares_dedicated_output_for_capability_dropped_container():
    source = LAUNCHER.read_text()
    assert "--cap-drop" in source and "args.run_root.chmod(0o777)" in source
    assert source.index("args.run_root.chmod(0o777)") < source.index("subprocess.Popen")


def test_frozen_scientific_inputs_remain_unchanged():
    expected = {
        "research/dialoguevpr_qwen3_vl_visual_questions_v1.py": "34127846d8e08dc2bbd66c15af0ff8c79fa27065c272fb280baa5bf6589f02bd",
        "research/dialoguevpr_visual_evidence_v1.py": "789d54c2fe36e308e158d5de45a0991ec85cba65eba798a7ee2cfc32955e03a1",
        "research/dialoguevpr_visual_iterative_v1.py": "9cf41cd287a579375e56731a1c30484790dded2d7533c9c0537c6881eccaf986",
        "scripts/qwen3_vl_visual_question_worker_v1.py": "77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2",
    }
    assert {name: hashlib.sha256((PROJECT / name).read_bytes()).hexdigest() for name in expected} == expected


def test_consumed_dq65_authorization_is_rejected_by_new_contract():
    old_path = Path("/tmp/opencode/dq-dev65-h26-visual-authorization-v1/authorization.approved.json")
    old = json.loads(old_path.read_text())
    launch = module()
    assert hashlib.sha256(old_path.read_bytes()).hexdigest() in launch.CONSUMED
    assert old["contract_version"] != "dq-dev66-visual-pilot-authorization-v1"
