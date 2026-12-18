#!/usr/bin/env python3
"""Enlace Qwen textual con StageLease único y vista PGX por operación."""

from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
from sys import argv, path as python_path, prefix
from time import monotonic_ns, sleep

SOURCE = Path(__file__).resolve()

if __name__ == "__main__":
    python_path[:0] = [argv[2], str(SOURCE.parents[1]), str(SOURCE.parent)]
    from src import tfg_phase0

    project_modules = str(SOURCE.parents[1] / "src/tfg_phase0")
    pending = json.loads((Path(argv[1]) / "pending.json").read_bytes())
    if "cartographic_fidelity" in pending["expected"]:
        tfg_phase0.__path__.insert(0, project_modules)
    else:
        tfg_phase0.__path__.append(project_modules)

from scripts import pgx_mount_worker as mounted, qwen_gb10_supervised_text as original
from scripts.f53_independent_runtime import publish_worker
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, bounded_file, decode, must


host, isolation = original.host, original.isolation
require, read, publish = original.require, original.read, original.publish
digest, native_bytes = original.digest, original.native_bytes


def visual_preflight_deadline(key, record, *, settings_path):
    """Acotar la sonda antes de reclamar StageLease, sin modificar la reserva."""
    from src.tfg_phase0.pgx_operational_registry import LAUNCH_RECORD_LIMIT
    from src.tfg_phase0.pgx_trajectory_scope import REFINEMENT_WINDOW_SECONDS

    reject = "PGX_DERIVATION_RESERVATION_DIVERGENT"
    settings = decode(bounded_file(settings_path, 0))
    scope = record["scope"]
    from src.tfg_phase0 import pgx_purpose as purpose
    authority = settings["derivation_authority_sha256"]
    if purpose.CAMPAIGN:
        from src.tfg_phase0.pgx_operational_registry import campaign_permission
        authority = campaign_permission(settings["derived_operations"], 0, authority, scope["session_id"], visual=True)
    must(key == digest(scope) and scope["profile"] == "vlm-batch"
         and record["approval"]["authority_sha256"] == authority, reject)
    path = Path(settings["derived_operations"]) / (key + ".launch.json")
    bundle = decode(bounded_file(path, 0, limit=LAUNCH_RECORD_LIMIT))
    issued, reservation = bundle["issued"], bundle["reservation"]
    must(issued["dispatch"] == record and reservation["issued_sha256"] == issued["sha256"]
         and all(row["sha256"] == digest({k: v for k, v in row.items() if k != "sha256"})
                 for row in (issued, reservation)), reject)
    start = datetime.fromisoformat(reservation["reserved_at"])
    end = min(start + timedelta(seconds=REFINEMENT_WINDOW_SECONDS),
              datetime.fromisoformat(record["approval"]["expires_at"]))
    # Margen entre la última muestra, la intención durable y el intermediario.
    # El lanzador vuelve a comprobar la ventana completa con su reloj.
    return end - timedelta(seconds=scope["timeout_seconds"] + 15)


def mounted_argv(document, fingerprint):
    namespaces = [os.readlink("/proc/self/ns/" + name) for name in ("mnt", *isolation.NAMESPACES)]
    profile = mounted.CUDA_PROFILE if mounted.load_plan(document, fingerprint)["devices"] else "rootlesskit"
    return ["/usr/bin/env", "-i", "PATH=/usr/bin:/bin", "/usr/bin/aa-exec", "-p", profile, "--",
            "/usr/bin/unshare", "--user", "--map-root-user", "--mount", "--net", "--ipc",
            "/usr/bin/python3", "-IB", str(Path(mounted.__file__).resolve()), str(document), fingerprint, *namespaces]


def launch_mounted(port, plan):
    if hasattr(port, "launcher"):
        return port.launch_registered(plan)
    command = mounted_argv(port.document, port.fingerprint)
    if "--mount-proc" in command and not port.supervised_close:
        command = port.supervised_command(command)
    host.command(
        "systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
        "--expand-environment=no", "--unit=" + port.unit, "--description=" + port.label,
        "--working-directory=/", "--property=KillMode=control-group", "--property=TimeoutStopSec=10s",
        "--property=Restart=no", "--property=UMask=0077", "--property=StandardInput=null",
        "--property=StandardError=inherit", "--property=StandardOutput=append:" + str(port.control / "worker.log"),
        "--property=RuntimeMaxSec=" + str(plan["timeout_seconds"]),
        "--property=MemoryMax=" + str(plan["cgroup_memory_max"]),
        *(("--property=MemorySwapMax=0",) if plan.get("memory_swap_max_bytes") == 0 else ()),
        *isolation.PROPERTIES, "--", *command,
    )
    row = host._unit(port.unit)
    identity = {"unit": port.unit, "invocation_id": row["InvocationID"], "pid": int(row["MainPID"]),
                "cgroup_path": row["ControlGroup"], "operation_sha256": plan["operation_sha256"]}
    original._owned(plan, identity)
    require(port._ours(identity)["ActiveState"] == "active"
            and host._cgroup(identity["pid"]) == identity["cgroup_path"], "Cgroup del worker divergente")
    return identity


