"""Puerto de DQ-Pilot secuencial sobre el mismo StageLease y montaje PGX."""

from hashlib import sha256
import json
import os
from pathlib import Path

from research import dq_pilot53_supervisor as visual
from scripts.dq56_host_close import ClosingHostPort
from scripts.dq_gb10_sequential_backend import (
    PROFILE, QWEN_MEMORY_MAX, TIMEOUT_SECONDS, source_files, validate_request,
)
from scripts.prepare_dq_pilot53_worker import pending_native_documents
from scripts import pgx_mount_worker as mounted, pgx_native_dq_worker as derivative
from scripts.pgx_native_qwen import (
    Adapter as HostAdapter, digest, host, isolation, launch_mounted, mounted_resources_clear,
    native_bytes, publish, read, require,
)


from src.tfg_phase0.dq56_ordinary_gate import CONTRACT as ORDINARY_GATE
from src.tfg_phase0.dq_question_admission import native_rejection
from src.tfg_phase0.dq_recovery_policy import DIRECTED_OBSERVATION_VERSIONS
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file


PROJECT = Path(__file__).resolve().parents[1]
WORKER = Path(derivative.__file__).resolve()


def expected_plan(expected, *, files, image_id):
    validate_request(expected["input"]["request"])
    require(image_id is None and expected["mode"] == "real"
            and {*source_files(host.ROOT), "mvp_launcher", "host_close_monitor"} <= files.keys(),
            "DQ secuencial requiere DQ56 y fuentes selladas")
    return {**visual.launch_plan(expected, files=files, image_id=image_id), "execution_variant": PROFILE,
            "timeout_seconds": TIMEOUT_SECONDS, "cgroup_memory_max": QWEN_MEMORY_MAX}


