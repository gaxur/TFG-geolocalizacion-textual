#!/usr/bin/env python3
"""Servicio del supervisor PGX. El modo de intervención prueba solo custodia."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import pgx_mount_worker
from src.tfg_phase0.pgx_operational_registry import OperationalRegistry
from src.tfg_phase0.pgx_supervisor_dispatch import (
    Denied, Dispatcher, Registry, bounded_file, digest, must, publish, serve,
)


def namespaces():
    return [os.readlink("/proc/self/ns/" + name) for name in ("mnt", "user", "net", "ipc")]


def audit_supervisor(runner_uid):
    lines = Path("/proc/self/status").read_text().splitlines()
    status = dict(line.split(":\t", 1) for line in lines if ":\t" in line)
    caps = {name: int(status[name], 16) for name in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")}
    must(os.geteuid() == os.getuid() != 0 and runner_uid not in (0, os.geteuid())
         and not any(caps.values()) and status["NoNewPrivs"] == "1", "PGX_SUPERVISOR_CAPABILITIES")
    return {"uid": os.getuid(), "groups": sorted(os.getgroups()), "capabilities": caps,
            "no_new_privileges": True, "mount_ns": namespaces()[0],
            "cgroup": Path("/proc/self/cgroup").read_text().strip()}


class CustodyProbe:
    """Prueba el bootstrap sin dispositivo GPU ni entrypoint de inferencia."""

    def __init__(self, packets, native_root):
        self.packets = Path(packets)
        self.isolation = Path(native_root) / "research/dq_pilot56_isolation.py"

    def _plan(self, record):
        scope = record["scope"]
        folder = self.packets / scope["native_operation_sha256"]
        must(folder.resolve(strict=True) == folder and folder.is_dir(), "PGX_INVALID_PROBE")
        document = folder / "mount.json"
        view = pgx_mount_worker.load_plan(document, scope["mount_sha256"])
        must(view["operation_sha256"] == scope["native_operation_sha256"]
             and scope["plan_sha256"] == digest(view) and scope["timeout_seconds"] <= 30
             and view["root"] == str(folder / "mount-root") and view["output"] == str(folder / "execution")
             and view["isolation"] == str(self.isolation) and view["devices"] == [], "PGX_INVALID_PROBE")
        return document, view

    def preflight(self, key, record):
        _, view = self._plan(record)
        must(not (Path(view["output"]) / "mount-probe.json").exists(), "PGX_PROBE_OUTPUT_EXISTS")
        return {"operation_sha256": key, "mount_verified": True, "models": 0}

    def run(self, key, record, cancelled):
        document, view = self._plan(record)
        if cancelled.is_set():
            raise Denied("PGX_CANCELLED_BEFORE_START")
        runner = ("/usr/bin/env", "-i", "PATH=/usr/bin:/bin", "/usr/bin/aa-exec", "-p", "rootlesskit", "--",
                  "/usr/bin/unshare", "--user", "--map-root-user", "--mount", "--net", "--ipc", "/usr/bin/python3",
                  "-IB", str(pgx_mount_worker.__file__), str(document), record["scope"]["mount_sha256"],
                  *namespaces(), "--dq56-probe")
        # El bootstrap añade el filtro de DQ56. La sonda no ejecuta el entry del plan.
        limit = time.monotonic() + record["scope"]["timeout_seconds"]
        with subprocess.Popen(runner, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL) as child:
            while child.poll() is None and not cancelled.wait(0.05) and time.monotonic() < limit:
                pass
            if child.poll() is None:
                state = "CANCELLED" if cancelled.is_set() else "TIMED_OUT"
                child.terminate()
                try:
                    child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                return self._close(document.parent, child.pid, {"status": state})
            if child.returncode != 0:
                return self._close(document.parent, child.pid, {"status": "FAILED", "exit_code": child.returncode})
            proof = json.loads((Path(view["output"]) / "mount-probe.json").read_bytes())
            must(proof["pid"] == child.pid and proof["mount_ns"] != namespaces()[0]
                 and proof["capabilities"] == 0 and proof["dq56_socket_guards"] is True
                 and proof["mount_sha256"] == record["scope"]["mount_sha256"], "PGX_INVALID_PROBE")
            return self._close(document.parent, child.pid, {"status": "SUCCEEDED", "proof": proof})

    @staticmethod
    def _close(folder, pid, terminal):
        must(not Path(f"/proc/{pid}").exists(), "PGX_RELEASE_UNVERIFIED")
        release = {"pid": pid, "pid_reaped": True, "model_calls": 0, "terminal_sha256": digest(terminal)}
        publish(folder / "probe-terminal.json", terminal)
        publish(folder / "probe-release.json", release)
        return {"status": terminal["status"], "terminal_sha256": digest(terminal), "release_sha256": digest(release)}

    def recover(self, key, record):
        document, _ = self._plan(record)
        terminal_path, release_path = document.parent / "probe-terminal.json", document.parent / "probe-release.json"
        if not (terminal_path.is_file() and release_path.is_file()):
            # Un PID sin recibo durable de invocación nunca se cancela tras reiniciar.
            raise Denied("PGX_PROBE_INVOCATION_UNVERIFIED")
        terminal, release = json.loads(terminal_path.read_bytes()), json.loads(release_path.read_bytes())
        must(release["terminal_sha256"] == digest(terminal)
             and release["pid_reaped"] is True and release["model_calls"] == 0, "PGX_RELEASE_UNVERIFIED")
        return {"status": terminal["status"], "terminal_sha256": digest(terminal), "release_sha256": digest(release)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--custody-only", action="store_true")
    args = parser.parse_args()
    settings = json.loads(bounded_file(args.config, 0))
    base_fields = {"runner_uid", "socket", "registry", "registry_sha256", "state",
                   "native_state", "packets", "native_root", "lease_root", "custody_receipt", "outbox"}
    required = base_fields if args.custody_only else base_fields | {"derived_operations", "derivation_authority_sha256", "native_controls"}
    must(set(settings) == required, "PGX_INVALID_CONFIG")
    audit = audit_supervisor(settings["runner_uid"])
    registry = Registry(settings["registry"], publisher_uid=0, registry_sha256=settings["registry_sha256"])
    adapters = {"custody-probe": CustodyProbe(settings["packets"], settings["native_root"])}
    custody_sha = None
    if not args.custody_only:
        from hashlib import sha256
        from scripts.pgx_probe_operational_channels import evidence as control_evidence

        controls = settings["native_controls"]
        must(isinstance(controls, dict)
             and set(controls) == {"launcher_socket", "launcher_uid", "inventory_socket", "inventory_uid"}
             and all(type(controls[key]) is int and controls[key] >= 0
                     and controls[key] != os.geteuid() for key in ("launcher_uid", "inventory_uid"))
             and all(Path(controls[key]).is_absolute() for key in ("launcher_socket", "inventory_socket")),
             "PGX_INVALID_NATIVE_CONTROLS")
        audit["controls"] = control_evidence(os.geteuid())

        registry = OperationalRegistry(
            registry, settings["derived_operations"], publisher_uid=0,
            authority_sha256=settings["derivation_authority_sha256"],
        )

        data = bounded_file(settings["custody_receipt"], 0)
        receipt = json.loads(data)
        must(receipt["status"] == "EFFECTIVE_CUSTODY_VERIFIED"
             and receipt["runner_uid"] == settings["runner_uid"]
             and receipt["lease_root"] == settings["lease_root"]
             and receipt["role_checks"] == ["custody", "observer", "runner", "worker"],
             "PGX_EFFECTIVE_CUSTODY_UNVERIFIED")
        custody_sha = sha256(data).hexdigest()
        sys.path.insert(0, settings["native_root"])
        from src import tfg_phase0

        tfg_phase0.__path__.append(str(Path(settings["native_root"]) / "src/tfg_phase0"))
        from scripts.pgx_native_ct2l import Adapter as CT2L
        from scripts.pgx_native_dq import Adapter as DQPilot
        from scripts.pgx_native_qwen import Adapter as Qwen

        adapter_args = (settings["packets"], settings["native_state"], settings["lease_root"], settings["outbox"])
        adapters.update({"qwen-text": Qwen(*adapter_args, controls=controls),
                         "ct2l-text": CT2L(*adapter_args, controls=controls),
                         "dq-question": DQPilot(*adapter_args, controls=controls)})
    dispatcher = Dispatcher(registry, settings["state"], adapters, custody_only=args.custody_only,
                            custody_sha256=custody_sha)
    print(json.dumps({**audit, "profiles": sorted(adapters), "registry_sha256": settings["registry_sha256"]}),
          flush=True)
    serve(settings["socket"], settings["runner_uid"], dispatcher)


if __name__ == "__main__":
    main()
