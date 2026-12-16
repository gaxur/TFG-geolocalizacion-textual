#!/usr/bin/env python3
"""Ejercita DQ56 con fixtures CPU propias, sin abrir dispositivos NVIDIA."""

import errno
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import select
import signal
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4


ENTRY = Path(__file__).resolve()
ROOT = ENTRY.parents[1]
sys.path.insert(0, str(ROOT))

from src.tfg_phase0.dq56_ordinary_boundary import private_pid_argv, restrict_operation


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def denied(action, *errors):
    try:
        action()
    except OSError as error:
        if error.errno in errors:
            return
        raise
    raise RuntimeError("La operación de fixture debía quedar denegada")


def worker(root, host_ns, outside_pid):
    public = root / "input"
    private = root / "private"
    output = root / "output"
    sealed = root / "panel/admitted.txt"
    excluded = root / "panel/excluded.txt"
    abi = restrict_operation(host_ns, files=(sealed,), trees=(public,),
                             executable_trees=(Path("/usr/lib"), Path("/usr/bin")), writable=(output,))
    require(sealed.read_text() == "payload" and (public / "metadata.txt").read_text() == "metadata",
            "Entrada autorizada inaccesible")
    (output / "result").write_text("salida propia")
    child = """
from pathlib import Path
import sys

try:
    Path(sys.argv[2]).read_bytes()
except PermissionError:
    print(Path(sys.argv[1]).read_text())
else:
    raise SystemExit('La política no se heredó en exec')
"""
    reopened = subprocess.check_output(("/usr/bin/python3", "-IB", "-c", child, str(sealed), str(excluded)),
                                       text=True).strip()
    require(reopened == "payload", "Exec con la política heredada divergente")
    denied(lambda: sealed.write_text("bad"), errno.EACCES)
    denied(lambda: excluded.read_bytes(), errno.EACCES)
    denied(lambda: (root / "another-output").touch(), errno.EACCES)
    for leaf in ("gt", "reference", "photo", "ranking", "operator-credential", "docker-credential"):
        denied(lambda: (private / leaf).read_bytes(), errno.EACCES)
    denied(lambda: list(private.iterdir()), errno.EACCES)
    denied(lambda: (public / "alias-photo").read_bytes(), errno.EACCES)
    denied(lambda: (Path("/proc/self/root") / private.relative_to("/") / "gt").read_bytes(), errno.EACCES)
    require(Path("/proc/self/status").is_file(), "Procfs propio inaccesible")
    external = Path("/proc") / str(outside_pid)
    denied(lambda: (external / "status").read_bytes(), errno.ENOENT)
    denied(lambda: list((external / "fd").iterdir()), errno.ENOENT)
    denied(lambda: os.kill(outside_pid, signal.SIGUSR1), errno.ESRCH)
    denied(lambda: os.pidfd_open(outside_pid), errno.ESRCH)
    denied(lambda: os.getpriority(os.PRIO_PROCESS, outside_pid), errno.ESRCH)
    denied(lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM), errno.EPERM)
    cgroup = Path("/proc/self/cgroup").read_text().strip()
    print(json.dumps({"landlock_abi": abi, "pid_namespace": True, "read_controls": 6,
                      "own_exec": True, "foreign_process_controls": 5, "dq56_network_denied": True,
                      "panel_sibling_denied": True, "cgroup": cgroup}), flush=True)