class Port(ClosingHostPort):
    def __init__(self, *, root, expected, plan, lease, cancelled, fingerprint):
        packet = root / "packet"
        target = read(packet / "host-target.json")
        runtime = read(packet / "host-runtime.json")
        require(runtime.get("independent_runtime") and Path(target["output"]) == root / "execution",
                "DQ-Pilot requiere entorno independiente y salida propia")
        super().__init__(plan=plan, packet=packet, checkpoint=Path(target["checkpoint"]), control=root / "dq56-control",
                         output=Path(target["output"]), fetch_expected=lambda: expected, lease=lease,
                         python=Path(runtime["executable"]))
        self.document, self.fingerprint = root / "mount.json", fingerprint
        self.cancelled = cancelled
        if "dq_supervised_close" in plan["files"]:
            require("cuda_context_close" in plan["files"], "El cierre supervisado requiere liberar el contexto CUDA")
            self.supervised_close = True
            self.memory_monitor_version = "atlas-dq56-memory-monitor-v4-close-v2"

    def extra_assets(self):
        assets = {**source_files(host.ROOT), "mvp_launcher": PROJECT / "backend/atlas_api/dialogue_native.py",
                  "host_close_monitor": PROJECT / "scripts/dq56_host_close.py"}
        if "cuda_context_close" in self.plan["files"]:
            assets["cuda_context_close"] = PROJECT / "scripts/pgx_cuda_context_close.py"
        if "dq_supervised_close" in self.plan["files"]:
            assets["dq_supervised_close"] = WORKER
        return assets

    def _exited_worker(self, identity):
        if "dq_supervised_close" not in self.plan["files"]:
            return super()._exited_worker(identity)
        # La vista montada permite escribir el recibo en la salida. El
        # supervisor conserva la confirmación en el directorio de control.
        try:
            data = bounded_file(self.output / "worker-exited.json", os.geteuid(), limit=4096)
        except FileNotFoundError:
            return None
        receipt = json.loads(data)
        armed = json.loads(bounded_file(self.control / "armed", os.geteuid(), limit=4096))
        if not isinstance(receipt, dict) or not isinstance(armed, dict):
            raise ValueError("El cierre de DQ-Pilot requiere dos objetos JSON")
        worker_pid = armed.get("host_worker_pid")
        # El bootstrap local proyecta el worker a PID 1. La identidad
        # exterior sigue siendo la de la unidad que vigila el supervisor.
        require(armed == identity or (
            type(worker_pid) is int and worker_pid > 1 and worker_pid != identity["pid"]
            and armed == {**identity, "contract": ORDINARY_GATE, "pid": 1,
                          "host_unit_pid": identity["pid"], "host_worker_pid": worker_pid}
        ), "Gate de cierre de DQ-Pilot divergente")
        require(receipt["contract"] == derivative.CLOSE_VERSION
                and receipt["operation_sha256"] == identity["operation_sha256"]
                and type(receipt["pid"]) is int and receipt["pid"] == armed["pid"]
                and type(receipt["monotonic_ns"]) is int
                and type(receipt["exit_code"]) is int and receipt["exit_code"] in (0, 2),
                "Recibo de cierre de DQ-Pilot divergente")
        return receipt, sha256(data).hexdigest()

    def arguments(self):
        packet, control = self.packet, self.control
        assets = {"request": packet / "request.json", "authorization": control / "authorization.json",
                  "runtime": packet / "runtime.json", "normalized-runtime": packet / "normalized-runtime.json",
                  "panel": packet / "panel.json", "ranking": packet / "ranking.json", "lineage": packet / "lineage.json",
                  "preflight": packet / "processor.json", "source-package-manifest": packet / "plan.pending.json",
                  "failed-run-manifest": packet / "prior-run.json", "launch-envelope": control / "launch-envelope.json",
                  "outcome-schema": host.ROOT / "schemas/dq_pilot_host_outcome_v1.schema.json",
                  "checkpoint-root": self.checkpoint, "output-root": self.output}
        worker = host.ROOT / "scripts/run_dq_pilot17_generic_worker.py"
        fingerprint = sha256(worker.read_bytes()).hexdigest()
        derivative.projected_source(worker, fingerprint)
        return [str(worker), fingerprint, *[token for key, path in assets.items() for token in ("--" + key, str(path))],
                "--host-monitor", self.plan["operation_sha256"]]

    def verify_view(self, plan):
        view = mounted.load_plan(self.document, self.fingerprint)
        require(view["operation_sha256"] == plan["operation_sha256"] and view["output"] == str(self.output)
                and view["root"] == str(self.output.parent / "mount-root") and view["gate"] == str(self.control / "armed")
                and view["python"] == str(self.python) and view["entry"] == str(WORKER)
                and view["arguments"] == self.arguments() and view["isolation"] == str(isolation.CODE)
                and set(view["devices"]) == mounted.DEVICES, "Montaje fuera del perfil de preguntas")

    def preflight(self, plan):
        self.verify_view(plan)
        return super().preflight(plan)

    def closing_sample(self, identity, *, exited):
        if not exited and self.cancelled.is_set():
            raise InterruptedError("Pregunta cancelada")
        return super().closing_sample(identity, exited=exited)

    def start(self, plan):
        assets = self.verify_packet()
        self.verify_view(plan)
        claim = read(self.lease.owner)
        require(plan == self.plan and not self.cancelled.is_set()
                and claim["operation_sha256"] == plan["operation_sha256"] and claim["operation_id"] == plan["operation_id"]
                and mounted_resources_clear(self),
                "Recursos o StageLease divergentes al lanzar DQ-Pilot")
        self.control.mkdir(mode=0o700)
        self.output.mkdir(mode=0o700)
        (self.output.parent / "mount-root").mkdir(mode=0o700)
        authorization, envelope = pending_native_documents(
            plan, read(assets["processor"]),
            manifest_sha256=sha256((self.packet / "plan.pending.json").read_bytes()).hexdigest(),
            checkpoint_path=str(self.checkpoint), output_path=str(self.output), prior_sha256=plan["files"]["prior"],
        )
        authorization.update(status="OPERATOR_AUTHORIZED", approved=True, gpu_authorized=True)
        envelope["authorization_sha256"] = sha256(native_bytes(authorization)).hexdigest()
        for filename, body in (("authorization.json", authorization), ("launch-envelope.json", envelope),
                               ("lease-claim.json", claim)):
            publish(self.control / filename, native_bytes(body))
        return launch_mounted(self, plan)


