from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

import pytest

from scripts import pgx_mount_worker as mount


ROOT = Path(__file__).resolve().parents[1]
ISOLATION = ROOT / ".runtime/mvp-general-development/native-ct2l-text-dq-q3-exact-repeat-20261201/research/dq_pilot56_isolation.py"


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


@pytest.mark.parametrize("devices", [False, True])
def test_mount_keeps_pid_and_denies_actual_file(view, tmp_path, devices):
    if os.environ.get("ATLAS_PGX_REAL_MOUNT_TEST") != "1":
        pytest.skip("Sonda optativa de namespace real en PGX")
    if devices:
        assert all(Path(name).exists() for name in mount.DEVICES)
        view["devices"] = sorted(mount.DEVICES)
    manifest = tmp_path / "mount.json"
    manifest.write_text(json.dumps(view, sort_keys=True))
    fingerprint = sha256(manifest.read_bytes()).hexdigest()
    argv = ["/usr/bin/aa-exec", "-p", "rootlesskit", "--", "/usr/bin/unshare", "--user", "--map-root-user",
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
        assert proof["uid_map"] == [[0, os.getuid(), 1]]
        assert json.loads((Path(view["output"]) / "mount-probe.json").read_bytes()) == proof
    assert (tmp_path / "private.txt").is_file()
    assert not list(Path(view["root"]).iterdir())
