#!/usr/bin/env python3
"""Prepara, verifica y supervisa un cotejo independiente de CT2L en GB10 o CPU."""

import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".runtime/mvp-general-development"
ARCHIVE = BASE / "mapillary-q3-compact-history-20261201"
MODEL_STAGE = "86da8976-9807-498a-832e-252eb934e1fd"
HISTORY = ARCHIVE / "expanded/operations" / MODEL_STAGE
CLOSURE = BASE / "f53-e3-conditioned-closure-offline-20261201"
NATIVE = BASE / "native-ct2l-text-dq-q3-compact-history-20261201"
ENVIRONMENT = BASE / "ct2l-reproducible-20261130"
PROFILE = ROOT / ".runtime/madrid-expansion-final.QfBK57hW/activation-profile/profile.json"
WORKER = ROOT / "scripts/ct2l_independent_worker.py"
CPU_WORKER = ROOT / "scripts/ct2l_independent_cpu_worker.py"
TIMEOUT = 240
MEMORY_MAX_GIB = 24
CPU_THREADS = 4
CPU_PROFILE = {"name": "CPU", "capability": None, "precision": "FP32", "tf32": False,
               "text_context": 300, "loader": "direct_mmap_text", "threads": CPU_THREADS}

sys.path[:0] = [str(ROOT), str(NATIVE)]

from src import tfg_phase0
tfg_phase0.__path__.append(str(NATIVE / "src/tfg_phase0"))

from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, _owned
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_supervised_ct2l import CT2LMemoryGuard
from scripts.dq56_host_close import ClosingHostPort, MemoryGuardVeto
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from src.tfg_phase0.crosstext2loc_runtime import EXPECTED_CHECKPOINT_NAME
from src.tfg_phase0.ct2l_equivalence import CRITERIA
from src.tfg_phase0.expansion_profile import checksum


def files_for(runtime, clip_weights, *, device):
    plan = read(HISTORY / "pending.json")["plan"]
    paths = {
        "launcher": Path(__file__), "worker": CPU_WORKER if device == "cpu" else WORKER,
        "installation": runtime / "installation.json",
        "clip_wheel": ENVIRONMENT / "clip-wheel/clip-1.0-py3-none-any.whl",
        "profile": PROFILE, "closure_report": CLOSURE / "operational/consolidated-report.json",
        "closure_receipt": CLOSURE / "operational/closure-receipt.json", "closure_scope": CLOSURE / "scope.json",
        "historical_loader": NATIVE / "src/tfg_phase0/crosstext2loc_runtime.py",
        "historical_ranking": HISTORY / "execution/expanded-ranking.json", "historical_plan": HISTORY / "pending.json",
        "historical_terminal": HISTORY / f"inbox/terminals/{MODEL_STAGE}.json",
        "historical_release": StageLease.for_host().root / f"{plan['operation_sha256']}.release.json",
        "geometry_audit": ARCHIVE / "active-50m-audit.json", "checkpoint": ROOT / "checkpoints/CrossText2Loc" / EXPECTED_CHECKPOINT_NAME,
        "clip_weights": clip_weights, "cvg_utils": ROOT / "external/CVG-Text/utils.py",
        "wheel_identity_lock": ROOT / "config/ct2l-aarch64-wheel-candidate.lock.txt",
        "reference_report_documentation": ROOT / "docs/F53_E3_OPERATIONAL_CLOSURE.md",
        "original_ct2l_monitor": HISTORY / "execution/monitor.json",
        "nvidia_driver_version": Path("/proc/driver/nvidia/version"),
    }
    source_dirs = (ROOT / "src/tfg_phase0", ROOT / "schemas", NATIVE / "research", NATIVE / "scripts",
                   NATIVE / "src/tfg_phase0")
    for folder in source_dirs:
        paths.update((str(path.relative_to(ROOT)), path) for path in folder.glob("*") if path.suffix in (".py", ".json"))
    for filename in ("install_ct2l_offline.py", "audit_model_python_dependencies.py", "validate_expansion_gallery.py",
                     "qualify_f53_independent_cuda.py", "dq56_host_close.py"):
        paths[filename] = ROOT / "scripts" / filename
    if device == "cpu":
        paths["worker_dependencies"] = WORKER
    assets = {name: {"path": str(path.resolve(strict=True)), "sha256": checksum(path)} for name, path in paths.items()}
    for archived, current in (("profile", "profile"), ("checkpoint", "checkpoint"), ("clip", "clip_weights"),
                              ("utils", "cvg_utils"), ("runtime", "historical_loader")):
        require(assets[current]["sha256"] == plan["files"][archived], f"Recurso histórico divergente: {current}")
    return assets