def process_fixture(root, isolation):
    for directory in ("input", "panel", "private", "output", "tmp"):
        (root / directory).mkdir(mode=0o700)
    (root / "input/metadata.txt").write_text("metadata")
    (root / "panel/admitted.txt").write_text("payload")
    (root / "panel/excluded.txt").write_text("excluded fixture")
    for leaf in ("gt", "reference", "photo", "ranking", "operator-credential", "docker-credential"):
        with (root / "private" / leaf).open("x") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write("canary fixture")
    (root / "input/alias-photo").symlink_to(root / "private/photo")
    gate = root / "armed"
    gate.touch()
    unit = f"dq56-ordinary-cpu-{uuid4().hex}.service"
    env = {**os.environ, "XDG_RUNTIME_DIR": f"/run/user/{os.getuid()}"}
    with subprocess.Popen(("/usr/bin/python3", "-IB", "-c",
                           "import sys; print('ready', flush=True); sys.stdin.buffer.read()"),
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as outside:
        try:
            require(select.select([outside.stdout], [], [], 5)[0] and outside.stdout.readline() == b"ready\n",
                    "Proceso de prueba indisponible")
            argv = private_pid_argv(isolation.launch("/usr/bin/python3", gate, ENTRY, "--worker", root,
                                                    os.readlink("/proc/self/ns/pid"), outside.pid))
            result = subprocess.run(("/usr/bin/systemd-run", "--user", "--quiet", "--pipe", "--wait", "--collect",
                                     "--expand-environment=no", f"--unit={unit}", "--property=KillMode=control-group",
                                     "--property=RuntimeMaxSec=20s", "--property=TimeoutStopSec=3s",
                                     f"--setenv=TMPDIR={root / 'tmp'}", *isolation.PROPERTIES, "--", *argv),
                                    capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL, env=env)
            require(result.returncode == 0, result.stderr or result.stdout)
            require(outside.poll() is None, "Se alteró el proceso canario externo")
            proof = json.loads(result.stdout)
            membership = proof.pop("cgroup")
            cgroup = PurePosixPath(membership.removeprefix("0::"))
            require(membership.startswith("0::/") and cgroup.name == unit and ".." not in cgroup.parts
                    and not (Path("/sys/fs/cgroup") / cgroup.relative_to("/")).exists(),
                    "Cgroup de la prueba no acreditado o sin retirar")
            proof["own_cgroup_removed"] = True
            require((root / "output/result").read_text() == "salida propia", "Salida no acreditada")
            return proof
        finally:
            outside.stdin.close()
            outside.wait(timeout=5)


def stagelease_class(native_root, operator_site):
    sys.path[:0] = [str(native_root), str(operator_site)]
    from research.dq_pilot_stage_lease_v1 import StageLease

    return StageLease


def expected_fixture():
    return {"operation_id": str(uuid4()), "session_id": str(uuid4())}


def lease_contender(native_root, operator_site, path):
    lease = stagelease_class(native_root, operator_site)(path)
    try:
        lease.claim(expected_fixture(), authorization_sha256="1" * 64)
    except ValueError as error:
        if str(error) == "permiso de GPU ocupado o liberación no acreditada":
            print("denied")
            return
        raise
    print("claimed")


def lease_fixture(root, native_root, operator_site):
    lease = stagelease_class(native_root, operator_site)(root / "lease-fixture")
    expected = expected_fixture()
    claim = lease.claim(expected, authorization_sha256="2" * 64)
    contender = ("/usr/bin/python3", "-IB", str(ENTRY), "--contender", str(native_root), str(operator_site), str(lease.root))
    require(subprocess.check_output(contender, text=True, timeout=10).strip() == "denied",
            "Dos lanzadores pudieron reclamar el StageLease fixture")
    independent = ("/usr/bin/python3", "-IB", "-c", "from pathlib import Path; import sys; Path(sys.argv[1]).touch()",
                   str(root / "outside-lease"))
    subprocess.run(independent, check=True, timeout=5)
    require((root / "outside-lease").exists(), "La fixture no reprodujo el lanzador sin lease")
    lease.release(expected, lease=claim, postflight={
        "lease_operation_sha256": claim["operation_sha256"], "exclusive_lease_verified": True,
        "process": {"execution_id": "cpu-fixture", "terminated": True, "running": False, "restarting": False, "pid": 0},
        "cuda_pids": [], "resource_release_verified": True, "worker_close_verified": True,
    })
    require(not lease.owner.exists(), "StageLease fixture sin liberar")
    return {"cooperating_launcher_denied": True, "unmanaged_launcher_bypassed": True, "fixture_released": True}


def known_direct_launchers():
    compose_files = ("compose.app.yaml", "compose.cross-text2loc.yaml", "compose.mvp.yaml")
    return [name for name in compose_files if any(line.strip() == "gpus: all"
                                                  for line in (ROOT / name).read_text().splitlines())]


def main(scope_path, expected_sha):
    raw = scope_path.read_bytes()
    require(sha256(raw).hexdigest() == expected_sha, "Alcance histórico divergente")
    scope = json.loads(raw)
    native_root, operator_site = Path(scope["native_root"]), Path(scope["operator_site"])
    mount = scope["mount_configuration"]
    raw = Path(mount["path"]).read_bytes()
    require(sha256(raw).hexdigest() == mount["sha256"], "Configuración histórica divergente")
    configuration = json.loads(raw)
    sys.path.insert(0, str(native_root))
    from research import dq_pilot56_isolation as isolation

    require(str(isolation.CODE) == configuration["isolation"]
            and sha256(isolation.CODE.read_bytes()).hexdigest() == configuration["isolation_sha256"],
            "Bootstrap histórico de DQ56 divergente")
    os.umask(0o077)
    with TemporaryDirectory(prefix="dq56-ordinary-cpu-") as folder:
        root = Path(folder)
        result = {"boundary": process_fixture(root, isolation), "lease": lease_fixture(root, native_root, operator_site)}
    require(not root.exists(), "Fixture CPU sin liberar")
    result["gb10_exclusivity"] = {"verified": False, "known_direct_launchers": known_direct_launchers()}
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    elif sys.argv[1] == "--contender":
        lease_contender(*map(Path, sys.argv[2:]))
    else:
        main(Path(sys.argv[1]), sys.argv[2])