def mounted_resources_clear(port):
    if host.ollama_models() or host._cuda_pids():
        return False
    if hasattr(port, "launcher"):
        return port.pipeline_absent()
    return host._unit(port.unit)["LoadState"] == "not-found" and host._other_pipeline_absent()


class MountedPort:
    """Verifica y lanza la vista de una operación ya ligada a StageLease."""

    mount_entry = SOURCE
    mount_arguments = ()

    def verify_view(self, plan):
        view = mounted.load_plan(self.document, self.fingerprint)
        require(view["operation_sha256"] == plan["operation_sha256"]
                and view["output"] == str(self.output)
                and view["root"] == str(self.packet / "mount-root")
                and view["gate"] == str(self.control / "armed")
                and view["python"] == str(self.python) and view["entry"] == str(self.mount_entry)
                and view["arguments"] == [str(self.packet), str(host.ROOT), *self.mount_arguments]
                and view["isolation"] == str(isolation.CODE)
                and view["isolation_sha256"] == sha256(isolation.CODE.read_bytes()).hexdigest()
                and set(view["devices"]) == mounted.DEVICES, "Vista Qwen fuera del perfil")
        return view

    def preflight(self, plan):
        self.verify_view(plan)
        return super().preflight(plan)

    def start(self, plan):
        self.verify_packet()
        self.verify_view(plan)
        owner = read(self.lease.owner)
        require(plan == self.plan and not self.cancelled.is_set()
                and owner["operation_sha256"] == plan["operation_sha256"]
                and owner["operation_id"] == plan["operation_id"]
                and mounted_resources_clear(self),
                "Recursos o StageLease divergentes al lanzar Qwen CUDA")
        self.control.mkdir(mode=0o700)
        self.output.mkdir(mode=0o700)
        (self.packet / "mount-root").mkdir(mode=0o700)
        publish(self.control / "lease-claim.json", native_bytes(owner))
        return launch_mounted(self, plan)


class Port(MountedPort, original.Port):
    def __init__(self, directory, expected, plan, *, lease, cancelled, fingerprint):
        super().__init__(directory, expected, plan, lease=lease, fetch_expected=lambda: expected, cancelled=cancelled)
        self.document = directory / "mount.json"
        self.fingerprint = fingerprint


class Supervisor(original.Supervisor):
    @staticmethod
    def _terminal(expected, verdict, observed, output):
        if verdict["status"] == "SUCCEEDED":
            try:
                for name in ("result.json", "worker-cuda.json"):
                    bounded_file(output / name, os.geteuid(), limit=1024**2)
                if expected.get("explicit_cuda_close"):
                    proof = original.read(output / "worker-cuda.json")["cuda_close"]
                    require(proof["device_reset_return_code"] == 0
                            and proof["before_ns"] < proof["after_ns"], "Cierre CUDA propio sin acreditar")
            except (OSError, ValueError):
                verdict = {"status": "FAILED", "stop_reason": "untrusted_worker_outputs"}
        return original.Supervisor._terminal(expected, verdict, observed, output)


