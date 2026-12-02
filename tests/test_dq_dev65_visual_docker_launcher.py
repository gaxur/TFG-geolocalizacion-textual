import hashlib
import importlib.util
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
LAUNCHER = PROJECT / "scripts/run_dq_dev65_visual_docker.py"


def module():
    spec = importlib.util.spec_from_file_location("dq65_launcher", LAUNCHER)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def test_command_is_f511_isolated_and_never_host_python(tmp_path):
    launch = module()
    for name in ("pilot", "images", "model", "run"):
        (tmp_path / name).mkdir()
    auth = tmp_path / "authorization.json"
    auth.write_text("{}")
    site = Path("/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages")
    command = launch.docker_command(mode="validate", pilot=tmp_path / "pilot", authorization=auth,
                                    images=tmp_path / "images", model=tmp_path / "model", xgrammar_site=site,
                                    run_root=tmp_path / "run")
    assert command[:3] == ["docker", "run", "--rm"]
    assert "crosstext2loc-gb10:f511" in command and "--network" in command and command[command.index("--network") + 1] == "none"
    assert "--read-only" in command and "--gpus" not in command
    assert all(not value.startswith("/home/dataai/Projects/.venv/bin/python") for value in command)
    mounts = [command[index + 1] for index, value in enumerate(command) if value == "-v"]
    assert sum(value.endswith(":rw") for value in mounts) == 1 and len(mounts) == 10
    assert all(value.endswith((":ro", ":rw")) for value in mounts)


def test_execute_differs_only_by_gpu_and_mode(tmp_path):
    launch = module()
    for name in ("pilot", "images", "model", "run"):
        (tmp_path / name).mkdir()
    auth = tmp_path / "authorization.json"
    auth.write_text("{}")
    site = Path("/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages")
    validate = launch.docker_command(mode="validate", pilot=tmp_path / "pilot", authorization=auth,
                                     images=tmp_path / "images", model=tmp_path / "model", xgrammar_site=site,
                                     run_root=tmp_path / "run")
    execute = launch.docker_command(mode="execute", pilot=tmp_path / "pilot", authorization=auth,
                                    images=tmp_path / "images", model=tmp_path / "model", xgrammar_site=site,
                                    run_root=tmp_path / "run")
    assert execute[3:5] == ["--gpus", "all"]
    assert ["execute" if value == "validate" else value for value in validate] == execute[:3] + execute[5:]


def test_frozen_worker_and_policy_hashes_unchanged():
    expected = {
        "research/dialoguevpr_qwen3_vl_visual_questions_v1.py": "34127846d8e08dc2bbd66c15af0ff8c79fa27065c272fb280baa5bf6589f02bd",
        "research/dialoguevpr_visual_evidence_v1.py": "789d54c2fe36e308e158d5de45a0991ec85cba65eba798a7ee2cfc32955e03a1",
        "research/dialoguevpr_visual_iterative_v1.py": "9cf41cd287a579375e56731a1c30484790dded2d7533c9c0537c6881eccaf986",
        "scripts/qwen3_vl_visual_question_worker_v1.py": "77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2",
    }
    assert {name: hashlib.sha256((PROJECT / name).read_bytes()).hexdigest() for name in expected} == expected


def test_old_authorization_cannot_satisfy_new_contract():
    old = json.loads(Path("/tmp/opencode/dq-dev64-h26-visual-authorization-v1/authorization.approved.json").read_text())
    assert old["contract_version"] != "dq-dev65-visual-pilot-authorization-v1"
    assert "launcher_sha256" not in old and old["output_root"] != "/tmp/opencode/dq-dev65-h26-visual-run-v1/worker"
