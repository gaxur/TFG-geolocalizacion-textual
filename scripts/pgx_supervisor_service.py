#!/usr/bin/env python3
"""Servicio del supervisor PGX. El modo de intervención prueba solo custodia."""

import argparse
from contextlib import ExitStack
import json
import os
import signal
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import pgx_mount_worker
from src.tfg_phase0 import pgx_purpose as purpose
from src.tfg_phase0.pgx_supervisor_dispatch import (
    Denied, Dispatcher, Registry, bounded_file, checked_refinement_profiles, digest, must, publish, serve, valid_sha,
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
    parser.add_argument("--check-config", action="store_true")
    args = parser.parse_args()
    settings = json.loads(bounded_file(args.config, 0))
    keys = {"runner_uid", "socket", "registry", "registry_sha256", "state", "native_state", "packets",
            "native_root", "lease_root", "custody_receipt", "outbox"}
    shared = None
    refinement_profiles = frozenset()
    if not args.custody_only:
        keys.update({"broker", "derived_operations", "derivation_authority_sha256"})
        if purpose.CAMPAIGN:
            must(purpose.GPU_WINDOW in settings, "PGX_GPU_PERMISSION_DIVERGENT")
        if purpose.GPU_WINDOW in settings:
            from src.tfg_phase0.pgx_shared_gpu import SharedWindow

            keys.add(purpose.GPU_WINDOW)
            must(settings.get("continuous_stability") is True, "PGX_INVALID_CONFIG")
            shared = SharedWindow(settings[purpose.GPU_WINDOW], purpose=purpose.GPU_PURPOSE,
                                  scope_sha256=settings["derivation_authority_sha256"])
        if "custody_probe_packets" in settings:
            probe_root = Path(settings["custody_probe_packets"])
            must(probe_root == Path(__file__).resolve().parents[1] / "probe/packets",
                 "PGX_INVALID_CONFIG")
            keys.add("custody_probe_packets")
        if "continuous_stability" in settings:
            must(type(settings["continuous_stability"]) is bool, "PGX_INVALID_CONFIG")
            keys.add("continuous_stability")
        if "reuse_native_preflight" in settings:
            must(type(settings["reuse_native_preflight"]) is bool
                 and (not settings["reuse_native_preflight"] or settings.get("continuous_stability") is True),
                 "PGX_INVALID_CONFIG")
            keys.add("reuse_native_preflight")
        if "qwen_text_prefill_mlp_tokens" in settings:
            must(type(settings["qwen_text_prefill_mlp_tokens"]) is int
                 and settings["qwen_text_prefill_mlp_tokens"] == 256, "PGX_INVALID_CONFIG")
            keys.add("qwen_text_prefill_mlp_tokens")
        if "refinement" in settings:
            refinement = settings["refinement"]
            must(isinstance(refinement, dict) and "profiles" in refinement, "PGX_INVALID_CONFIG")
            refinement_profiles = checked_refinement_profiles(refinement["profiles"])
            require_gate = "vlm-batch" in refinement_profiles
            expected = {"profiles", "quality_gate", "quality_gate_sha256"} if require_gate else {"profiles"}
            must(refinement_profiles and refinement.keys() == expected
                 and (not require_gate or (isinstance(refinement["quality_gate"], str)
                      and Path(refinement["quality_gate"]).is_absolute() and valid_sha(refinement["quality_gate_sha256"]))),
                 "PGX_INVALID_CONFIG")
            keys.add("refinement")
    must(set(settings) == keys, "PGX_INVALID_CONFIG")
    if args.check_config:
        must(not args.custody_only and os.getuid() == os.geteuid() != 0, "PGX_INVALID_CONFIG_CHECK_CONTEXT")
        audit = {"uid": os.getuid()}
    else:
        audit = audit_supervisor(settings["runner_uid"])
    registry = Registry(settings["registry"], publisher_uid=0, registry_sha256=settings["registry_sha256"])
    adapters = {"custody-probe": CustodyProbe(
        settings.get("custody_probe_packets", settings["packets"]), settings["native_root"])}
    custody_sha = None
    if not args.custody_only:
        from hashlib import sha256
        from scripts.pgx_probe_operational_channels import evidence

        if not args.check_config:
            audit["operational_channels"] = evidence(audit["uid"])
        data = bounded_file(settings["custody_receipt"], 0)
        receipt = json.loads(data)
        must(receipt["status"] == "EFFECTIVE_CUSTODY_VERIFIED"
             and receipt["runner_uid"] == settings["runner_uid"]
             and receipt["lease_root"] == settings["lease_root"]
             and receipt["role_checks"] == ["custody", "observer", "runner", "worker"],
             "PGX_EFFECTIVE_CUSTODY_UNVERIFIED")
        custody_sha = sha256(data).hexdigest()
        if "vlm-batch" in refinement_profiles:
            # La validación visual pertenece al backend del despliegue, no al runtime de inferencia.
            import backend.atlas_api
        sys.path.insert(0, settings["native_root"])
        from src import tfg_phase0

        tfg_phase0.__path__.append(str(Path(settings["native_root"]) / "src/tfg_phase0"))
        from scripts.pgx_native_ct2l import Adapter as CT2L
        from scripts.pgx_native_dq import Adapter as DQPilot
        from scripts.pgx_native_qwen import Adapter as Qwen, host
        from src.tfg_phase0.pgx_operational_registry import OperationalRegistry
        from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
        from src.tfg_phase0.pgx_supervisor_broker import ScopedHostTelemetry, brokered_port_factory

        registry = OperationalRegistry(registry, settings["derived_operations"], publisher_uid=0,
                                       authority_sha256=settings["derivation_authority_sha256"],
                                       refinement_profiles=sorted(refinement_profiles))
        broker = settings["broker"]
        occupancy = ComputeOccupancy()
        telemetry = ScopedHostTelemetry(host, broker["inventory_socket"], broker["inventory_uid"], occupancy, shared=shared)
        factory = brokered_port_factory(broker, host, telemetry, registry=registry)
        adapter_args = (settings["packets"], settings["native_state"], settings["lease_root"], settings["outbox"])
        adapters.update({profile: adapter(*adapter_args, port_factory=factory) for profile, adapter in (
            ("qwen-text", Qwen), ("ct2l-text", CT2L), ("dq-question", DQPilot))})
        if "qwen_text_prefill_mlp_tokens" in settings:
            from scripts.qwen_gb10_supervised_text import TEXT_PREFILL_CONFIGURATION

            adapters["qwen-text"].text_configurations.add(TEXT_PREFILL_CONFIGURATION)
        if "f53-extraction" in refinement_profiles:
            from scripts.pgx_native_f53 import Adapter as F53

            adapters["f53-extraction"] = F53(*adapter_args, port_factory=factory)
        if "vlm-batch" in refinement_profiles:
            from scripts.pgx_native_vlm import Adapter as VLM

            refinement = settings["refinement"]
            adapters["vlm-batch"] = VLM(*adapter_args, port_factory=factory, gate_source=refinement["quality_gate"],
                                       gate_sha256=refinement["quality_gate_sha256"])
    dispatcher = Dispatcher(registry, settings["state"], adapters, custody_only=args.custody_only,
                            custody_sha256=custody_sha)
    if args.check_config:
        for key in registry.static.operations:
            raw = bounded_file(registry.static.base / (key + ".json"), 0)
            row = json.loads(raw)
            request = {"session_id": row["scope"]["session_id"], "operation_sha256": key}
            admission = registry.get({"action": "preflight", **request})
            must(admission["scope"]["profile"] == "custody-probe", "PGX_INVALID_PROBE")
            adapters["custody-probe"].preflight(key, admission)
        print("ATLAS_CONTROL_CONFIG_OK")
        return
    print(json.dumps({**audit, "profiles": sorted(adapters), "registry_sha256": settings["registry_sha256"]}),
          flush=True)
    with ExitStack() as resources:
        if not args.custody_only:
            resources.enter_context(occupancy)
            resources.enter_context(telemetry.monitor())
        if settings.get("continuous_stability"):
            from backend.atlas_api.dialogue_passive_window import watch_host_stability

            monitor = resources.enter_context(watch_host_stability(host, adapters["qwen-text"].lease))
            monitor.reuse_native_preflight = settings.get("reuse_native_preflight", False)
            for profile, adapter in adapters.items():
                if profile != "custody-probe":
                    adapter.stability_monitor = monitor
        def close_service(*_):
            raise SystemExit(0)

        signal.signal(signal.SIGTERM, close_service)
        serve(settings["socket"], settings["runner_uid"], dispatcher)


if __name__ == "__main__":
    main()
