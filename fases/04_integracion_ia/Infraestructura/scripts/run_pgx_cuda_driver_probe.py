#!/usr/bin/env python3
"""Sonda de desarrollo DQ56. La preparación solo monta, sin iniciar CUDA ni emitir permisos."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from research import dq_pilot53_supervisor as visual, dq_pilot56_isolation as isolation
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts import pgx_mount_worker as bootstrap
from scripts.dq56_host_close import ClosingHostPort, host
from scripts.pgx_launcher_service import check_cuda_probe
from scripts.pgx_native_qwen import launch_mounted, mounted_argv
from scripts.prepare_dq_pilot52_visual import native_bytes, read
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, must, valid_session

TIMEOUT = 60
MEMORY_MAX = 32 * 2**30
ENTRY = ROOT / "scripts/pgx_cuda_driver_probe.py"
PROFILE = ROOT / "config/pgx_custody" / (bootstrap.CUDA_PROFILE + ".apparmor")
PROFILE_SHA = "ee97ed609bbed861dfcf225ea6090dede00a341f778c4c1ce2936733e7dd037b"
RUNTIME_SHA = "52967e59c888633f9fe030cefdb51830213096834adb161d17c8189f34eadc83"
RUNTIME = ROOT / ".runtime/mvp-general-development/pgx-operational-runtime-bindings-20261202/bindings.json"
BASE_PYTHON = "1401f5c1ddd9e8f9d77622113a8d04b5f7ef57c0e3f40dd29db248a5aa91622e"
PROBE_PYTHON = "fe64b1ed12bf1c6b3fee2aa6ad1d77e57515b9771cdbc98cd97bf59272870dff"
PACKETS = Path("/srv/atlas-tfg/operator/packets")


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(path, value):
    with path.open("xb") as stream:
        stream.write(canonical_bytes(value) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())
    return checksum(path)


def runtime():
    raw = RUNTIME.read_bytes()
    must(sha256(raw).hexdigest() == RUNTIME_SHA and checksum(PROFILE) == PROFILE_SHA,
         "Perfil o inventario de Python divergente")
    profile = decode(raw)["runtime_profiles"]["qwen-text/dq-question"]
    hashes = {}
    for item in profile["bindings"]:
        src, dst = Path(item["source"]), Path(item["target"])
        must(src.resolve(strict=True) == src, "Origen Python indirecto")
        for file in ([src] if item["type"] == "file" else src.rglob("*")):
            must(not file.is_symlink(), "Enlace inesperado en el entorno")
            if file.is_dir():
                continue
            target = str(dst if file == src else dst / file.relative_to(src))
            must(file.is_file() and target not in hashes, "Inventario de Python ambiguo")
            hashes[target] = checksum(file)
    python, = [name for name in hashes if name.endswith("/bin/python")]
    # Ubuntu 3.12.3-1ubuntu0.18. El intérprete nuevo se sella por separado.
    must(hashes[python] == PROBE_PYTHON and len(hashes) == profile["files"]
         and digest({**hashes, python: BASE_PYTHON}) == profile["closure_sha256"],
         "El contenido de Python cambió")
    return profile["bindings"], python


def build_plan(expected, *, files, image_id):
    must(image_id is None and expected["component"] == "cuda_driver_probe" and expected["mode"] == "real",
         "La sonda no autoriza ejecutar modelos")
    return {"contract_version": "atlas-pgx-cuda-driver-probe/v2", **expected,
            "operation_sha256": digest(expected), "files": files, "image_id": None, "retries": 0,
            "maximum_launches": 1, "timeout_seconds": TIMEOUT, "cgroup_memory_max": MEMORY_MAX}


def view_for(packet, operation, bindings, python):
    control = packet / "dq56-control"
    view = {"contract": bootstrap.CONTRACT, "operation_sha256": operation,
            "root": str(packet / "mount-root"), "output": str(packet / "execution"), "python": python,
            "entry": str(ENTRY), "entry_sha256": checksum(ENTRY), "bootstrap_sha256": checksum(Path(bootstrap.__file__)),
            "bindings": [*bindings, {"source": str(ENTRY), "target": str(ENTRY), "type": "file"},
                         {"source": str(control), "target": str(control), "type": "tree"}],
            "arguments": [str(packet), operation], "devices": sorted(bootstrap.DEVICES),
            "gate": str(control / "armed"), "isolation": str(isolation.CODE),
            "isolation_sha256": checksum(isolation.CODE),
            "negative_paths": [str(packet / "excluded"), str(ROOT / ".env"), str(Path.home() / ".codex"),
                               "/proc/1/root", *bootstrap.PRIVATE]}
    bootstrap.validate(view)
    return view


def directories(packet):
    for name in ("execution", "mount-root", "dq56-control"):
        (packet / name).mkdir(mode=0o700)


def probe_mount(bindings, python):
    """Prueba el PID, DQ56 y ambos flujos de E/S con un testigo real excluido."""
    receipts = []
    for systemd in (False, True):
        with TemporaryDirectory(prefix=".probe-", dir=PACKETS) as tmp:
            packet = Path(tmp)
            directories(packet)
            (packet / "excluded").write_bytes(b"private")
            view = view_for(packet, digest({"probe": str(uuid4())}), bindings, python)
            document = packet / "mount.json"
            fingerprint = write(document, view)
            argv = [*mounted_argv(document, fingerprint), "--dq56-device-probe"]
            log = packet / "dq56-control/worker.log"
            if systemd:
                argv = ["systemd-run", "--user", "--quiet", "--wait", "--collect", "--expand-environment=no",
                        "--property=StandardInput=null", "--property=StandardOutput=append:" + str(log),
                        "--property=StandardError=inherit", "--property=UMask=0077", "--property=RuntimeMaxSec=20",
                        *isolation.PROPERTIES, "--", *argv]
            result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
            must(result.returncode == 0, "Fallo de la sonda de aislamiento sin pesos")
            proof = read(packet / "execution/mount-probe.json")
            check_cuda_probe(proof, bootstrap.DEVICES)
            must(decode(log.read_bytes() if systemd else result.stdout) == proof
                 and proof["mount_ns"] != os.readlink("/proc/self/ns/mnt") and proof["mount_sha256"] == fingerprint
                 and proof["uid_map"] == [[0, os.getuid(), 1]] and proof["capabilities"] == 0
                 and proof["mode"] == "probe_only" and proof["dq56_socket_guards"] is True
                 and proof["cuda_nodes"] == sorted(bootstrap.DEVICES)
                 and not Path(f"/proc/{proof['pid']}").exists() and not any((packet / "mount-root").iterdir())
                 and (packet / "excluded").read_bytes() == b"private", "Sonda o retirada incompleta")
            receipts.append({"systemd": systemd, "proof": proof})
    return receipts


def proposal(expected, bindings, python, *, sharing=None):
    must(valid_session(expected["operation_id"]) and valid_session(expected["session_id"])
         and expected == {"mode": "real", "component": "cuda_driver_probe", "operation_id": expected["operation_id"],
                      "session_id": expected["session_id"], "policy_sha256": visual.POLICY_SHA256,
                      "ground_truth_used": False}, "Alcance de sonda divergente")
    packet = PACKETS / digest(expected)
    view = view_for(packet, digest(expected), bindings, python)
    files = {"mount": sha256(canonical_bytes(view) + b"\n").hexdigest(),
             "bootstrap": view["bootstrap_sha256"], "entry": view["entry_sha256"],
             "isolation": view["isolation_sha256"], "supervisor": checksum(Path(__file__)),
             "runtime": RUNTIME_SHA, "apparmor": PROFILE_SHA, "python": PROBE_PYTHON,
             **{name: checksum(ROOT / name) for name in ("scripts/pgx_native_qwen.py", "scripts/dq56_host_close.py",
                "scripts/pgx_launcher_service.py", "research/dq_pilot53_supervisor.py",
                "research/dq_pilot56_host.py", "research/dq_pilot_stage_lease_v1.py")}}
    if sharing is not None:
        files["gpu_policy"] = digest(sharing)
    scope = {"status": "SEALED_FOR_DRIVER_PROBE", "expected": expected,
             "plan": build_plan(expected, files=files, image_id=None), "model_loads": 0, "tokens": 0,
             "downloads": 0, "cuda_initializations": 1, "launch_authority": False}
    if sharing is not None:
        scope["gpu_policy"] = sharing
    return scope, packet, view


def availability():
    with ComputeOccupancy() as gpu:
        count = gpu.count()
    return dict(external_contexts=max(count, len(host._cuda_pids())), lease_clear=not os.path.lexists(StageLease.for_host().owner),
                pipeline_clear=host._other_pipeline_absent(), ollama_empty=not host.ollama_models())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=Path)
    parser.add_argument("--shared-development", action="store_true",
                        help="Sellar el fondo de desarrollo. Requiere permiso de PGX al ejecutar.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--run-approved-sha256")
    args = parser.parse_args()
    os.umask(0o077)
    must(os.geteuid() == os.getuid() == PACKETS.lstat().st_uid != 0 and PACKETS.resolve(strict=True) == PACKETS
         and stat.S_IMODE(PACKETS.stat().st_mode) == 0o700, "Operador o directorio de paquetes divergente")
    lease = StageLease.for_host()
    must(lease.root == ROOT / ".runtime/stagelease" and not os.path.lexists(lease.owner), "StageLease ocupado")
    bindings, python = runtime()
    receipts = probe_mount(bindings, python)
    sharing = None
    if args.shared_development:
        from src.tfg_phase0.pgx_shared_gpu import SharedWindow, policy, readings
        from src.tfg_phase0.pgx_supervisor_broker import ScopedHostTelemetry

        readings.driver_metadata()
        with ComputeOccupancy() as handle:
            sharing = policy(readings.measure(handle))
    if args.prepare:
        expected = {"mode": "real", "component": "cuda_driver_probe", "operation_id": str(uuid4()),
                    "session_id": str(uuid4()), "policy_sha256": visual.POLICY_SHA256, "ground_truth_used": False}
        scope, _, _ = proposal(expected, bindings, python, sharing=sharing)
        seal = write(args.scope, {**scope, "mount_receipts": receipts})
        print(json.dumps({"scope_sha256": seal, "bindings": len(bindings), **availability()}))
        return 0
    raw = bounded_file(args.scope.resolve(strict=True), os.geteuid())
    must(sha256(raw).hexdigest() == args.run_approved_sha256, "Alcance distinto del autorizado")
    original = decode(raw)
    scope, packet, view = proposal(original["expected"], bindings, python, sharing=sharing)
    must(original == {**scope, "mount_receipts": original["mount_receipts"]}, "Sonda caducada por cambio de fuentes")
    if sharing is not None:
        approved = SharedWindow.for_probe(args.run_approved_sha256, sharing)
        approved.check_time(TIMEOUT + 30)
        must(availability() == dict(external_contexts=1, lease_clear=True, pipeline_clear=True, ollama_empty=True),
             "Cambió la ocupación de la PGX")
        with ComputeOccupancy() as handle:
            monitor = ScopedHostTelemetry(host, "/dev/null", 0, handle, shared=approved)
            with monitor.monitor(probe=True):
                must(approved.idle(handle), "Fondo compartido divergente")
                return execute(scope, packet, view, lease, args.run_approved_sha256, monitor=monitor)
    must(availability() == dict(external_contexts=0, lease_clear=True, pipeline_clear=True, ollama_empty=True),
         "PGX sin exclusividad. No se crea permiso ni paquete")
    return execute(scope, packet, view, lease, args.run_approved_sha256)


def execute(scope, packet, view, lease, seal, *, monitor=None):
    expected, plan = scope["expected"], scope["plan"]
    output, control = packet / "execution", packet / "dq56-control"
    python = Path(view["python"])
    packet.mkdir(mode=0o700)
    must(write(packet / "mount.json", view) == plan["files"]["mount"], "Montaje divergente")

    class Port(ClosingHostPort):
        document = packet / "mount.json"
        fingerprint = plan["files"]["mount"]

        def verify_packet(self):
            must(bootstrap.load_plan(self.document, self.fingerprint) == view, "Vista alterada")

        def arm(self, identity):
            if monitor is not None:
                self._ours(identity)
                monitor.shared.check_time(TIMEOUT)
                monitor.register(identity)
            return super().arm(identity)

        def start(self, requested):
            self.verify_packet()
            owner = read(lease.owner)
            must(plan == requested and owner["operation_sha256"] == plan["operation_sha256"]
                 and host._unit(self.unit)["LoadState"] == "not-found" and not host.ollama_models()
                 and not host._cuda_pids() and host._other_pipeline_absent(), "Estado cambió antes del despacho")
            directories(packet)
            write(control / "lease-claim.json", owner)
            return launch_mounted(self, plan)

    class Supervisor(visual.VisualSupervisor):
        build_plan = staticmethod(build_plan)

        @staticmethod
        def _terminal(expected, verdict, observed, output):
            result = None
            path = output / "driver-probe.json"
            if path.exists():
                result = decode(bounded_file(path, os.geteuid()))
                must(result["identity"] == read(control / "armed") and result["operation_sha256"] == digest(expected)
                     and result["model_loads"] == result["tokens"] == 0
                     and 0 <= result["initialization_calls"] <= 1, "Recibo de sonda divergente")
            passed = (verdict["status"] == "SUCCEEDED" and result is not None and result["status"] == "SUCCEEDED" and result["initialization_calls"] == 1
                      and observed["policy_compliant"] and observed["resource_release_verified"])
            status = "SUCCEEDED" if passed else verdict["status"] if verdict["status"] != "SUCCEEDED" else "FAILED"
            return {"status": status, "driver_probe": result, "observation_sha256": digest(observed),
                    "release_verified": observed["resource_release_verified"], "operation_sha256": digest(expected)}

    port = Port(plan=plan, packet=packet, checkpoint=None, control=control, output=output,
                fetch_expected=lambda: expected, lease=lease, python=python)
    port.verify_packet()
    # La orden del operador está ligada a este sello. No emitir la autorización
    # de un solo uso si falla el preflight. DQ53 lo repite bajo StageLease.
    snapshot = port.preflight(plan)
    must(visual._snapshot_ok(snapshot) and snapshot["exclusive_pipeline_checked"]
         and snapshot["verified_plan_sha256"] == digest(plan)
         and snapshot["expected_operation_sha256"] == digest(expected), "Preflight previo al permiso fallido")
    authorization = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": digest(expected),
                     "plan_sha256": digest(plan), "mode": "real", "approved": True, "maximum_launches": 1,
                     "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()}
    write(packet / "authorization.operator.json", {"scope_sha256": seal, "authorization": authorization})
    supervisor = Supervisor(state=packet / "state", inbox=packet / "inbox", lease=lease, worker=port)
    terminal = supervisor.run(expected, plan, authorization=authorization,
                              approved_sha256=sha256(native_bytes(authorization)).hexdigest(), output=output)
    print(terminal["status"], "release_verified=" + str(terminal["release_verified"]), flush=True)
    return 0 if terminal["status"] == "SUCCEEDED" else 3


if __name__ == "__main__":
    raise SystemExit(main())
