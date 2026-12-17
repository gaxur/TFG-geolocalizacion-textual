from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

from scripts import pgx_mount_worker as mount


ROOT = Path(__file__).resolve().parents[4]
ISOLATION = ROOT / "research/dq_pilot56_isolation.py"


@pytest.fixture
def view(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    (inputs / "worker.py").write_text("raise RuntimeError('No model worker may run during probe')\n")
    (inputs / "gate").write_text("{}")
    (tmp_path / "mount-root").mkdir()
    (tmp_path / "execution").mkdir()
    private = tmp_path / "private.txt"
    private.write_text("test data excluded from the mount\n")
    return {
        "contract": mount.CONTRACT, "operation_sha256": "0"*64,
        "root": str(tmp_path / "mount-root"), "output": str(tmp_path / "execution"),
        "bindings": [{"source": str(inputs), "target": "/fixture", "type": "tree"},
                     {"source": "/usr/bin/python3.12", "target": "/fixture-python", "type": "file"}],
        "python": "/fixture-python", "entry": "/fixture/worker.py", "gate": "/fixture/gate",
        "arguments": [], "devices": [], "isolation": str(ISOLATION),
        "entry_sha256": sha256((inputs / "worker.py").read_bytes()).hexdigest(),
        "bootstrap_sha256": sha256(Path(mount.__file__).read_bytes()).hexdigest(),
        "isolation_sha256": sha256(ISOLATION.read_bytes()).hexdigest() if ISOLATION.exists() else "0"*64,
        "negative_paths": [str(private), "/home/dataai/.codex", "/proc/1/root"],
    }


@pytest.mark.parametrize("target", ["/usr", "/usr/local/bin", "/run", "/srv/atlas-tfg",
                                   "/srv/atlas-tfg/atlas-custody", "/fixture/another"])
def test_blocks_protected_or_overlapping_target(view, target):
    view["bindings"].append({"source": view["bindings"][1]["source"], "target": target, "type": "file"})
    with pytest.raises(ValueError):
        mount.validate(view)


def test_refuses_modified_mount(view, tmp_path):
    manifest = tmp_path / "mount.json"
    manifest.write_text(json.dumps(view))
    with pytest.raises(ValueError, match="Huella"):
        mount.load_plan(manifest, "9"*64)


@pytest.mark.parametrize("extra", [None, "comm", "oom_score_adj", "task/oom_score_adj"])
def test_thread_probe_checks_sibling_and_process_controls(monkeypatch, extra):
    seen = []

    def available(path):
        relative = path.relative_to("/proc/self")
        if len(relative.parts) > 1:
            assert relative.parts[0] == "task" and relative.parts[1].isdigit()
            relative = Path("task") / path.name
        seen.append(str(relative))
        return str(relative) in ("task/comm", extra)

    monkeypatch.setattr(mount, "can_open_for_write", available)
    assert mount.thread_access_probe() == {
        "own_thread_name_available": True, "proc_write_controls_denied": extra is None,
    }
    assert sorted(seen) == ["comm", "oom_score_adj", "task/comm", "task/oom_score_adj"]


def test_open_probe_never_creates_truncates_or_follows_links(tmp_path):
    control = tmp_path / "existing"
    with pytest.raises(FileNotFoundError):
        mount.can_open_for_write(control)
    control.write_bytes(b"intacto")
    assert mount.can_open_for_write(control)
    assert control.read_bytes() == b"intacto"
    link = tmp_path / "link"
    link.symlink_to(control)
    with pytest.raises(ValueError):
        mount.can_open_for_write(link)


def test_cuda_profile_is_compilable_and_shared_with_launcher():
    from src.tfg_phase0.pgx_host_launch_policy import CUDA_PROFILE

    assert mount.CUDA_PROFILE == CUDA_PROFILE
    policy = ROOT / "config/pgx_custody" / (CUDA_PROFILE + ".apparmor")
    assert f"profile {CUDA_PROFILE} {{" in policy.read_text()
    if shutil.which("apparmor_parser"):
        subprocess.run(["apparmor_parser", "-QKT", str(policy)], check=True, timeout=10)


@pytest.mark.parametrize("label", ["unconfined", "rootlesskit (enforce)", "atlas-tfg-cuda-v1 (complain)"])
def test_task_mount_never_opens_without_enforcement(tmp_path, monkeypatch, label):
    seen = []
    monkeypatch.setattr(mount, "bind", lambda *args, **kw: seen.append(kw.get("write", False)))
    monkeypatch.setattr(Path, "read_text", lambda self: label)
    with pytest.raises(ValueError, match="perfil obligatorio"):
        mount.process_view(tmp_path, cuda=True)
    assert seen == [False]


@pytest.mark.parametrize("devices,confined", [(False, False), (True, False), (True, True)])
def test_mount_keeps_pid_and_denies_actual_file(view, tmp_path, devices, confined):
    if os.environ.get("ATLAS_PGX_REAL_MOUNT_TEST") != "1":
        pytest.skip("Sonda optativa de namespace real en PGX")
    if confined and os.environ.get("ATLAS_PGX_CUDA_PROFILE_TEST") != "1":
        pytest.skip("Requiere el perfil de AppArmor instalado por el administrador")
    if devices:
        assert all(Path(name).exists() for name in mount.DEVICES)
        view["devices"] = sorted(mount.DEVICES)
    manifest = tmp_path / "mount.json"
    manifest.write_text(json.dumps(view, sort_keys=True))
    fingerprint = sha256(manifest.read_bytes()).hexdigest()
    profile = mount.CUDA_PROFILE if confined else "rootlesskit"
    argv = ["/usr/bin/aa-exec", "-p", profile, "--", "/usr/bin/unshare", "--user", "--map-root-user",
            "--mount", "--net", "--ipc", "/usr/bin/python3", "-IB", str(mount.__file__),
            str(manifest), fingerprint, *[os.readlink("/proc/self/ns/" + ns) for ns in ("mnt", "user", "net", "ipc")],
            "--dq56-device-probe" if devices else "--dq56-probe"]
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
        try:
            stdout, stderr = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise
        assert process.returncode == 0, stderr
        proof = json.loads(stdout)
        assert proof["pid"] == process.pid
        assert proof["mount_ns"] != os.readlink("/proc/self/ns/mnt")
        assert proof["mount_sha256"] == fingerprint
        assert proof["capabilities"] == 0
        assert proof["dq56_socket_guards"] is True
        assert proof["cuda_nodes"] == view["devices"]
        if devices:
            assert proof["own_thread_name_available"] is confined
            assert proof["cuda_thread_profile"] == (profile if confined else None)
            assert proof["proc_write_controls_denied"] is True
        else:
            assert "own_thread_name_available" not in proof
            assert "proc_write_controls_denied" not in proof
        assert proof["uid_map"] == [[0, os.getuid(), 1]]
        assert json.loads((Path(view["output"]) / "mount-probe.json").read_bytes()) == proof
    assert (tmp_path / "private.txt").is_file()
    assert not list(Path(view["root"]).iterdir())


def test_cuda_stdio_refuses_unrelated_or_shared_logs(tmp_path, monkeypatch):
    folder = tmp_path / "dq56-control"
    folder.mkdir()
    plan = {"root": str(tmp_path / "mount-root"), "gate": str(folder / "armed")}
    log = folder / "worker.log"
    log.touch(mode=0o600)
    monkeypatch.setattr(mount.os, "dup2", lambda *_: None)
    with monkeypatch.context() as patch:
        patch.setattr(mount.os, "readlink", lambda _: str(tmp_path / "other.log"))
        with pytest.raises(ValueError, match="ajeno"):
            mount.cuda_stdio(plan)
    other = tmp_path / "other.log"
    other.hardlink_to(log)
    with pytest.raises(ValueError, match="privado"):
        mount.redirect_stdio(Path("/dev/null"), log)
    other.unlink()
    log.chmod(0o644)
    with pytest.raises(ValueError, match="privado"):
        mount.redirect_stdio(Path("/dev/null"), log)


def test_driver_probe_rejects_altered_identifiers_before_assembly():
    from importlib import import_module
    probe = import_module("fases.04_integracion_ia.Infraestructura.scripts.run_pgx_cuda_driver_probe")
    from src.tfg_phase0.pgx_supervisor_dispatch import Denied

    with pytest.raises(Denied, match="Alcance"):
        probe.proposal({"operation_id": "../otra-unidad", "session_id": "test"}, [], "")
