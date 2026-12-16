#!/usr/bin/env python3
"""Conecta el lanzador Atlas a su registro protegido y al gestor de usuario."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.pgx_mount_worker import DEVICES, validate
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_host_launch_policy import CUDA_PROFILE, trusted_bootstrap, verified_unit
from src.tfg_phase0.pgx_native_control_candidate import RegisteredLaunch
from src.tfg_phase0.pgx_operational_registry import OperationalRegistry
from src.tfg_phase0.pgx_restricted_launcher import RestrictedLauncher, serve_launcher
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, Registry, bounded_file, decode, must, valid_session


UNIT_PREFIX = "atlas-dq56-"
UNIT_SUFFIX = ".service"
PROPERTIES = ("LoadState", "MainPID", "ActiveState", "SubState", "Result", "ExecMainStatus",
              "ExecMainCode", "ExecMainPID", "InvocationID", "ControlGroup", "Description")
NAMESPACES = ("mnt", "user", "net", "ipc")


def operation_id(unit):
    native_id = unit.removeprefix(UNIT_PREFIX).removesuffix(UNIT_SUFFIX)
    must(unit == UNIT_PREFIX + native_id + UNIT_SUFFIX and valid_session(native_id), "PGX_INVALID_OWNED_UNIT")
    return native_id


def check_service_permissions(status):
    """Comprueba el proceso de la unidad antes de anunciar el socket de despacho."""
    fields = dict(line.split(":", 1) for line in status.splitlines() if ":" in line)
    # Bits Linux de CHOWN, DAC_OVERRIDE, KILL, SETGID y SETUID de la unidad.
    required = sum(1 << bit for bit in (0, 1, 5, 6, 7))
    try:
        effective, permitted, bound, ambient, inherited = (
            int(fields[key], 16) for key in ("CapEff", "CapPrm", "CapBnd", "CapAmb", "CapInh")
        )
        restricted = fields["NoNewPrivs"].strip() == "1"
    except (KeyError, ValueError):
        raise Denied("PGX_LAUNCHER_STATUS_INVALID") from None
    must(restricted and ambient == inherited == 0 and bound == required,
         "PGX_LAUNCHER_SANDBOX_DIVERGENT")
    must(effective & (1 << 7) and effective & (1 << 6), "PGX_LAUNCHER_IDENTITY_CHANGE_UNAVAILABLE")
    must(effective == permitted == required, "PGX_LAUNCHER_CAPABILITIES_DIVERGENT")


class UserManager:
    def __init__(self, uid, gid):
        must(type(uid) is int and uid > 0 and type(gid) is int and gid > 0, "PGX_INVALID_WORKER_IDENTITY")
        self.uid, self.gid = uid, gid

    def run(self, command, *, manager=False, timeout=8):
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
        if manager:
            runtime = f"/run/user/{self.uid}"
            env.update(XDG_RUNTIME_DIR=runtime, DBUS_SESSION_BUS_ADDRESS=f"unix:path={runtime}/bus")
        try:
            return subprocess.run(command, env=env, user=self.uid, group=self.gid, extra_groups=(),
                                  umask=0o077, cwd="/", stdin=subprocess.DEVNULL, capture_output=True,
                                  text=True, timeout=timeout)
        except PermissionError:
            raise Denied("PGX_MANAGER_PERMISSION_DENIED") from None
        except subprocess.TimeoutExpired:
            raise Denied("PGX_MANAGER_TIMEOUT") from None

    def inspect(self, unit):
        operation_id(unit)
        result = self.run(("/usr/bin/systemctl", "--user", "show", "--no-pager",
                           "--property=" + ",".join(PROPERTIES), "--", unit), manager=True)
        fields = {}
        for line in result.stdout.splitlines():
            field, sep, value = line.partition("=")
            must(sep == "=" and field in PROPERTIES and field not in fields, "PGX_MANAGER_INVALID_STATUS")
            fields[field] = value
        must(set(fields) == set(PROPERTIES)
             and (result.returncode == 0 or fields["LoadState"] == "not-found"), "PGX_MANAGER_INVALID_STATUS")
        return fields

    def launch(self, argv):
        # La política compiló los argumentos desde el registro. El cliente no recibe este método.
        must(argv[:2] == ("/usr/bin/systemd-run", "--user"), "PGX_MANAGER_INVALID_COMMAND")
        must(self.run(argv, manager=True).returncode == 0, "PGX_MANAGER_LAUNCH_FAILED")

    def stop(self, unit, identity):
        native_id = operation_id(unit)
        pid = identity["pid"]
        # El descriptor sigue apuntando al proceso original aunque se reutilice su PID.
        process = os.pidfd_open(pid)
        try:
            row = self.inspect(unit)
            verified_unit(native_id, identity["operation_sha256"], identity, row)
            cgroup = Path(f"/proc/{pid}/cgroup").read_text().splitlines()
            must(row["MainPID"] == str(pid) and cgroup == ["0::" + identity["cgroup_path"]],
                 "PGX_LAUNCH_UNIT_DIVERGENT")
            signal.pidfd_send_signal(process, signal.SIGTERM)
        finally:
            os.close(process)


def check_cuda_probe(proof, devices):
    """Rechaza la vista incompatible antes de reservar una ejecución GPU."""
    if devices:
        must(proof.get("own_thread_name_available") is True, "PGX_CUDA_THREAD_NAME_UNAVAILABLE")
        must(proof.get("proc_write_controls_denied") is True, "PGX_CUDA_PROC_WRITES_UNVERIFIED")
        must(proof.get("cuda_thread_profile") == CUDA_PROFILE, "PGX_CUDA_PROFILE_UNVERIFIED")


def mount_probe(manager, parent, bootstrap, namespaces, scope, folder, expected, plan, mount):
    cpu = (scope["profile"] == "ct2l-text"
           and plan.get("contract_version") == "atlas-pgx-ct2l-cpu-qualification/v1"
           and expected["input"].get("profile", {}).get("device") == "CPU")
    devices = set() if cpu else DEVICES
    must(set(mount["devices"]) == devices, "PGX_LAUNCH_PROBE_DEVICES_DIVERGENT")
    probe_flag = "--dq56-probe" if cpu else "--dq56-device-probe"
    original = str(folder / "dq56-control")
    matches = [item for item in mount["bindings"] if item == {"source": original, "target": original, "type": "tree"}]
    must(len(matches) == 1, "PGX_LAUNCH_INVALID_PROBE")
    with TemporaryDirectory(prefix="operation-", dir=parent) as directory:
        scratch = Path(directory)
        root, output, control = (scratch / key for key in ("mount-root", "execution", "control"))
        for item in (root, output, control):
            item.mkdir(mode=0o700)
        view = {**mount, "root": str(root), "output": str(output), "gate": str(control / "armed"),
                "bindings": [item for item in mount["bindings"] if item != matches[0]] +
                            [{"source": str(control), "target": str(control), "type": "tree"}]}
        validate(view)
        document = scratch / "mount.json"
        raw = canonical_bytes(view) + b"\n"
        document.write_bytes(raw)
        for item in (scratch, root, output, control, document):
            os.chown(item, manager.uid, manager.gid)
        fingerprint = sha256(raw).hexdigest()
        command = ("/usr/bin/aa-exec", "-p", CUDA_PROFILE if devices else "rootlesskit", "--",
                   "/usr/bin/unshare", "--user",
                   "--map-root-user", "--mount", "--net", "--ipc", "/usr/bin/python3", "-IB",
                   str(bootstrap), str(document), fingerprint, *namespaces, probe_flag)
        result = manager.run(command)
        must(result.returncode == 0, "PGX_LAUNCH_ISOLATION_UNVERIFIED")
        proof = decode(bounded_file(output / "mount-probe.json", manager.uid))
        check_cuda_probe(proof, devices)
        return (proof["mode"] == "probe_only" and proof["mount_ns"] != namespaces[0]
                and proof["mount_sha256"] == fingerprint and proof["capabilities"] == 0
                and proof["dq56_socket_guards"] is True and proof["cuda_nodes"] == sorted(devices)
                and proof["uid_map"] == [[0, manager.uid, 1]])


def configured_launcher(settings):
    keys = {"supervisor_uid", "worker_gid", "socket", "state", "probe_parent", "packets", "lease_root",
            "registry", "registry_sha256", "derived_operations", "derivation_authority_sha256",
            "bootstrap", "bootstrap_sha256"}
    must(os.getuid() == os.geteuid() == 0 and isinstance(settings, dict)
         and settings.keys() in (keys, keys | {"refinement_profiles"}),
         "PGX_INVALID_LAUNCHER_CONFIG")
    uid = settings["supervisor_uid"]
    manager = UserManager(uid, settings["worker_gid"])
    parent = Path(settings["probe_parent"])
    info = parent.lstat()
    must(parent.is_absolute() and parent.resolve(strict=True) == parent and stat.S_ISDIR(info.st_mode)
         and not parent.is_relative_to("/run") and not parent.is_relative_to("/tmp")
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, manager.gid, 0o2750),
         "PGX_UNTRUSTED_PROBE_DIRECTORY")
    bootstrap = Path(settings["bootstrap"])
    fingerprint = settings["bootstrap_sha256"]
    must(trusted_bootstrap(bootstrap, fingerprint), "PGX_LAUNCH_BOOTSTRAP_DIVERGENT")
    base = Registry(settings["registry"], publisher_uid=0, registry_sha256=settings["registry_sha256"])
    registry = OperationalRegistry(base, settings["derived_operations"], publisher_uid=0,
                                   authority_sha256=settings["derivation_authority_sha256"],
                                   refinement_profiles=settings.get("refinement_profiles"))
    namespaces = tuple(os.readlink("/proc/self/ns/" + name) for name in NAMESPACES)

    def probe(*args):
        return mount_probe(manager, parent, bootstrap, namespaces, *args)

    resolvers = RegisteredLaunch(registry, packets=settings["packets"], packet_uid=uid,
                                 lease_root=settings["lease_root"], bootstrap=bootstrap,
                                 bootstrap_sha256=fingerprint, caller_namespaces=namespaces, probe=probe)
    return RestrictedLauncher(settings["state"], resolve_launch=resolvers.launch, launch=manager.launch,
                              inspect=manager.inspect, signal=manager.stop, resolve_preflight=resolvers.preflight)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--check-config", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    settings = decode(bounded_file(args.config, 0))
    launcher = configured_launcher(settings)
    if args.check_config:
        print("PGX_LAUNCHER_CONFIG_OK")
        return
    check_service_permissions(Path("/proc/self/status").read_text())
    serve_launcher(settings["socket"], settings["supervisor_uid"], launcher)


if __name__ == "__main__":
    main()