class Adapter:
    def __init__(self, packets, state, expected_lease, outbox, *, port_factory=None, stability_monitor=None):
        self.packets, self.state, self.outbox = Path(packets), Path(state), Path(outbox)
        self.lease = (original.StageLease.for_host(Path(expected_lease)) if port_factory is None
                      else original.StageLease.for_provisioned_host(expected_lease))
        self.port_factory = port_factory
        self.stability_monitor = stability_monitor
        self.text_configurations = {original.CONFIGURATION}
        must(self.lease.root == Path(expected_lease), "PGX_STAGELEASE_DIVERGENT")
        info = self.outbox.lstat()
        must(self.outbox.is_dir() and self.outbox.resolve(strict=True) == self.outbox
             and info.st_uid == os.geteuid() and info.st_mode & 0o2000 and not info.st_mode & 0o027,
             "PGX_UNTRUSTED_OUTBOX")

    def create_port(self, port_type, key, record, native_expected, *args, **kwargs):
        if self.port_factory is None:
            return port_type(*args, **kwargs)
        return self.port_factory(port_type, key, record, native_expected, *args, **kwargs)

    def matches_session(self, profile, expected, scope):
        if self.port_factory is None:
            return expected["session_id"] == scope["session_id"]
        from src.tfg_phase0.pgx_native_session import bound_native_session

        return expected["session_id"] == bound_native_session(profile, expected, scope["session_id"])

    def refinement_packet(self, key, record, profile):
        from src.tfg_phase0.pgx_native_session import bound_native_session

        scope = record["scope"]
        operation = scope["native_operation_sha256"]
        folder = self.packets / operation
        must(scope["profile"] == profile and key == digest(scope)
             and folder.resolve(strict=True) == folder and folder.is_dir(), "PGX_REFINEMENT_PACKET_DIVERGENT")
        sealed = decode(bounded_file(folder / "pending.json", os.geteuid(), limit=1024**2))
        must(isinstance(sealed, dict) and sealed.keys() == {"expected", "plan"}, "PGX_REFINEMENT_PACKET_DIVERGENT")
        expected, plan = sealed["expected"], sealed["plan"]
        bound_native_session(profile, expected, scope["session_id"])
        must(digest(expected) == operation == plan["operation_sha256"]
             and digest(plan) == scope["plan_sha256"], "PGX_REFINEMENT_PLAN_DIVERGENT")
        authorization = bounded_file(folder / "authorization.operator.json", os.geteuid())
        must(sha256(authorization).hexdigest() == scope["native_approval_sha256"]
             and not (folder / "interactive-approval.json").exists(), "PGX_REFINEMENT_APPROVAL_DIVERGENT")
        return folder, expected, plan, decode(authorization)

    def _operation(self, key, record, cancelled):
        scope = record["scope"]
        folder = self.packets / scope["native_operation_sha256"]
        require(folder.resolve(strict=True) == folder and folder.is_dir(), "Paquete nativo inaccesible")
        sealed = read(folder / "pending.json")
        expected, plan = sealed["expected"], sealed["plan"]
        require(digest(plan) == scope["plan_sha256"] and digest(expected) == scope["native_operation_sha256"]
                and self.matches_session("qwen-text", expected, scope) and expected["mode"] == "real"
                and expected["configuration_sha256"] in self.text_configurations
                and plan["maximum_launches"] == 1 and plan["retries"] == 0
                and plan["timeout_seconds"] == scope["timeout_seconds"] == original.TIMEOUT
                and plan["cgroup_memory_max"] == original.MEMORY_MAX and "independent_runtime" in plan,
                "Plan Qwen nativo fuera del alcance")
        auth_bytes = (folder / "authorization.operator.json").read_bytes()
        require(sha256(auth_bytes).hexdigest() == scope["native_approval_sha256"], "Permiso nativo divergente")
        approval = json.loads(auth_bytes)
        require(not (folder / "interactive-approval.json").exists(), "Permiso interactivo ajeno a la operación")
        port = self.create_port(Port, key, record, expected, folder, expected, plan,
                                lease=self.lease, cancelled=cancelled, fingerprint=scope["mount_sha256"])
        supervisor = Supervisor(state=self.state, inbox=folder / "inbox", lease=self.lease, worker=port)
        return supervisor, port, expected, plan, approval

    def preflight(self, key, record, *, probe_launcher=False):
        from threading import Event

        _, port, expected, plan, approval = self._operation(key, record, Event())
        original.check_authorization(plan, approval["authorization"], approval["approved_sha256"],
                                     now=datetime.now(timezone.utc))
        port.verify_packet()
        port.verify_view(plan)
        proof = {"operation_sha256": key, "stagelease": str(self.lease.root), "native_plan_sha256": digest(plan)}
        if probe_launcher:
            must(self.port_factory is not None, "PGX_LAUNCH_PREFLIGHT_UNAVAILABLE")
            proof["launcher"] = port.launcher.preflight()
        return proof

    def preflight_transport(self, key, record):
        return self.preflight(key, record, probe_launcher=True)

    def run(self, key, record, cancelled):
        supervisor, port, expected, plan, approval = self._operation(key, record, cancelled)
        stability = nullcontext()
        if self.stability_monitor is not None:
            from backend.atlas_api.dialogue_passive_window import StabilityVeto, handoff_preflight

            # Una ruptura durante la sonda puede dejar la segunda espera sin
            # 60 s continuos. Solo se repite la observación antes del claim.
            deadline = None
            if record.get("scope", {}).get("profile") == "vlm-batch":
                must(len(argv) == 3 and argv[1] == "--config", "PGX_INVALID_CONFIG")
                deadline = visual_preflight_deadline(key, record, settings_path=Path(argv[2]))
                must(datetime.now(timezone.utc) < deadline, "PGX_TRAJECTORY_WINDOW_EXPIRED")
            stability = handoff_preflight(self.stability_monitor, supervisor, plan, approval["authorization"],
                                          cancelled, port.output.parent, window_attempts=3, wait_until=deadline)
        with stability:
            try:
                terminal = supervisor.run(expected, plan, authorization=approval["authorization"],
                                          approved_sha256=approval["approved_sha256"], output=port.output)
            except ValueError as error:
                if self.stability_monitor is None or not isinstance(error, StabilityVeto):
                    raise
                raise Denied("PGX_STABILITY_VETO") from error
        return self._result(key, record, expected, terminal, port, cancelled.is_set())

    def recover(self, key, record):
        from threading import Event

        supervisor, port, expected, plan, _ = self._operation(key, record, Event())
        state = self.state / digest(expected)
        if not (state / "identity.json").is_file():
            raise Denied("PGX_NATIVE_INVOCATION_UNVERIFIED")
        identity = read(state / "identity.json")
        original._owned(plan, identity)
        if not (state / "verdict.json").exists() and port._ours(identity)["MainPID"] != "0":
            # Tras reinicio solo se cierra la invocación registrada.
            port.stop(identity)
        terminal = supervisor.reconcile(expected, output=port.output)
        return self._result(key, record, expected, terminal, port, False)

    def _result(self, key, record, expected, terminal, port, cancelled):
        release = self._release(expected, terminal, cancelled)
        if release["status"] == "SUCCEEDED":
            projection = self.project(terminal, port)
            body = {**projection, "operation_sha256": key, "session_id": record["scope"]["session_id"],
                    "native_terminal_sha256": release["terminal_sha256"], "release_sha256": release["release_sha256"]}
            payload = native_bytes(body)
            fixed_file(self.outbox / (key + ".json"), payload, limit=1024**2)
            release["output_sha256"] = sha256(payload).hexdigest()
        return release

    @staticmethod
    def project(terminal, port):
        result = terminal["result"]
        projection = {"text": result["text"], "text_sha256": result["text_sha256"],
                      "prompt_version": result["prompt_version"]}
        if "format_proof" in result:
            projection.update(raw_output=result["raw_output"], producer=result["model"]["model_id"],
                              format_proof=result["format_proof"])
        return projection

    def _release(self, expected, terminal, cancelled):
        operation = digest(expected)
        receipt = self.lease.root / f"{operation}.release.json"
        release = read(receipt)
        owner = read(self.lease.owner) if self.lease.owner.exists() else None
        require(release["terminal_sha256"] == digest(terminal) and release["cgroup_state"] == "removed"
                and release["lease"]["operation_sha256"] == operation
                and (owner is None or owner["operation_sha256"] != operation), "Liberación de otro cgroup")
        status = terminal["status"]
        if cancelled and status == "FAILED":
            status = "CANCELLED"
        return {"status": status, "terminal_sha256": digest(terminal),
                "release_sha256": sha256(receipt.read_bytes()).hexdigest()}