def worker_python(scope):
    return Path(scope["files"]["installation"]["path"]).parent / "venv/bin/python"


def verify_files(scope, scope_path, seal, *, full):
    require(checksum(scope_path) == seal and scope["criteria"] == CRITERIA
            and scope["lease_root"] == str(StageLease.for_host().root), "Alcance de calificación divergente")
    worker = CPU_WORKER if scope["device"]["name"] == "CPU" else WORKER
    require(scope["files"]["worker"]["path"] == str(worker) and scope["files"]["launcher"]["path"] == str(Path(__file__).resolve()),
            "Lanzador o worker ajeno al alcance")
    if scope["device"]["name"] == "CPU":
        require(scope["device"] == CPU_PROFILE and scope["expected"]["device"] == "cpu",
                "Perfil CPU fuera del alcance")
    for name, binding in scope["files"].items():
        if full or name not in {"checkpoint", "clip_weights"}:
            path = Path(binding["path"])
            require(path.resolve(strict=True) == path and checksum(path) == binding["sha256"], f"Archivo divergente: {name}")


def run_offline(scope, scope_path, seal, output):
    subprocess.run([str(worker_python(scope)), "-IB", scope["files"]["worker"]["path"], "--scope", str(scope_path), "--sha256", seal,
                    "--offline", str(output)], cwd=ROOT, check=True, timeout=120,
                   env={"PATH": "/usr/bin:/bin", "CUDA_VISIBLE_DEVICES": "", "OPENBLAS_NUM_THREADS": "2",
                        "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})


def offline_isolation(scope):
    # El bootstrap DQ56 sin gate verifica aislamiento y termina antes de un worker.
    env = {"PATH": "/usr/bin:/bin", "XDG_RUNTIME_DIR": f"/run/user/{os.getuid()}"}
    subprocess.run(["systemd-run", "--user", "--quiet", "--wait", "--collect", "--expand-environment=no",
                    "--property=RuntimeMaxSec=25", f"--property=MemoryMax={MEMORY_MAX_GIB}G", "--property=MemorySwapMax=0",
                    "--property=StandardInput=null", "--property=StandardOutput=null", "--property=StandardError=null",
                    "--setenv=CUDA_VISIBLE_DEVICES=", *host.isolation.PROPERTIES, "--", *host.isolation.launch(worker_python(scope))],
                   check=True, timeout=30, env=env)
    return "CPU_DQ56_ISOLATION_PASS"


def prepare(directory, runtime, clip_weights, *, device):
    operation = str(uuid4())
    files = files_for(runtime, clip_weights, device=device)
    scope = {"contract": "ct2l-independent-equivalence-scope/v1", "status": "PENDING_AUTHORIZATION", "files": files,
             "expected": {"operation_id": operation, "session_id": "ct2l-independent-" + operation,
                          "mode": "real", "stage": "E3", "component": "crosstext2loc", "ground_truth_used": False,
                          "historical_operation_id": MODEL_STAGE},
             "criteria": CRITERIA, "lease_root": str(StageLease.for_host().root), "policy_sha256": POLICY_SHA256,
             "device": {"name": "NVIDIA GB10", "capability": [12, 1], "precision": "FP32", "tf32": False,
                        "driver_version": Path(files["nvidia_driver_version"]["path"]).read_text().splitlines()[0],
                        "torch_cuda_build": "13.0", "text_context": 300, "loader": "direct_mmap_text"},
             "limits": {"launches": 1, "model_loads": 1, "text_forwards": 1, "timeout_seconds": TIMEOUT,
                        "cgroup_memory_max_gib": MEMORY_MAX_GIB, "cgroup_swap_max_bytes": 0, "retries": 0,
                        "cpu_fallback": False, "downloads": 0, "other_model_inferences": 0},
             "isolation": {"properties": list(host.isolation.PROPERTIES), "namespaces": list(host.isolation.NAMESPACES),
                           "memory_monitor": Port.memory_monitor_version, "historical_ct2l_memory_guard": True}}
    if device == "cpu":
        scope["device"] = CPU_PROFILE
        scope["expected"]["device"] = "cpu"
    scope["isolation"]["offline_probe"] = offline_isolation(scope)
    with TemporaryDirectory(prefix="ct2l-offline-") as temporary:
        tmp = Path(temporary)
        publish(tmp / "scope.json", native_bytes(scope))
        run_offline(scope, tmp / "scope.json", checksum(tmp / "scope.json"), tmp / "offline.json")
        directory.mkdir(mode=0o700)
        offline = directory / "offline.json"
        publish(offline, (tmp / "offline.json").read_bytes())
        scope["files"]["offline"] = {"path": str(offline), "sha256": checksum(offline)}
        scope_path = directory / "scope.json"
        publish(scope_path, native_bytes(scope))
        print(checksum(scope_path))


class Port(ClosingHostPort):
    memory_monitor_version = ClosingHostPort.memory_monitor_version + "+ct2l-history"

    def __init__(self, *, scope, scope_path, seal, **kwargs):
        super().__init__(**kwargs)
        self.scope, self.scope_path, self.seal = scope, scope_path, seal
        self.ct2l_guard = CT2LMemoryGuard()

    def verify_packet(self):
        verify_files(self.scope, self.scope_path, self.seal, full=False)
        require(self.fetch_expected() == self.scope["expected"] and self.python == worker_python(self.scope)
                and read(Path(self.scope["files"]["offline"]["path"]))["status"] == "CPU_OFFLINE_PASS",
                "Plan, intérprete u homologación offline divergentes")

    def preflight(self, plan):
        snapshot = super().preflight(plan)
        require(snapshot["host_available_bytes"] - MEMORY_MAX_GIB * 2**30 >= host.POLICY.minimum_host_available_bytes,
                "Margen insuficiente tras reservar el límite máximo del cgroup")
        return snapshot

    def closing_sample(self, identity, *, exited):
        sample, row = super().closing_sample(identity, exited=exited)
        group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
        local = sample["cgroup_memory"]
        diagnostic = {"host": sample, "global_pressure": sample["host_memory_pressure"],
                      "container_oom_killed": (row or self._ours(identity))["Result"] == "oom-kill"}
        if local is not None:
            diagnostic.update(local_pressure=local["pressure"], local_reclaim=local["stat"], memory_events=local["events"],
                              memory_current=sample["cgroup_memory_current"],
                              memory_swap_current=int((group / "memory.swap.current").read_text()))
        triggers, warning = self.ct2l_guard.inspect(diagnostic, cgroup_removed=local is None)
        sample["historical_ct2l_guard"] = {"triggers": triggers, "warning": warning}
        if triggers:
            publish(self.control / "ct2l-memory-stop.json", native_bytes(sample))
            raise MemoryGuardVeto(sample, "ct2l_historical_guard_veto")
        return sample, row

    def start(self, plan):
        self.verify_packet()
        owner = read(self.lease.owner)
        require(owner["operation_sha256"] == plan["operation_sha256"] and owner["operation_id"] == plan["operation_id"]
                and plan == self.plan and host._unit(self.unit)["LoadState"] == "not-found" and host._other_pipeline_absent()
                and not host.ollama_models() and not host._cuda_pids(), "StageLease o ventana viva divergentes")
        self.control.mkdir(mode=0o700)
        cpu = self.scope["device"]["name"] == "CPU"
        device_env = ["--setenv=CUDA_VISIBLE_DEVICES=0"]
        if cpu:
            device_env = ["--setenv=CUDA_VISIBLE_DEVICES=", f"--setenv=OMP_NUM_THREADS={CPU_THREADS}"]
        host.command("systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
                     "--expand-environment=no", "--unit=" + self.unit, "--description=" + self.label,
                     "--working-directory=" + str(ROOT), "--property=KillMode=control-group", "--property=TimeoutStopSec=10s",
                     "--property=Restart=no", "--property=UMask=0077", f"--property=RuntimeMaxSec={TIMEOUT}",
                     f"--property=MemoryMax={MEMORY_MAX_GIB}G", "--property=MemorySwapMax=0", *host.isolation.PROPERTIES,
                     "--property=StandardInput=null", "--property=StandardError=inherit",
                     "--property=StandardOutput=append:" + str(self.control / "worker.log"),
                     "--property=UnsetEnvironment=PYTHONPATH PYTHONHOME LD_LIBRARY_PATH LD_PRELOAD LD_AUDIT TORCH_ALLOW_TF32_CUBLAS_OVERRIDE",
                     *device_env, "--setenv=OPENBLAS_NUM_THREADS=2", "--setenv=NVIDIA_TF32_OVERRIDE=0",
                     *(f"--setenv={key}={value}" for key, value in host.ENV.items()), "--",
                     *host.isolation.launch(self.python, self.control / "armed", self.scope["files"]["worker"]["path"],
                                            "--scope", self.scope_path, "--sha256", self.seal, "--armed-gate", self.control / "armed"))
        row = host._unit(self.unit)
        identity = {"unit": self.unit, "invocation_id": row["InvocationID"], "pid": int(row["MainPID"]),
                    "cgroup_path": row["ControlGroup"], "operation_sha256": plan["operation_sha256"]}
        _owned(plan, identity)
        require(self._ours(identity)["ActiveState"] == "active"
                and host._cgroup(identity["pid"]) == identity["cgroup_path"], "Cgroup propio no acreditado")
        return identity


class Supervisor(VisualSupervisor):
    modes = ("real",)

    @staticmethod
    def build_plan(expected, *, files, image_id):
        require(image_id is None and expected["mode"] == "real" and expected["component"] == "crosstext2loc"
                and expected["ground_truth_used"] is False, "Operación fuera del alcance CT2L")
        return {**expected, "contract_version": "ct2l-independent-supervised-plan/v1",
                "operation_sha256": digest(expected), "image_id": None, "files": files, "policy_sha256": POLICY_SHA256,
                "timeout_seconds": TIMEOUT, "maximum_launches": 1, "retries": 0}

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, reason = verdict["status"], verdict["stop_reason"]
        receipt_hash = None
        if status == "SUCCEEDED":
            try:
                receipt = read(output / "receipt.json")
                scope = output.parent / "scope.json"
                sealed = read(scope)
                if sealed["device"]["name"] == "CPU":
                    device_verified = (receipt["device"] == "CPU" and receipt["capability"] is None
                                       and receipt["cuda_initialized"] is False and receipt["threads"] == CPU_THREADS)
                else:
                    device_verified = receipt["capability"] == [12, 1] and "GB10" in receipt["device"]
                require(observed["policy_compliant"] and observed["resource_release_verified"]
                        and receipt["scope_sha256"] == checksum(scope) and sealed["expected"] == expected
                        and receipt["identity"] == read(output.parent / "dq56-control/armed")
                        and device_verified and receipt["dtype"] == "float32" and receipt["tf32"] is False
                        and receipt["model_loads"] == receipt["inferences"] == 1 and receipt["retries"] == 0
                        and receipt["scores_sha256"] == checksum(output / "ranking.json")
                        and receipt["comparison_sha256"] == checksum(output / "equivalence.json"), "Recibo CT2L divergente")
                receipt_hash = checksum(output / "receipt.json")
                if receipt["status"] != "EQUIVALENT":
                    status, reason = "FAILED", "equivalence_criteria_not_met"
            except (OSError, ValueError, KeyError, TypeError):
                status, reason = "FAILED", "ct2l_receipt_or_release_unverified"
        return {"contract_version": "ct2l-independent-terminal/v1", "operation_id": expected["operation_id"],
                "operation_sha256": digest(expected), "status": status, "stop_reason": reason,
                "receipt_sha256": receipt_hash, "postflight_sha256": digest(observed),
                "release_verified": observed["resource_release_verified"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify", "run-authorized", "reconcile"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--runtime", type=Path, default=ENVIRONMENT / "text-runtime-v1")
    parser.add_argument("--clip-weights", type=Path, default=Path.home() / ".cache/clip/ViT-L-14-336px.pt")
    parser.add_argument("--device", choices=("gb10", "cpu"), default="gb10", help="Perfil que se sella al preparar")
    parser.add_argument("--scope-sha256")
    parser.add_argument("--approval-record", type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    require(directory.is_relative_to(ENVIRONMENT), "El expediente debe estar bajo el directorio privado CT2L")
    if args.action == "prepare":
        prepare(directory, args.runtime.resolve(strict=True), args.clip_weights.resolve(strict=True), device=args.device)
        return 0

    scope_path = directory / "scope.json"
    scope = read(scope_path)
    seal = args.scope_sha256
    require(seal and checksum(scope_path) == seal, "Se requiere la huella exacta del alcance")
    if args.action == "verify":
        verify_files(scope, scope_path, seal, full=True)
        with TemporaryDirectory(prefix="ct2l-verify-") as temporary:
            proof = Path(temporary) / "offline.json"
            run_offline(scope, scope_path, seal, proof)
            require(read(proof) == read(directory / "offline.json"), "Recibo offline irreproducible")
        print("CPU_OFFLINE_REPRODUCED", seal, scope["isolation"]["offline_probe"])
        return 0

    expected = scope["expected"]
    plan = Supervisor.build_plan(expected, files={"scope": seal}, image_id=None)
    lease = StageLease.for_host()
    port = Port(scope=scope, scope_path=scope_path, seal=seal, plan=plan, packet=directory, checkpoint=None,
                control=directory / "dq56-control", output=directory / "execution",
                fetch_expected=lambda: read(scope_path)["expected"], lease=lease, python=worker_python(scope))
    supervisor = Supervisor(state=directory / "state", inbox=directory / "inbox", lease=lease, worker=port)
    if args.action == "reconcile":
        terminal = supervisor.reconcile(expected, output=port.output)
    else:
        approval_path = directory / "operator-approval.json"
        require(args.approval_record is not None and not approval_path.exists(), "Falta autorización singular o ya se consumió")
        approval = read(args.approval_record)
        require(approval.get("scope_sha256") == seal and approval.get("authorized_launches") == 1
                and bool(approval.get("user_authorization_reference")), "La autorización del titular no vincula este alcance")
        verify_files(scope, scope_path, seal, full=True)
        fd = os.open(approval_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(native_bytes(approval))
            stream.flush()
            os.fsync(stream.fileno())
        directory_fd = os.open(directory, os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        authorization = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": digest(expected),
                         "plan_sha256": digest(plan), "approved": True, "mode": "real", "maximum_launches": 1,
                         "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()}
        publish(directory / "supervisor-approval.json", native_bytes(authorization))
        terminal = supervisor.run(expected, plan, authorization=authorization, approved_sha256=file_digest(native_bytes(authorization)),
                                  output=port.output)
    print(native_bytes(terminal).decode(), end="")
    return int(terminal["status"] != "SUCCEEDED")


if __name__ == "__main__":
    raise SystemExit(main())
