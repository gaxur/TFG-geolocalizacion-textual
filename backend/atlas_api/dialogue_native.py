"""Planes nuevos para los tres puertos nativos del operador de DialogueVPR."""
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from functools import wraps
from inspect import signature
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, monotonic_ns
from uuid import uuid4

from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0 import dq_iterative_context
from src.tfg_phase0 import dq_recovery_policy
from src.tfg_phase0.dialogue_vpr_phase_trace import trace_receipt
from src.tfg_phase0.qwen_cartographic_blocks import operation_input
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion, excludes_photo

from .dialogue_h26 import (
    B10_OPERATION, CT2L_TEXT_LOADER, CT2L_TEXT_VALIDATION, H26_SESSION,
    Q1_PARALLEL_STOP_OPERATION, Q1_STOP_OPERATION, Q1_THP_STOP_OPERATION,
    validate_h26_prefill_profile,
)
from .dialogue_panel import ADAPTIVE_PROFILE, ProfileBPanel
from .dialogue_sessions import Conflict, atomic
from .dialogue_supervised import SupervisedStage, SupervisedWorkers, qwen_phases
from .dialogue_workers import StagePending, StageStopped, Terminal
from .settings import ROOT

from research import dq_pilot56_host as host
from research import dq_pilot53_supervisor as visual
from research import dq_supervised_ct2l as ct2l
from research import dq_supervised_qwen_cpu as qwen
from research.dq_pilot_gb10_runtime_v1 import concise_request_messages
from research.dq_pilot_e1_multivisual import ADAPTIVE_PROCESSOR
from research.dq_pilot_real_adapters_v1 import native_round_request
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_v1 import OPERATION, project_ct2l, validate_terminal
from research.dq_pilot_supervised_visual_v1 import project_question
from research.dq_pilot_flexible_v1 import split_interrogatives
from scripts.check_dq_pilot53_processor import processor_check
from scripts.prepare_dq_pilot52_visual import digest, file_digest, materialize_native, native_bytes, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME, prepare
from scripts.run_dq_cpu_resident import MEMORY_MAX, MIN_AVAILABLE, VARIANT, plan_builder
from scripts.run_dq_development_pair import DevelopmentPort, bound_assets
from scripts.run_dq_flexible_concise import preflight as visual_preflight, seal_expected
from scripts import dq56_host_close
from scripts.dq56_host_close import ClosingHostPort
from scripts.run_gb10_ats_probe import QWEN_MEMORY_MAX


SEQUENTIAL_GB10 = "gb10_ats_sequential"


def local_path(name, default):
    return Path(os.environ.get(name, default)).expanduser().resolve()


def independent_runtime(variable):
    path = os.getenv(variable)
    seal = os.getenv(variable + "_SHA256")
    require(not seal or path, f"Falta la ruta del entorno sellado {variable}")
    if not path:
        return None
    raw = Path(path).read_bytes()
    require(not seal or file_digest(raw) == seal, f"La huella del entorno independiente no coincide: {variable}")
    runtime = json.loads(raw)
    require(isinstance(runtime, dict) and runtime, f"Entorno independiente inválido: {variable}")
    return runtime


def audit_clip(state, receipt):
    interpreter = Path(os.environ.get("ATLAS_DIALOGUE_CLIP_PYTHON", ROOT / ".venv-cvgtext/bin/python")).expanduser()
    # Invoke the venv entry point. The resolved binary identifies it, but loses pyvenv.cfg on invocation.
    interpreter = ROOT / interpreter
    command = [
        str(interpreter), "-c",
        "import json, sys; from src.tfg_phase0.dialogue_text_blocks import audit_clip; "
        "print(json.dumps(audit_clip(json.load(sys.stdin))))",
    ]
    report = {
        "session_id": state["query_id"], "stage": f"E{len(state['events']) - 1}",
        "command": command, "interpreter": str(interpreter), "binary": None,
        "cwd": str(ROOT), "returncode": None, "stdout": "", "stderr": "",
    }
    started = monotonic()
    try:
        report["binary"] = str(interpreter.resolve(strict=True))
        result = subprocess.run(
            command, cwd=ROOT, input=json.dumps(state), text=True, capture_output=True, timeout=60,
        )
        report.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        if result.returncode:
            raise ValueError(f"El auditor CLIP terminó con código {result.returncode}")
        audit = json.loads(result.stdout)
        if (not isinstance(audit, dict) or audit.get("state_sha256") != blocks.digest(state)
                or audit.get("status") not in {"READY_FOR_CT2L", "BLOCKED_TEXT_BUDGET"}):
            raise ValueError("Respuesta del auditor CLIP divergente del estado textual")
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        if isinstance(error, subprocess.TimeoutExpired):
            for name in ("stdout", "stderr"):
                output = getattr(error, name)
                report[name] = output.decode("utf-8", errors="replace") if isinstance(output, bytes) else output or ""
        report.update(status="CLIP_AUDIT_FAILED", reason=str(error), duration_ms=(monotonic() - started) * 1000)
        atomic(receipt, report)
        raise StageStopped("CLIP_AUDIT_FAILED", str(error)) from error
    report.update(status=audit["status"], reason=None, duration_ms=(monotonic() - started) * 1000, result=audit)
    atomic(receipt, report)
    return audit


def snapshot_failures(proof, operation_sha, plan_sha):
    """Describe the decisions of the existing snapshot gate."""
    fields = {
        "host_available_below_threshold": ("host_available_bytes", {"minimum": visual.POLICY.minimum_host_available_bytes}),
        "host_memory_unstable": ("host_available_spread_bytes", {"maximum": visual.POLICY.maximum_available_spread_bytes}),
        "memory_psi_high_or_unverified": ("memory_psi_avg10", {"exclusive_maximum": visual.POLICY.maximum_psi_avg10}),
        "foreign_cuda_processes": ("foreign_cuda_processes", []),
        "ollama_resident_or_unverified": ("ollama_models", []),
        "active_swap_reclaim_or_oom": ("blocking_vmstat_deltas", {}),
        "disk_free_below_threshold": ("disk_free_bytes", {"minimum": visual.POLICY.minimum_disk_free_bytes}),
    }
    observed = []
    missing = sorted({key for key, _ in fields.values()} - proof.keys())
    if missing:
        observed.append(("snapshot_fields", missing, []))
    samples = proof.get("samples", [])
    if len(samples) != 5:
        observed.append(("snapshot_sample_count", len(samples), 5))
    for criterion in visual.evaluate_resource_guard(proof, visual.POLICY):
        key, threshold = fields[criterion]
        observed.append((criterion, proof.get(key), threshold))
    for key, expected in (("foreign_cuda_processes", []), ("ollama_models", []),
                          ("exclusive_pipeline_checked", True), ("expected_operation_sha256", operation_sha),
                          ("verified_plan_sha256", plan_sha)):
        value = proof.get(key)
        if value != expected and not any(fields.get(check, (None,))[0] == key for check, _, _ in observed):
            observed.append((key, value, expected))
    return observed