def reset_own_cuda_context(*, monitor=None, operation_sha256=None):
    """Separar la última carga de la retirada del contexto bajo el mismo monitor."""
    import torch
    from scripts.pgx_cuda_context_close import reset_own_cuda_context as close

    # La generación ya terminó. El grupo, el límite de tiempo, los descriptores
    # y StageLease siguen bajo vigilancia durante todo este intervalo.
    torch.cuda.synchronize()
    start = monotonic_ns()
    sleep(1.2)
    receipt = close(monitor=monitor, operation_sha256=operation_sha256)
    return {**receipt, "synchronized_ns": start}


def worker(directory, native_runtime):
    # El UID del espacio aislado carece de entrada en passwd. Solo se usa el tmpfs de esta operación.
    os.environ["TORCHINDUCTOR_CACHE_DIR"] = "/tmp/atlas-torchinductor"
    from qwen_gb10_ats_text import generate
    from run_gb10_ats_probe import qwen_ats_probe
    from scripts.qwen_snapshot_verification import phase_resources

    sealed = read(directory / "pending.json")
    expected, plan = sealed["expected"], sealed["plan"]
    runtime = plan["independent_runtime"]
    require(native_runtime == host.ROOT and Path(prefix) == Path(runtime["python"]).parent.parent
            and all(version(name) == pin for name, pin in original.RUNTIME_VERSIONS.items())
            and expected["configuration_sha256"] in {original.CONFIGURATION, original.TEXT_PREFILL_CONFIGURATION}
            and plan == original.build(expected, files=original.text_assets(expected), image_id=None),
            "Paquete o intérprete Qwen textual divergentes")
    approval = read(directory / "authorization.operator.json")
    original.check_authorization(plan, approval["authorization"], approval["approved_sha256"],
                                 now=datetime.now(timezone.utc))
    control = directory / "dq56-control"
    claim, armed = read(control / "lease-claim.json"), read(control / "armed")
    key = digest(expected)
    group = host._cgroup(os.getpid())
    require(armed["operation_sha256"] == key == claim["operation_sha256"]
            and claim["authorization_sha256"] == approval["approved_sha256"]
            and claim["operation_id"] == expected["operation_id"]
            and armed["pid"] == os.getpid() and armed["cgroup_path"] == group
            and (Path("/sys/fs/cgroup") / group.lstrip("/") / "memory.max").read_text().strip() == str(original.MEMORY_MAX)
            and not host.monitored_ollama(control / "monitor.jsonl", key), "Qwen fuera de StageLease o cgroup")
    output = directory / "execution"
    phases = output / "phases"
    phases.mkdir(mode=0o700)
    sequence = 0

    def trace(phase, **details):
        nonlocal sequence
        sequence += 1
        publish_worker(phases / f"{sequence:02d}-{phase}.json", native_bytes({
            "phase": phase, "operation_sha256": key, "monotonic_ns": monotonic_ns(),
            "resources": phase_resources(), **details,
        }))

    origins = original.independent_runtime_checks().worker_origins
    origins(runtime)
    options = {}
    if "cartographic_fidelity" in expected:
        options["completion_receipt"] = lambda row: publish_worker(
            output / "qwen-completion.json", native_bytes({"operation_sha256": key, **row}),
        )
    proof = qwen_ats_probe(Path(expected["checkpoint"]), trace,
                           execute=lambda torch, model, tokenizer, mark:
                           generate(torch, model, tokenizer, expected, mark, **options))
    proof["independent_runtime"] = origins(runtime, required_packages=("torch", "transformers", "tokenizers", "safetensors"))
    inp, raw = expected["input"], proof["raw_output"]
    result = {key: expected[key] for key in ("stage", "session_id", "model")}
    result.update({key: inp[key] for key in ("description_sha256", "session_sha256", "transcript_sha256", "prompt_sha256")})
    result.update(text=raw.strip(), raw_output=raw, duration_ms=1000 * proof["generation_seconds"],
                  text_sha256=original.text_digest(raw.strip()), raw_output_sha256=original.text_digest(raw),
                  variant=inp["request"]["variant"], prompt_version=inp["request"]["prompt_version"])
    if "cartographic_fidelity" in expected:
        result["format_proof"] = proof["format_proof"]
    if expected.get("explicit_cuda_close"):
        proof["cuda_close"] = reset_own_cuda_context(monitor=control/"monitor.jsonl", operation_sha256=key)
    publish_worker(output / "result.json", native_bytes({"operation_sha256": key, "result": result}))
    publish_worker(output / "worker-cuda.json", native_bytes({
        **proof, "operation_sha256": key, "identity": armed, "device": "cuda", "result_sha256": digest(result),
    }))
    if expected.get("explicit_cuda_close"):
        # El supervisor conserva la vigilancia durante el cierre. La salida
        # directa evita callbacks de Python o CUDA tras destruir el contexto.
        sleep(1.2)
        os._exit(0)


if __name__ == "__main__":
    if argv[3:] == ["--verify-contextual-plan"]:
        expected, plan = pending["expected"], pending["plan"]
        require("cartographic_fidelity" in expected and plan == original.build(
            expected, files=original.text_assets(expected), image_id=None), "Plan contextual PGX divergente")
        print(digest(plan))
    else:
        require(not argv[3:], "Argumentos del worker PGX desconocidos")
        worker(Path(argv[1]).resolve(strict=True), Path(argv[2]).resolve(strict=True))