class Supervisor(visual.VisualSupervisor):
    modes = ("real",)
    build_plan = staticmethod(expected_plan)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        if verdict["status"] == "SUCCEEDED":
            try:
                for name in ("generation-projection.json", "terminal-commit.json", "release.json",
                             "host-decision.json", "telemetry.json", "private/raw-commit.json"):
                    artifact = output / name
                    require(artifact.resolve(strict=True) == artifact, "Ruta de respuesta no canónica")
                    bounded_file(artifact, os.geteuid(), limit=1024**2)
                packet = read(output.parent/"pending.json")
                require(packet["expected"] == expected, "Paquete de cierre de DQ-Pilot divergente")
                if "cuda_context_close" in packet["plan"]["files"]:
                    proof = json.loads(bounded_file(output/"cuda-close.json", os.geteuid(), limit=65536))
                    require(proof["operation_sha256"] == digest(expected)
                            and proof["device_reset_return_code"] == 0 and proof["before_ns"] < proof["after_ns"],
                            "Cierre propio de DQ-Pilot sin acreditar")
            except (OSError, ValueError, KeyError, TypeError):
                verdict = {"status": "FAILED", "stop_reason": "untrusted_worker_outputs"}
        return visual.VisualSupervisor._terminal(expected, verdict, observed, output)


class Adapter(HostAdapter):
    def _result(self, key, record, expected, terminal, port, cancelled):
        release = super()._result(key, record, expected, terminal, port, cancelled)
        if (release["status"] == "FAILED"
                and expected["input"]["request"].get("question_recovery", {}).get("version")
                in DIRECTED_OBSERVATION_VERSIONS):
            operation = terminal["operation_sha256"]
            try:
                decision = json.loads(bounded_file(self.state / operation / "decision.json", os.geteuid()))
                observed = decision["postflight"]
                if (decision["terminal"] == terminal
                        and terminal["evidence"]["postflight_sha256"] == digest(observed)
                        and observed["stop_reason"] is None and observed["timed_out"] is False
                        and observed["process"]["exit_code"] == 2 and observed["process"]["oom_killed"] is False
                        and observed["cuda_pids"] == [] and observed["resource_release_verified"] is True
                        and observed["worker_close_verified"] is True):
                    issue = native_rejection(
                        bounded_file(port.output / "terminal-commit.json", os.geteuid()),
                        bounded_file(port.output / "host-decision.json", os.geteuid()),
                        port.plan["request_sha256"],
                    )
                    if issue:
                        return {**release, "status": "INVALID_QUESTION", "question_issue": issue}
            except (OSError, ValueError, KeyError, TypeError):
                pass
        return release

    @staticmethod
    def project(terminal, port):
        from research.dq_pilot_flexible_v1 import split_interrogatives

        result = terminal["result"]
        main, *clarifications = split_interrogatives(result["question"])
        require(len(clarifications) <= 2 and main.endswith("?"), "Pregunta fuera de protocolo")
        return {"question": main, "clarifications": clarifications,
                "request_sha256": port.plan["request_sha256"]}
 
    def _operation(self, key, record, cancelled):
        scope = record["scope"]
        folder = self.packets / scope["native_operation_sha256"]
        require(folder.resolve(strict=True) == folder and folder.is_dir(), "Paquete nativo inaccesible")
        package = read(folder / "pending.json")
        expected, plan = package["expected"], package["plan"]
        require(scope["plan_sha256"] == digest(plan) and digest(expected) == scope["native_operation_sha256"]
                and expected["session_id"] == "dq-dev-b-flexible-" + expected["operation_id"]
                and expected["mode"] == "real" and scope["timeout_seconds"] == plan["timeout_seconds"] == TIMEOUT_SECONDS
                and plan == expected_plan(expected, files=plan["files"], image_id=None), "Plan DQ fuera del alcance")
        auth_bytes = (folder / "authorization.operator.json").read_bytes()
        require(sha256(auth_bytes).hexdigest() == scope["native_approval_sha256"], "Permiso nativo divergente")
        port = self.create_port(Port, key, record, expected, root=folder, expected=expected, plan=plan,
                                lease=self.lease, cancelled=cancelled, fingerprint=scope["mount_sha256"])
        supervisor = Supervisor(state=self.state, inbox=folder / "inbox", lease=self.lease, worker=port)
        return supervisor, port, expected, plan, json.loads(auth_bytes)