class PreflightDiagnostics:
    def __init__(self, lease, phase):
        self.lease = lease
        self.phase = phase
        self.samples = []
        self.failures = []
        self.cgroup = {}
        self.operation_sha = None
        self.plan_sha = None
        self.check = "prepare_sealed_stage"

    def bind(self, plan, operation_sha):
        self.operation_sha = operation_sha
        self.plan_sha = digest(plan)

    def observe(self, criterion, observed, threshold, sample, reason=None):
        now = datetime.now(timezone.utc)
        if criterion == "sample":
            stamp = sample.get("monotonic_ns")
            measured = now - timedelta(microseconds=(monotonic_ns() - stamp) / 1000) if type(stamp) is int else now
            self.samples.append({**sample, "observed_at_utc": measured.isoformat()})
        elif criterion == "cgroup":
            self.cgroup.update({**sample, "observed_at_utc": now.isoformat()})
        else:
            self.failures.append({"criterion": criterion, "observed": observed, "threshold": threshold,
                                  "reason": reason or criterion, "observed_at_utc": now.isoformat()})

    def inspect_proof(self, proof):
        try:
            if not self.samples:
                for sample in proof.get("samples", []):
                    self.observe("sample", None, None, sample)
            failures = snapshot_failures(proof, self.operation_sha, self.plan_sha)
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as error:
            self.observe("snapshot_format", type(proof).__name__, "telemetría válida", None, str(error))
            return
        for criterion, observed, threshold in failures:
            self.observe(criterion, observed, threshold, None)

    def measure(self, code, detail):
        if not self.failures:
            self.observe(self.check, detail, "comprobación conforme", None, detail)
        now = datetime.now(timezone.utc).isoformat()
        resources = {"observed_at_utc": now, "host_available_bytes": None, "memory_psi_avg10": None}
        try:
            sample = host.ProcSampleProvider().sample(target_pid=None, stage=None)
            resources.update({key: sample[key] for key in ("host_available_bytes", "memory_psi_avg10")})
        except (OSError, ValueError, KeyError, IndexError) as error:
            resources["observation_error"] = str(error)
        claim = self.lease.root / f"{self.operation_sha}.claim.json" if self.operation_sha else None
        return {"code": code, "detail": detail, "phase": self.phase, "observed_at_utc": now,
                "operation_sha256": self.operation_sha, "plan_sha256": self.plan_sha,
                "failures": self.failures, "samples": self.samples, "host_at_rejection": resources,
                "stage_lease": {"observed_at_utc": now, "owner_present": self.lease.owner.exists(),
                                "operation_claim_present": claim.exists() if claim else None},
                "cgroup": {"controllers_observed_at_utc": now, **self.cgroup,
                           "v2_controllers_available": (host.CGROUPS / "cgroup.controllers").is_file()}}

    def call(self, preflight, plan):
        self.check = "worker_preflight"
        options = {"observe": self.observe} if "observe" in signature(preflight).parameters else {}
        return preflight(plan, **options)


def record_live_preflight(lease, port, root):
    """Conservar la evidencia de la segunda sonda que ejecuta el supervisor."""
    preflight = port.preflight

    @wraps(preflight)
    def checked(plan):
        diagnostics = PreflightDiagnostics(lease, "live")
        diagnostics.bind(plan, plan["operation_sha256"])
        try:
            proof = diagnostics.call(preflight, plan)
        except (ValueError, OSError, KeyError, RuntimeError, subprocess.SubprocessError, TypeError) as error:
            atomic(root / "live-preflight-error.json", diagnostics.measure("PREFLIGHT_FAILED", str(error)))
            raise
        diagnostics.inspect_proof(proof)
        if diagnostics.failures:
            atomic(root / "live-preflight-error.json", diagnostics.measure("PREFLIGHT_FAILED", "Preflight no conforme"))
        return proof

    port.preflight = checked


class NativeVisualPort(DevelopmentPort):
    def extra_assets(self):
        return visual_assets(self.packet.parent)

    def preflight(self, plan):
        from research import dq_pilot_gb10_runtime_v1 as runtime_module
        from scripts import run_dq_cpu_resident as cpu_launcher

        root = Path(os.environ["ATLAS_DIALOGUE_NATIVE_ROOT"]).resolve(strict=True)
        paths = {
            "cpu_launcher": Path(cpu_launcher.__file__).resolve(),
            "cpu_worker": self.extra_assets()["cpu_worker"].resolve(),
            "runtime_implementation": Path(runtime_module.__file__).resolve(),
            "host_adapter": host.HOST_CODE,
            "supervisor": Path(visual.__file__).resolve(),
        }
        require(root == host.ROOT and all(path.is_relative_to(root) for path in paths.values()),
                "El supervisor no utiliza el runtime configurado")
        files = {name: {"path": str(path), "sha256": file_digest(path.read_bytes())}
                 for name, path in paths.items()}
        require(all(row["sha256"] == plan["files"][name] for name, row in files.items()),
                "El runtime efectivo no coincide con el plan sellado")
        proof = super().preflight(plan)
        model = read(self.packet / "normalized-runtime.json")["model"]
        proof["runtime_binding"] = {
            "pid": os.getpid(), "runtime_root": str(root), "files": files,
            "execution_variant": plan["execution_variant"], "checkpoint": str(self.checkpoint),
            "revision": model["revision"], "dtype": model["dtype"], "attention": model["attention"],
        }
        return proof

    def _monitor_memory(self, identity, *, exited=False):
        if self.cancelled.is_set() and not exited:
            (self.control / "cancel.requested").touch()
        return super()._monitor_memory(identity, exited=exited)


class SequentialVisualPort(ClosingHostPort):
    @staticmethod
    def extra_assets():
        from scripts.dq_gb10_sequential_backend import source_files

        return {**source_files(host.ROOT), "mvp_launcher": Path(__file__).resolve(),
                "host_close_monitor": Path(dq56_host_close.__file__).resolve()}

    def closing_sample(self, identity, *, exited):
        if not exited and self.cancelled.is_set():
            raise InterruptedError("Operación cancelada")
        return super().closing_sample(identity, exited=exited)


def sequential_plan(expected, *, files, image_id):
    from scripts.dq_gb10_sequential_backend import PROFILE, TIMEOUT_SECONDS, source_files, validate_request

    validate_request(expected["input"]["request"])
    require(image_id is None and expected["mode"] == "real"
            and {*source_files(host.ROOT), "mvp_launcher", "host_close_monitor"} <= files.keys(),
            "El perfil GB10 secuencial requiere DQ56 y fuentes selladas")
    return {**visual.launch_plan(expected, files=files, image_id=image_id),
            "execution_variant": PROFILE, "timeout_seconds": TIMEOUT_SECONDS,
            "cgroup_memory_max": QWEN_MEMORY_MAX}


def visual_assets(root):
    files = {
        **bound_assets(root),
        "mvp_launcher": Path(__file__).resolve(),
        "abstention_contract": host.ROOT / "src/tfg_phase0/dq_flexible_abstention.py",
        "cpu_parallelism_helper": host.ROOT / "scripts/qwen_cpu_parallelism.py",
    }
    trace = host.ROOT / "src/tfg_phase0/dialogue_vpr_phase_trace.py"
    if trace.is_file():
        files["phase_trace"] = trace
    return files


class NativeWorkers(SupervisedWorkers):
    flexible_units_only = True

    def __init__(self, root, *, external_acquisition=False, protected_dispatch=False):
        self.root = root.parent / "operations"
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.lease = None if protected_dispatch else StageLease.for_host()
        self.text_profile = os.getenv("ATLAS_QWEN_TEXT_PROFILE", "cpu")
        if self.text_profile not in {"cpu", "gb10_ats", "gb10_ats_contextual"}:
            raise ValueError("Perfil de Qwen textual desconocido")
        self.cartographic_fidelity = self.text_profile == "gb10_ats_contextual"
        default_units_prompt = (blocks.SEGMENTED_UNITS_PROMPT_VERSION if self.cartographic_fidelity
                                else blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION)
        self.qwen_units_prompt_version = os.getenv("ATLAS_QWEN_UNITS_PROMPT", default_units_prompt)
        if (self.qwen_units_prompt_version not in blocks.TEXT_ONLY_UNITS_PROMPT_VERSIONS
                or (self.qwen_units_prompt_version in {blocks.SEGMENTED_UNITS_PROMPT_VERSION, blocks.GROUNDED_UNITS_PROMPT_VERSION}
                    and not self.cartographic_fidelity)):
            raise ValueError("El prompt textual segmentado requiere el perfil contextual de Qwen")
        mlp_tokens = os.getenv("ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS")
        if mlp_tokens is not None and (mlp_tokens != "256" or not self.cartographic_fidelity):
            raise ValueError("Los bloques MLP de Qwen requieren el perfil contextual de 256 posiciones")
        self.text_prefill_mlp_tokens = int(mlp_tokens) if mlp_tokens is not None else None
        self.question_profile = os.getenv("ATLAS_DQ_PILOT_PROFILE", "cpu")
        self.compact_history = os.getenv("ATLAS_DQ_COMPACT_HISTORY", "false") == "true"
        self.question_recovery_policy = os.getenv("ATLAS_DQ_RECOVERY_POLICY")
        if self.question_recovery_policy not in (None, *dq_recovery_policy.VERSIONS):
            raise ValueError("Política de recuperación de preguntas desconocida")
        if self.question_recovery_policy and self.question_profile != SEQUENTIAL_GB10:
            raise ValueError("La recuperación de preguntas requiere DQ-Pilot GB10 secuencial")
        if self.question_recovery_policy:
            for name in ("dq_iterative_context.py", "dq_recovery_policy.py"):
                deployed = host.ROOT / "src/tfg_phase0" / name
                local = ROOT / "src/tfg_phase0" / name
                require(deployed.is_file() and deployed.read_bytes() == local.read_bytes(),
                        "La política de preguntas del worker diverge del controlador")
        self.dq_runtime = independent_runtime("ATLAS_DQ_INDEPENDENT_RUNTIME")
        if self.dq_runtime and (self.question_profile != SEQUENTIAL_GB10
                                or "independent" not in signature(host.runtime_receipt).parameters):
            raise ValueError("El intérprete DQ-Pilot independiente requiere un runtime secuencial preparado")
        if self.question_profile not in {"cpu", SEQUENTIAL_GB10}:
            raise ValueError("Perfil de DQ-Pilot desconocido")
        if self.compact_history and self.question_profile != SEQUENTIAL_GB10:
            raise ValueError("El historial compacto requiere el perfil DQ-Pilot GB10 secuencial")
        if self.question_profile == SEQUENTIAL_GB10:
            from research.dq_pilot_gb10_runtime_v1 import validate_authorization
            from scripts.dq_gb10_sequential_backend import source_files

            sources = source_files(host.ROOT)
            require("ats_sequential" in signature(validate_authorization).parameters
                    and all(path.is_file() for path in sources.values())
                    and (not self.compact_history or "exact_question_repetition" in sources),
                    "Faltan fuentes selladas del perfil DQ-Pilot secuencial")
            if self.question_recovery_policy in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS:
                deployed = sources.get("exact_question_repetition")
                local = ROOT / "scripts/dq_exact_question_repetition.py"
                require(deployed is not None and deployed.read_bytes() == local.read_bytes(),
                        "El decodificador de la política v8 diverge del controlador")
        exclusion_path = os.getenv("ATLAS_PRIVATE_PHOTO_EXCLUSION")
        exclusion_sha = os.getenv("ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256")
        require(bool(exclusion_path) == bool(exclusion_sha), "Falta la ruta o huella de exclusión fotográfica")
        self.photo_exclusions = PhotoExclusion.load(exclusion_path, exclusion_sha) if exclusion_path else None
        if external_acquisition:
            self.inventory, inventory, cache = None, {"images": []}, None
        else:
            self.inventory = local_path(
                "ATLAS_DIALOGUE_MAPILLARY_INVENTORY",
                ROOT / "results/generated/mapillary/d004-buffer100m/inventory.json",
            )
            inventory = read(self.inventory)
            cache = local_path("ATLAS_DIALOGUE_MAPILLARY_CACHE", ROOT / "data/cache/mapillary/images")
        super().__init__(self.prepare_stage, ProfileBPanel(inventory, cache, self.root / "panels",
                                                         exclusions=self.photo_exclusions))
        self.audit = self.audit_text

    def audit_text(self, state):
        directory = self.root.parent / "text-audits" / state["query_id"]
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        return audit_clip(state, directory / f"{uuid4()}.json")

    def review_text(self, operation, proposal, *, mode, directed=False):
        root = self.root / operation["operation_id"]
        request = root / "text-review.request.json"
        review = root / "text-review.json"
        if directed and review.is_file():
            return read(review)
        if not directed or not request.exists():
            state = read(root / "pending.json")["expected"]["input"]["state"]
            admission = blocks.operational_admission(state, proposal, mode=mode)
            if admission is not None:
                receipt = root / "text-admission.json"
                if receipt.is_file():
                    require(read(receipt) == admission, "Admisión operativa persistida divergente")
                else:
                    atomic(receipt, admission)
                if admission["decision"] == "admitted":
                    return admission
                if admission["decision"] == "detected_conflict":
                    raise StageStopped("TEXT_CONFLICT", admission["reason"])
                if admission["reason"] == "ambiguous_reference_or_answer":
                    raise StageStopped("TEXT_CLARIFICATION_NEEDED", admission["reason"])
            if not directed:
                reason = (admission or {}).get("reason") or "La propuesta queda fuera de la admisión textual local"
                raise StageStopped("INVALID_TEXT", reason)
            request_body = {"operation_id": operation["operation_id"],
                            "proposal_sha256": blocks.digest(proposal), "proposal": proposal}
            if admission is not None:
                request_body["admission_assessment"] = admission
            text_only = proposal["origin"].get("prompt_version") in blocks.TEXT_ONLY_UNITS_PROMPT_VERSIONS
            if text_only:
                request_body["update_review"] = {
                    "update_kind": ["append", "explicit_correction"],
                    "active_units": {key: {"text": text, "sha256": blocks.text_digest(text)}
                                     for key, text in blocks.active_units(state).items()},
                    "requires_resolved_conflicts_and_referents": True,
                }
            if text_only or any(unit["replaces"] for row in proposal["output"] for unit in row["units"]):
                request_body["replacement_review"] = {
                    "required": "explicit_correction" if text_only else True, "key": "turn.unit",
                    "fields": ["answer_excerpt", "targets", "explicit_correction",
                               "uncontradicted_facts_preserved", "justification"],
                    "target_values": "SHA-256 of the active unit text",
                }
            atomic(request, request_body)
        raise StagePending("awaiting_text_review", review)

    def reconciled_qwen_e0_terminal(self, record, payload):
        """Read an already completed CPU E0 from the supervisor's sealed receipts."""
        operation = record["operation"]
        root = self.root / operation["operation_id"]
        try:
            packet = read(root / "pending.json")
            expected, plan = packet["expected"], packet["plan"]
            operation_sha = digest(expected)
            qwen.check_expected(expected)
            expected_input = operation_input(payload["state"], payload["turns"], arm="common")
            require(expected["operation_id"] == operation["operation_id"]
                    and expected["session_id"] == f"dq-iterative-{operation['session_id']}"
                    and expected["stage"] == "E0" and expected["component"] == "qwen"
                    and expected["configuration_sha256"] == qwen.CONFIG_SHA256
                    and expected["input"] == expected_input and blocks.digest(payload) == operation["input_sha256"]
                    and qwen.launch_plan(expected, files=plan["files"], image_id=plan["image_id"]) == plan,
                    "Operación Qwen E0 reconciliada divergente")
            scope = record["approval_scope"]
            require(scope == read(root / "authorization.request.json")
                    and scope["operation_sha256"] == operation_sha and scope["plan_sha256"] == digest(plan)
                    and scope["preflight_sha256"] == file_digest((root / "preflight.json").read_bytes()),
                    "Autorización de Qwen E0 divergente")
            decision = read(root / "state" / operation_sha / "decision.json")
            native, postflight = decision["terminal"], decision["postflight"]
            validate_terminal(expected, native)
            require(native["status"] == "SUCCEEDED"
                    and native == read(root / "inbox" / "terminals" / f"{operation['operation_id']}.json"),
                    "Terminal satisfactorio de Qwen E0 ausente")
            receipt = read(self.lease.root / f"{operation_sha}.release.json")
            claim = read(self.lease.root / f"{operation_sha}.claim.json")
            approval = read(root / "authorization.operator.json")
            require(receipt["lease"] == claim and claim["operation_id"] == operation["operation_id"]
                    and claim["operation_sha256"] == operation_sha
                    and claim["authorization_sha256"] == approval["approved_sha256"]
                    and receipt["terminal_sha256"] == digest(native)
                    and receipt["postflight_sha256"] == native["evidence"]["postflight_sha256"] == digest(postflight)
                    and receipt["execution_id"] == native["process"]["execution_id"]
                    and receipt["cgroup_state"] == "removed",
                    "Liberación reconciliada de Qwen E0 divergente")
            evidence = read(root / "execution" / "worker-cpu.json")
            require(evidence["possible_truncation"] is False
                    and digest(evidence) == native["evidence"]["worker_release_sha256"],
                    "Evidencia nativa de Qwen E0 divergente")
            return asdict(Terminal(**operation, status="SUCCEEDED", released=True,
                result={"raw_output": native["result"]["raw_output"], "producer": qwen.BLOCK_MODEL["model_id"]},
                telemetry={"supervisor_terminal": native, "postflight": postflight,
                           "phases": qwen_phases(root / "execution", operation_sha)}))
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise Conflict(str(error)) from error

    def verify_qwen_e0_release(self, record):
        operation = record["operation"]
        root = self.root / operation["operation_id"]
        try:
            expected = read(root / "pending.json")["expected"]
            operation_sha = digest(expected)
            terminal = record["terminal"]["telemetry"]["supervisor_terminal"]
            validate_terminal(expected, terminal)
            release = terminal["release"]
            require(expected["operation_id"] == operation["operation_id"]
                    and expected["session_id"] == f"dq-iterative-{operation['session_id']}"
                    and expected["stage"] == "E0" and expected["component"] == "qwen"
                    and terminal["status"] == "STOPPED_MEMORY",
                    "Terminal de Qwen E0 divergente")
            with self.lease._guard(reject_busy=True):
                require(not self.lease.owner.exists(), "StageLease ocupado")
                claim = read(self.lease.root / f"{operation_sha}.claim.json")
                receipt = read(self.lease.root / f"{operation_sha}.release.json")
                require(claim["operation_id"] == operation["operation_id"]
                        and claim["operation_sha256"] == operation_sha and receipt["lease"] == claim
                        and receipt["terminal_sha256"] == digest(terminal)
                        and receipt["cgroup_state"] == "removed",
                        "Recibo durable de liberación de Qwen E0 divergente")
                if record["terminal"]["released"] is True:
                    require(all(release[key] is True for key in ("verified", "worker_released", "cuda_released"))
                            and receipt["postflight_sha256"] == terminal["evidence"]["postflight_sha256"],
                            "Postflight inicial de Qwen E0 no acreditado")
                else:
                    self.verify_reconciled_qwen_release(root, operation_sha, terminal, claim, receipt)
                active_containers = host.command("docker", "ps", "--quiet",
                                                 "--filter", "label=atlas.dq.operation-sha256")
                require(not active_containers.strip() and host._other_pipeline_absent(),
                        "Hay workers residuales del pipeline")
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
            raise Conflict(str(error)) from error

    def verify_retrieval_e0_recovery(self, session, payload):
        *previous, accepted, failed = session["workers"]
        operation = accepted["operation"]
        sid = session["id"]
        try:
            state = blocks.begin_cartographic(sid, session["description"])
            request = blocks.cartographic_request(state, [], arm="common")
            terminal = self.reconciled_qwen_e0_terminal(accepted, {"state": state, "turns": [], "request": request})
            require(terminal == accepted["terminal"], "Terminal Qwen E0 persistido divergente")
            recent = session["text_proposals"][0]
            admission = read(self.root / operation["operation_id"] / "text-admission.json")
            output = terminal["result"]
            proposal = blocks.cartographic_proposal(state, [], request, raw_output=output["raw_output"],
                                                    producer=output["producer"])
            require(proposal == recent["proposal"] and session["admission_policy"] == "general" and admission == recent["review"]
                    and admission.get("decision") == "admitted"
                    and admission == blocks.operational_admission(state, recent["proposal"], mode="general")
                    and blocks.accept(state, recent["proposal"], admission, arm="common") == session["text_state"]
                    and payload["reserve_size"] == 50, "Interpretación E0 admitida o reserva divergente")
            query = payload["query"]
            audit_root = self.root.parent / "text-audits" / sid
            require(any(audit.get("session_id") == sid and audit.get("stage") == "E0"
                        and audit.get("returncode") == 0 and audit.get("status") == "READY_FOR_CT2L"
                        and audit.get("result") == query for audit in
                        (read(path) for path in sorted(audit_root.glob("*.json"))))
                    and query["state_sha256"] == blocks.digest(session["text_state"])
                    and query["text_sha256"] == blocks.text_digest(query["text"])
                    and query["context_positions"] == blocks.CONTEXT_LENGTH
                    and 0 < query["accumulated"]["positions"] <= blocks.CONTEXT_LENGTH,
                    "Recibo CLIP de E0 ausente o divergente")

            prior_id = failed["operation"]["operation_id"]
            prior = read(self.root / prior_id / "pending.json")
            expected, plan = prior["expected"], prior["plan"]
            inp = expected["input"]
            require(expected["operation_id"] == prior_id and expected["session_id"] == f"dq-iterative-{sid}"
                    and expected["stage"] == "E0" and inp["text"] == query["text"]
                    and all(inp[key] == payload[key] for key in (
                        "qwen_terminal_sha256", "interpretation_sha256", "description_sha256",
                    )) and ct2l.launch_plan(expected, files=plan["files"], image_id=plan["image_id"]) == plan,
                    "Plan CT2L E0 anterior divergente")
            with self.lease._guard(reject_busy=True):
                operation_sha = digest(expected)
                require(not self.lease.owner.exists(), "StageLease ocupado o sin liberación acreditada")
                if failed["status"] == "STOPPED_MEMORY":
                    self.verify_h26_ct2l_stop(sid, failed, expected, plan)
                else:
                    require(not any((self.lease.root / f"{operation_sha}.{suffix}.json").exists()
                                    for suffix in ("claim", "execution", "release")),
                            "La operación CT2L anterior tiene registros de ejecución")
                release = terminal["telemetry"]["postflight"]["dq_post_exit"]
                require(not (host.CGROUPS / release["cgroup_path"].lstrip("/")).exists(),
                        "El cgroup de Qwen E0 sigue presente")
                active = host.command("docker", "ps", "--quiet", "--filter", "label=atlas.dq.operation-sha256")
                require(not active.strip() and host._other_pipeline_absent(), "Hay workers residuales del pipeline")
            for record in previous:
                if not record["terminal"]["released"]:
                    self.verify_qwen_e0_release(record)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
            raise Conflict(str(error)) from error

    def verify_h26_ct2l_stop(self, session_id, failed, expected, plan):
        operation_sha = digest(expected)
        root = self.root / B10_OPERATION
        require(session_id == H26_SESSION and expected["operation_id"] == B10_OPERATION
                and failed["terminal"]["released"] is True, "Parada CT2L fuera de B-10")
        decision = read(root / "state" / operation_sha / "decision.json")
        native, postflight = decision["terminal"], decision["postflight"]
        validate_terminal(expected, native)
        claim = read(self.lease.root / f"{operation_sha}.claim.json")
        release = read(self.lease.root / f"{operation_sha}.release.json")
        exit_proof = postflight["dq_post_exit"]
        require(native["status"] == "STOPPED_MEMORY"
                and native == failed["terminal"]["telemetry"]["supervisor_terminal"]
                and native == read(root / "inbox" / "terminals" / f"{B10_OPERATION}.json")
                and release["lease"] == claim and claim["operation_id"] == B10_OPERATION
                and release["terminal_sha256"] == digest(native)
                and release["postflight_sha256"] == native["evidence"]["postflight_sha256"] == digest(postflight)
                and release["execution_id"] == exit_proof["container_id"] == native["process"]["execution_id"]
                and release["cgroup_state"] == exit_proof["cgroup_state"] == "removed"
                and not (host.CGROUPS / exit_proof["cgroup_path"].lstrip("/")).exists()
                and not postflight["cuda_pids"]
                and all(native["release"][key] for key in ("verified", "worker_released", "cuda_released")),
                "Liberación de CrossText2Loc E0 no acreditada")
        assets = {
            "retrieval": ct2l.ROOT / "src/tfg_phase0/crosstext2loc_runtime.py",
            "worker": ct2l.WORKER,
            "adapter": Path(ct2l.__file__),
        }
        hashes = {name: ct2l.sha(path) for name, path in assets.items()}
        validation = read(self.root.parent / CT2L_TEXT_VALIDATION)
        require(validation["status"] == "PASS_TEXT_TRANSFER_EQUIVALENCE"
                and validation["loader"] == CT2L_TEXT_LOADER and validation["source_sha256"] == hashes
                and hashes["retrieval"] != plan["files"]["retrieval"]
                and validation["visual_transfer_bytes_avoided"] > 0,
                "Validación o runtime de la intervención B-10 divergente")

    def verify_h26_question_stop(self, session, validation):
        prior_id = session["workers"][-1]["operation"]["operation_id"]
        root = self.root / prior_id
        try:
            packet = read(root / "pending.json")
            expected, plan = packet["expected"], packet["plan"]
            operation_sha = digest(expected)
            require(prior_id in {Q1_STOP_OPERATION, Q1_THP_STOP_OPERATION, Q1_PARALLEL_STOP_OPERATION}
                    and expected["operation_id"] == prior_id and expected["component"] == "dq_pilot"
                    and expected["input"]["request"]["query_id"] == f"{H26_SESSION}-E0"
                    and expected["input"]["ranking_sha256"] == digest(session["rankings"][0]["ranking"]["native_ranking"]),
                    "La operación DQ-Pilot no corresponde al ranking E0 persistido")
            decision = read(root / "state" / operation_sha / "decision.json")
            native, postflight = decision["terminal"], decision["postflight"]
            validate_terminal(expected, native)
            exit_proof = postflight["dq_post_exit"]
            with self.lease._guard(reject_busy=True):
                claim = read(self.lease.root / f"{operation_sha}.claim.json")
                release = read(self.lease.root / f"{operation_sha}.release.json")
                require(not self.lease.owner.exists() and native["status"] == "STOPPED_MEMORY"
                        and native == session["workers"][-1]["terminal"]["telemetry"]["supervisor_terminal"]
                        and native == read(root / "inbox" / "terminals" / f"{prior_id}.json")
                        and release["lease"] == claim and claim["operation_id"] == prior_id
                        and release["terminal_sha256"] == digest(native)
                        and release["postflight_sha256"] == native["evidence"]["postflight_sha256"] == digest(postflight)
                        and release["execution_id"] == exit_proof["invocation_id"] == native["process"]["execution_id"]
                        and release["cgroup_state"] == exit_proof["cgroup_state"] == "removed"
                        and not (host.CGROUPS / exit_proof["cgroup_path"].lstrip("/")).exists()
                        and not postflight["cuda_pids"]
                        and all(native["release"][key] for key in ("verified", "worker_released", "cuda_released")),
                        "Liberación de DQ-Pilot Q1 no acreditada")
            worker = host.ROOT / "scripts/run_dq_cpu_worker.py"
            worker_sha = file_digest(worker.read_bytes())
            require(worker_sha != plan["files"]["cpu_worker"], "La intervención no cambia el worker")
            if prior_id == Q1_STOP_OPERATION:
                require(validation == dict(status="PASS_WORKER_THP_DISABLED", worker_sha256=worker_sha),
                        "La intervención THP no corresponde al worker efectivo")
            elif prior_id == Q1_THP_STOP_OPERATION:
                from scripts.qwen_cpu_parallelism import PARALLELISM
                require(validation == dict(status="PASS_DQ_CPU_PARALLELISM", worker_sha256=worker_sha,
                            parallelism=PARALLELISM,
                            helper_sha256=file_digest((host.ROOT / "scripts/qwen_cpu_parallelism.py").read_bytes()),
                            runtime_sha256=file_digest((host.ROOT / "research/dq_pilot_gb10_runtime_v1.py").read_bytes())),
                        "El perfil de paralelismo no corresponde al worker efectivo")
            else:
                validate_h26_prefill_profile(
                    self.root.parent, validation, worker_sha,
                    file_digest((host.ROOT / "research/dq_pilot_gb10_runtime_v1.py").read_bytes()),
                    file_digest((host.ROOT / "scripts/qwen_cpu_parallelism.py").read_bytes()),
                )
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
            raise Conflict(str(error)) from error

    def verify_reconciled_qwen_release(self, root, operation_sha, terminal, claim, receipt):
        state = root / "state" / operation_sha
        original = read(state / "decision.json")
        proof = read(state / "recovery-release.json")
        execution = read(self.lease.root / f"{operation_sha}.execution.json")
        process = proof["process"]
        exit_proof = proof["dq_post_exit"]
        cgroup = host.CGROUPS / execution["cgroup_path"].lstrip("/")
        require(original["terminal"] == terminal
                and digest(original["postflight"]) == terminal["evidence"]["postflight_sha256"]
                and original["postflight"]["resource_release_verified"] is False
                and proof["contract_version"] == original["postflight"]["contract_version"]
                and proof["stop_reason"] == "release_reconciliation"
                and proof["lease_operation_sha256"] == operation_sha
                and proof["policy_sha256"] == terminal["release"]["policy_sha256"]
                and proof["exclusive_lease_verified"] is True
                and proof["resource_release_verified"] is True and proof["worker_close_verified"] is True
                and proof["cuda_pids"] == [] and digest(proof) == receipt["postflight_sha256"]
                and process["terminated"] is True and process["running"] is False
                and process["restarting"] is False and type(process["pid"]) is int and process["pid"] == 0
                and process["execution_id"] == execution["execution_id"] == receipt["execution_id"]
                == exit_proof["container_id"] == terminal["process"]["execution_id"]
                and execution["lease_id"] == claim["lease_id"]
                and exit_proof["cgroup_state"] == "removed"
                and exit_proof["cgroup_path"] == execution["cgroup_path"]
                and exit_proof["host_snapshot_sha256"] == digest(proof["host_snapshot"])
                and cgroup.resolve().is_relative_to(host.CGROUPS.resolve()) and not cgroup.exists(),
                "Reconciliación de liberación incompleta o divergente")

    def prepare_stage(self, operation, payload, cancelled):
        if self.lease is None:
            raise StageStopped("PGX_PROTECTED_DISPATCH_REQUIRED")
        root = self.root / operation["operation_id"]
        root.mkdir(mode=0o700, exist_ok=True)
        factory = {"text": self.text, "retrieval": self.retrieval, "question": self.question}[operation["stage"]]
        diagnostics = PreflightDiagnostics(self.lease, "preparation") if operation["stage"] == "retrieval" else None
        try:
            stage, port = factory(operation, payload, root, cancelled)
            authorization_path = root / "authorization.operator.json"
            request_path = root / "authorization.request.json"
            if not request_path.exists():
                self.preflight(operation, stage, port, root, diagnostics=diagnostics)
            if not authorization_path.is_file():
                raise StagePending("awaiting_authorization", authorization_path)
            scope = read(request_path)
            require(scope["operation_id"] == operation["operation_id"]
                    and scope["plan_sha256"] == digest(stage.plan)
                    and scope["operation_sha256"] == digest(stage.expected)
                    and scope["preflight_sha256"] == file_digest((root / "preflight.json").read_bytes()),
                    "Solicitud de autorización divergente del preflight")
            approval = read(authorization_path)
            visual.check_authorization(stage.plan, approval["authorization"], approval["approved_sha256"],
                                       now=datetime.now(timezone.utc))
        except StagePending:
            raise
        except (ValueError, OSError, KeyError, RuntimeError, subprocess.SubprocessError, TypeError) as error:
            code = "AUTHORIZATION_INVALID" if (root / "authorization.operator.json").exists() else "PREFLIGHT_FAILED"
            failure = {"code": code, "detail": str(error)}
            if code == "PREFLIGHT_FAILED" and diagnostics is not None:
                failure = diagnostics.measure(code, str(error))
            atomic(root / "preparation-error.json", failure)
            raise StageStopped(code, str(error)) from error
        return SupervisedStage(stage.supervisor, stage.expected, stage.plan, stage.output,
                               approval["authorization"], approval["approved_sha256"],
                               stage.input_sha256, stage.project, stage.telemetry, stage.monitored_gpu)

    def preflight(self, operation, stage, port, root, *, diagnostics=None):
        operation_sha = digest(stage.expected)
        plan_sha = digest(stage.plan)

        if diagnostics is not None:
            diagnostics.bind(stage.plan, operation_sha)
            diagnostics.check = "stage_lease_lock"
        if operation["stage"] == "question" and not isinstance(port, SequentialVisualPort):
            def load_case(*_args, **_kwargs):
                return stage.expected, {"plan": stage.plan, "plan_sha256": digest(stage.plan)}, None, port
            proof = visual_preflight(root, stage.expected["stage"], lease=self.lease, save=False,
                                     case_loader=load_case)
        else:
            with self.lease._guard(reject_busy=True):
                blockers = [key for key, path in (
                    ("stage_lease_owner", self.lease.owner), ("execution_output", stage.output),
                    ("operation_claim", self.lease.root / f"{operation_sha}.claim.json"),
                ) if path.exists()]
                if blockers and diagnostics is not None:
                    diagnostics.observe("stage_lease_or_operation_consumed", blockers, [], None,
                                        "StageLease ocupado u operación consumida")
                require(not blockers, "StageLease ocupado u operación consumida")
                proof = (diagnostics.call(port.preflight, stage.plan) if diagnostics is not None
                         else port.preflight(stage.plan))
        if diagnostics is not None:
            diagnostics.inspect_proof(proof)
        if not (visual._snapshot_ok(proof) and proof["exclusive_pipeline_checked"] is True
                and proof["expected_operation_sha256"] == operation_sha
                and proof["verified_plan_sha256"] == plan_sha):
            require(False, "Preflight no conforme")
        atomic(root / "preflight.json", {"status": "PASS_NO_INFERENCE", "proof": proof,
                                         "worker_starts": 0, "model_loads": 0, "generation_calls": 0})
        scope = {"session_id": operation["session_id"], "stage": stage.expected["stage"],
                 "component": stage.expected["component"], "operation_id": operation["operation_id"],
                 "operation_sha256": operation_sha, "plan_sha256": digest(stage.plan),
                 "preflight_sha256": file_digest((root / "preflight.json").read_bytes()),
                 "status": "PENDING_OPERATOR_AUTHORIZATION", "mode": "real",
                 "maximum_launches": 1, "retries": 0}
        atomic(root / "authorization.request.json", scope)

    @staticmethod
    def expected(operation, component, model, revision, config, policy, inp, *, session_id=None):
        return dict(contract_version=OPERATION, session_id=session_id or f"dq-iterative-{operation['session_id']}",
                    operation_id=operation["operation_id"], stage=f"E{operation['round']}", component=component,
                    mode="real", model=model, model_revision=revision, configuration_sha256=config,
                    policy_sha256=policy, input=inp, input_sha256=digest(inp), ground_truth_used=False)

    @staticmethod
    def seal(root, expected, plan):
        packet = root / "pending.json"
        body = {"expected": expected, "plan": plan}
        if packet.exists():
            require(read(packet) == body, "Plan persistido divergente")
        else:
            atomic(packet, body)

    def stage(self, supervisor_class, port, operation, expected, plan, root, project, *, build=None):
        supervisor = supervisor_class(state=root / "state", inbox=root / "inbox", lease=self.lease, worker=port)
        if build is not None:
            supervisor.build_plan = build

        def telemetry():
            state = root / "state" / plan["operation_sha256"]
            decision = state / "decision.json"
            if not decision.is_file():
                return {}
            summary = {"postflight": read(decision)["postflight"]}
            verdict = state / "verdict.json"
            if operation["stage"] == "question" and verdict.is_file():
                trace = trace_receipt(root / "dq56-control", plan["operation_sha256"], read(verdict))
                if trace is not None:
                    summary["dialogue_phase_trace"] = trace
            return summary

        return SupervisedStage(supervisor, expected, plan, port.output, {}, "", operation["input_sha256"],
                               project, telemetry, monitored_gpu=isinstance(port, ClosingHostPort)
                               or operation["stage"] == "retrieval"), port

    @staticmethod
    def live(root, cancelled):
        def fetch():
            require(not cancelled.is_set(), "Operación cancelada")
            return read(root / "pending.json")["expected"]
        return fetch

    def text(self, operation, payload, root, cancelled):
        request = payload["request"]
        inp = operation_input(payload["state"], payload["turns"], arm=request["arm"],
                              units_only=request["prompt_version"] in blocks.UNITS_PROMPT_VERSIONS,
                              units_prompt_version=request["prompt_version"])
        require(inp["request"] == payload["request"], "Prompt en_cartographic divergente")
        pending = root / "pending.json"
        if self.text_profile in {"gb10_ats", "gb10_ats_contextual"} or pending.is_file():
            from scripts import qwen_gb10_supervised_text as cuda_text

            saved = read(pending)["expected"] if pending.is_file() else None
            blocks_mlp = (saved.get("text_prefill_mlp_tokens") if saved is not None
                          else getattr(self, "text_prefill_mlp_tokens", None))
            configuration = cuda_text.TEXT_PREFILL_CONFIGURATION if blocks_mlp is not None else cuda_text.CONFIGURATION
            use_cuda = saved is None or saved["configuration_sha256"] in {
                cuda_text.CONFIGURATION, cuda_text.TEXT_PREFILL_CONFIGURATION,
            }
            if use_cuda:
                model = local_path("ATLAS_QWEN_MODEL_PATH", Path.home() / "models/hf/Qwen3-8B-b968826d9c46")
                expected = self.expected(operation, "qwen", qwen.BLOCK_MODEL, qwen.QWEN_IDENTITY["revision"],
                                         configuration, cuda_text.POLICY_SHA256, inp)
                expected["checkpoint"] = str(model)
                if blocks_mlp is not None:
                    expected["text_prefill_mlp_tokens"] = blocks_mlp
                if saved is not None:
                    runtime = saved.get("text_independent_runtime")
                else:
                    runtime = independent_runtime("ATLAS_QWEN_TEXT_RUNTIME")
                if runtime is not None:
                    expected["text_independent_runtime"] = runtime
                if saved is not None and "cartographic_fidelity" in saved:
                    expected["cartographic_fidelity"] = saved["cartographic_fidelity"]
                    if "explicit_cuda_close" in saved:
                        expected["explicit_cuda_close"] = saved["explicit_cuda_close"]
                elif saved is None and self.cartographic_fidelity:
                    from src.tfg_phase0 import qwen_cartographic_normalization as textual

                    expected["cartographic_fidelity"] = {"format": textual.format_binding(request)}
                plan = cuda_text.build(expected, files=cuda_text.text_assets(expected), image_id=None)
                self.seal(root, expected, plan)
                port = cuda_text.Port(root, expected, plan, lease=self.lease,
                                      fetch_expected=self.live(root, cancelled), cancelled=cancelled)
                def project(native):
                    result = native["result"]
                    projection = {"raw_output": result["raw_output"], "producer": qwen.BLOCK_MODEL["model_id"]}
                    if "format_proof" in result:
                        projection["format_proof"] = result["format_proof"]
                    return projection

                return self.stage(cuda_text.Supervisor, port, operation, expected, plan, root, project)
        configuration = qwen.QWEN_CPU_CONFIG_SHA256
        if (root / "pending.json").is_file():
            configuration = read(root / "pending.json")["expected"]["configuration_sha256"]
        else:
            applies = getattr(qwen, "h26_parallelism_applies", None)
            if applies and applies(f"dq-iterative-{operation['session_id']}", f"E{operation['round']}", "qwen"):
                configuration = qwen.CONFIG_SHA256
        expected = self.expected(operation, "qwen", qwen.BLOCK_MODEL, qwen.QWEN_IDENTITY["revision"],
                                 configuration, qwen.POLICY_B_SHA256, inp)
        model = local_path("ATLAS_QWEN_MODEL_PATH", Path.home() / "models/hf/Qwen3-8B-b968826d9c46")
        target = {"model": str(model), "output": str(root / "execution")}
        plan = qwen.launch_plan(expected, files=qwen.asset_hashes(target), image_id=qwen.IMAGE)
        self.seal(root, expected, plan)

        class Port(qwen.QwenCPUPort):
            def _sample(self, identity, *, finished=False):
                if not finished and cancelled.is_set():
                    raise InterruptedError("Operación cancelada")
                return super()._sample(identity, finished=finished)

        port = Port(expected, plan, target, lease=self.lease, fetch_expected=self.live(root, cancelled))

        def project(native):
            result = native["result"]
            evidence = read(port.output / "worker-cpu.json")
            require(evidence["possible_truncation"] is False, "Salida Qwen truncada")
            return {"raw_output": result["raw_output"], "producer": qwen.BLOCK_MODEL["model_id"]}

        return self.stage(qwen.QwenCPUSupervisor, port, operation, expected, plan, root, project)

    def retrieval(self, operation, payload, root, cancelled):
        resource = local_path("ATLAS_DIALOGUE_CT2L_RESOURCES", ROOT)
        clip = local_path("CLIP_WEIGHTS_PATH", Path.home() / ".cache/clip/ViT-L-14-336px.pt")
        gallery = read(ct2l.CONFIG)["galleries"]["madrid-50m"]
        ids = [row["candidate_id"] for row in read(resource / gallery["catalog_manifest"])["candidates"]]
        text = payload["query"]["text"]
        sid = f"dq-iterative-{operation['session_id']}"
        inp = {"query_id": f"{sid}-E{operation['round']}", "language": "en", "gallery_ids": ["madrid-50m"],
               "k": len(ids), "text": text, "text_sha256": blocks.text_digest(text),
               "qwen_terminal_sha256": payload["qwen_terminal_sha256"],
               "interpretation_sha256": payload["interpretation_sha256"],
               "description_sha256": payload["description_sha256"],
               "accumulated_description_sha256": blocks.text_digest(text), "candidate_set_sha256": digest(sorted(ids)),
               "visual_dataset_id": read(resource / gallery["visual_bundle"] / "manifest.json")["visual_dataset_id"],
               "embedding_dataset_id": read(resource / gallery["embedding_bundle"] / "manifest.json")["embedding_dataset_id"]}
        if "text_admission_sha256" in payload:
            inp["text_admission_sha256"] = payload["text_admission_sha256"]
        expected = self.expected(operation, "crosstext2loc", ct2l.CT2L_IDENTITY, ct2l.CT2L_IDENTITY["cvg_commit"],
                                 ct2l.sha(ct2l.CONFIG), ct2l.POLICY_SHA256, inp)
        loader = CT2L_TEXT_LOADER if operation["session_id"] == H26_SESSION else "direct_mmap"
        target = {"resource_root": str(resource), "clip": str(clip), "output": str(root / "execution"),
                  "loader": loader}
        plan = ct2l.launch_plan(expected, files=ct2l.asset_hashes(expected, target), image_id=ct2l.IMAGE_ID)
        self.seal(root, expected, plan)

        class Port(ct2l.DockerCT2LPort):
            def _diagnostic_sample(self, identity, state, sample, started):
                if cancelled.is_set():
                    raise InterruptedError("Operación cancelada")
                return super()._diagnostic_sample(identity, state, sample, started)

        port = Port(expected, plan, target, lease=self.lease, fetch_expected=self.live(root, cancelled))

        def project(native):
            ranking = project_ct2l(expected, {"round_index": operation["round"]}, native["result"])
            rows = [{"candidate_id": row["candidate_id"], "rank": row["rank"], "lat": row["latitude"],
                     "lon": row["longitude"], "score": row["cosine_similarity"]} for row in ranking["results"]]
            return {"gallery_id": "madrid-50m", "results": rows, "candidate_count": len(rows),
                    "exhaustive": True, "native_ranking": ranking}

        return self.stage(ct2l.CT2LSupervisor, port, operation, expected, plan, root, project)

    def question(self, operation, payload, root, cancelled):
        if self.photo_exclusions:
            panel = payload["panel"]
            for image in panel["images"]:
                raw = (Path(panel["media_directory"]) / image["logical_path"]).read_bytes()
                require(file_digest(raw) == image["sha256"] and not excludes_photo(
                    self.photo_exclusions, image.get("provenance", {"source": image["source"]}),
                    image_id=image["image_id"], sequence_id=image["sequence_id"],
                    hashes=(image["source_sha256"],), content=raw,
                ), "El panel persistido contiene una fotografía excluida o divergente")
        packet_path = root / "pending.json"
        if packet_path.exists():
            pending = read(packet_path)
            expected, plan = pending["expected"], pending["plan"]
        else:
            expected, plan = self.prepare_visual(operation, payload, root)
            self.seal(root, expected, plan)
        packet = root / "packet"
        target = read(packet / "host-target.json")
        sequential = plan["execution_variant"] == SEQUENTIAL_GB10
        require(sequential == (self.question_profile == SEQUENTIAL_GB10), "Perfil de pregunta persistida divergente")
        port_class = SequentialVisualPort if sequential else NativeVisualPort
        runtime = read(packet / "host-runtime.json") if sequential else {}
        options = {"python": Path(runtime["executable"])} if runtime.get("independent_runtime") else {}
        port = port_class(plan=plan, packet=packet, checkpoint=Path(target["checkpoint"]),
                          control=root / "dq56-control", output=Path(target["output"]),
                          fetch_expected=self.live(root, cancelled), lease=self.lease, **options)
        port.cancelled = cancelled

        def project(native):
            validate_terminal(expected, native)
            question = project_question(expected, native["result"])["question"]
            main, *clarifications = split_interrogatives(question)
            return {"main_question": main, "clarifications": clarifications, "validated": True,
                    "panel_sha256": blocks.digest(payload["panel"])}

        builder = sequential_plan if sequential else plan_builder(root)
        return self.stage(visual.VisualSupervisor, port, operation, expected, plan, root, project, build=builder)

    def prepare_visual(self, operation, payload, root, *, mounted_packets=None):
        prepare_packet, runtime_manifest = prepare, RUNTIME
        materialize_request = materialize_native
        if mounted_packets is not None:
            from importlib.util import module_from_spec, spec_from_file_location

            def qualified_source(name):
                spec = spec_from_file_location("atlas_mounted_" + name, host.ROOT / "scripts" / (name + ".py"))
                module = module_from_spec(spec)
                spec.loader.exec_module(module)
                return module

            native_preparer = qualified_source("prepare_dq_pilot53_worker")
            prepare_packet, runtime_manifest = native_preparer.prepare, native_preparer.RUNTIME
            materialize_request = qualified_source("prepare_dq_pilot52_visual").materialize_native
            native_preparer.materialize_native = materialize_request
        index = operation["round"]
        session = f"dq-dev-b-flexible-{operation['operation_id']}"
        ranking = payload["ranking"]["native_ranking"]
        if "ranking" in ranking:
            # The expanded worker names the exhaustive list `ranking`. Its
            # native result remains available to the E0–E3 handoff.
            ranking = {**{key: value for key, value in ranking.items() if key != "ranking"},
                       "results": ranking["ranking"]}
        if mounted_packets is not None:
            ranking = {**ranking, "gallery_id": payload["ranking"]["gallery_id"],
                       "candidate_count": payload["ranking"]["candidate_count"], "exhaustive": True}
        ranking_sha = digest(ranking)
        # The native packet consumes a 20-row prefix. The application independently preserves its Top-N.
        reserve = {"contract_version": "dq-development-reserve-v1", "step": f"E{index}",
                   "round_index": index, "top_n": 20, "source_ranking_sha256": ranking_sha,
                   "results": ranking["results"][:20]}
        selected = payload["panel"]
        adaptive = selected["profile"] == ADAPTIVE_PROFILE
        checkpoint = Path(read(runtime_manifest)["model"]["checkpoint_root"])
        independent = getattr(self, "dq_runtime", None)
        python = Path(independent["python"]) if independent else host.PYTHON
        options = {"independent": independent} if independent else {}
        runtime = host.runtime_receipt(python, runtime_manifest, **options)

        def independent_processor(path, checkpoint_path, *, sha256, measure_layout=False):
            code = (
                "import json, sys; from pathlib import Path; sys.path[:0] = sys.argv[1:3]; "
                "from scripts.check_dq_pilot53_processor import processor_check; "
                "print(json.dumps(processor_check(Path(sys.argv[3]), Path(sys.argv[4]), "
                "sha256=sys.argv[5], measure_layout=sys.argv[6] == 'yes')))"
            )
            process = subprocess.run(
                [str(python), "-IB", "-c", code, str(host.ROOT), str(ROOT), str(path),
                 str(checkpoint_path), sha256, "yes" if measure_layout else "no"],
                check=True, capture_output=True, text=True, timeout=90,
                env={**host.ENV, "CUDA_VISIBLE_DEVICES": "", "NVIDIA_VISIBLE_DEVICES": "void"},
            )
            return json.loads(process.stdout)

        if mounted_packets is not None:
            native_preparer.processor_check = independent_processor
        candidates, rows, blind = [], [], []
        with TemporaryDirectory(dir=root) as scratch:
            scratch = Path(scratch)
            media = scratch / "media"
            media.mkdir()
            if adaptive:
                candidates = [dict(candidate_ref=f"C{item['rank']}", source_rank=item["rank"],
                                   **{key: item[key] for key in ("candidate_id", "visual_status", "image_ref",
                                                                 "missing_reason", "association")})
                              for item in selected["candidates"]]
            for image in selected["images"]:
                rank = image["rank"]
                ref, alias = f"I{rank}", f"C{rank}"
                jpeg = (Path(selected["media_directory"]) / image["logical_path"]).read_bytes()
                require(file_digest(jpeg) == image["sha256"], "Imagen del panel divergente")
                (media / f"{image['sha256']}.jpg").write_bytes(jpeg)
                if not adaptive:
                    candidates.append({"candidate_ref": alias, "source_rank": rank, "candidate_id": image["candidate_id"]})
                row = dict(candidate_ref=alias, image_ref=ref, sha256=image["sha256"], size_bytes=len(jpeg))
                blind.append(dict(row, logical_path=f"media/{ref}.jpg"))
                rows.append(dict(row, **{key: image[key] for key in ("source_sha256", "image_id", "association",
                                                                     "sequence_id", "surface_distance_m")}))
            panel = {"contract_version": "dq-development-profile-b-panel-v1", "round_index": index,
                     "ground_truth_used": False, "source_ranking_sha256": ranking_sha,
                     "candidates": candidates, "images": rows}
            if adaptive:
                panel.update(visual_profile=ADAPTIVE_PROFILE, candidate_count=selected["candidate_count"],
                             image_count=selected["image_count"], minimum_images=selected["minimum_images"])
            history = [{"index": turn["round"], "question_original": " ".join([turn["question"], *turn["clarifications"]]),
                        "answer_literal": turn["answer"]} for turn in payload["history"]]
            request = native_round_request(
                session_id=session, query_id=f"{operation['session_id']}-E{index}", round_index=index, panel=panel,
                blind_images=blind, original_description=payload["original"], dialogue_history=history,
                expectation=dict(profile=ADAPTIVE_PROCESSOR if adaptive else "dq-development-profile-b",
                                 preprocessing="rgb-convert-no-exif-transpose",
                                 input_tokens=0, image_grid_thw=[], pixel_values_shape=[],
                                 image_order=[row["image_ref"] for row in rows]),
            )
            if adaptive:
                request.update(visual_profile=ADAPTIVE_PROFILE,
                               missing_candidate_refs=[row["candidate_ref"] for row in candidates if not row["image_ref"]],
                               accumulated_description=payload["accumulated_description"])
            if adaptive:
                request["observer_context_version"] = dq_iterative_context.observer_version(
                    index, compact=self.compact_history, archived=payload.get("question_prompt_version"),
                )
                if "question_recovery" in payload:
                    require(self.question_recovery_policy == payload["question_recovery"]["version"]
                            and request["observer_context_version"] == dq_iterative_context.UNNUMBERED_OBSERVER_VERSION,
                            "Política de recuperación fuera del perfil DQ-Pilot")
                    request["question_recovery"] = payload["question_recovery"]
                if index:
                    request["iterative_context"] = dq_iterative_context.from_session(
                        payload["original"], payload["history"],
                    )
            messages = concise_request_messages(request)
            if "observer_context_version" in request:
                require(messages.get("observer_context_version") == request["observer_context_version"],
                        "El runtime no aplica el prompt del observador físico")
            request.update(native_messages=messages.pop("messages"), native_prompt_identity=messages)
            inp = dict(description_sha256=blocks.text_digest(payload["original"]),
                       accumulated_description_sha256=blocks.text_digest(payload["accumulated_description"]),
                       ct2l_terminal_sha256=payload["ct2l_terminal_sha256"], ranking_sha256=ranking_sha,
                       reserve_sha256=digest(reserve), panel_sha256=digest(panel),
                       panel_envelope_sha256=digest({"session_id": session, "panel": panel}),
                       candidates_and_photos_sha256=digest({"candidates": candidates, "images": rows}), request=request)
            model = {"model_id": "graysonggg/dlgpr", "revision": visual.MODEL_REVISION}
            expected = self.expected(operation, "dq_pilot", model, visual.MODEL_REVISION,
                                     file_digest(runtime_manifest.read_bytes()), visual.POLICY_SHA256, inp, session_id=session)
            if mounted_packets is not None:
                require(independent and self.question_profile == SEQUENTIAL_GB10, "DQ-Pilot montado exige GB10 independiente")
                inp["pgx_session_id"] = operation["session_id"]
            seal_expected(expected)
            temporary = materialize_request(expected, media=media, output=scratch / "native")
            if independent:
                report = independent_processor(temporary, checkpoint, sha256=inp["request_sha256"], measure_layout=True)
            else:
                report = processor_check(temporary, checkpoint, sha256=inp["request_sha256"], measure_layout=True)
            request["processor_expectation"] = report["expectation"]
            maximum = read(checkpoint / "config.json")["text_config"]["max_position_embeddings"]
            require(report["expectation"]["input_tokens"] + request["generation"]["max_new_tokens"] <= maximum,
                    "Contexto visual fuera del perfil")
            seal_expected(expected)
            if self.question_profile == SEQUENTIAL_GB10:
                assets = SequentialVisualPort.extra_assets()
                builder = sequential_plan
            else:
                (root / "cpu-policy.json").write_bytes(native_bytes(dict(
                    timeout_seconds=14400, memory_max=MEMORY_MAX, minimum_available=MIN_AVAILABLE,
                    variant=VARIANT, keep_resident=False)))
                atomic(root / "experiment.json", {"arm": "flexible", "operation_id": operation["operation_id"],
                                                   "ground_truth_used": False})
                assets = visual_assets(root)
                builder = plan_builder(root)
            context = dict(mode="real", stage=expected["stage"], session_id=session, ranking=ranking, reserve=reserve,
                           **{key: inp[key] for key in ("ranking_sha256", "reserve_sha256", "ct2l_terminal_sha256",
                                                       "accumulated_description_sha256")})
            if mounted_packets is not None:
                root = mounted_packets / digest(expected)
                root.mkdir(mode=0o700, exist_ok=True)
            manifest = prepare_packet(expected, context, panel, media=media, checkpoint=checkpoint, packet=root / "packet",
                                      image_id=None, host_runtime=runtime, host_output=root / "execution",
                                      extra_assets=assets, plan_builder=builder)
        return expected, manifest["plan"]
