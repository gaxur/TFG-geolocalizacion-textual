"""Runtime genérico DQ-Pilot para GB10; el núcleo no importa Torch ni Transformers."""
from __future__ import annotations

import gc
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol, Sequence

from research.dq_pilot_flexible_v1 import (
    build_concise_messages, is_concise_request, is_spanish_request, project_flexible_round, uses_question_stop,
)
from research.dq_pilot_development_batch import BATCH_PROMPT, BATCH_REASON, is_batch, project_batch
from research.dq_pilot_e1_multivisual import ADAPTIVE, ADAPTIVE_PROCESSOR, PROFILES, multi_profile, request_image_layout
from research.dq_pilot_iterative_controller_v1 import canonical
from research.dq_pilot_generation_transaction_v1 import GenerationTransaction, GenerationTransactionError
from research.dq_pilot_runtime_manifest_v2 import RuntimeManifestSpec
from research.dq_pilot_zero_shot_v1 import DQPilotHostError, INSTRUCTIONS, SYSTEM_PROMPT, validate_native_question


from src.tfg_phase0 import dq_flexible_abstention as abstention


REQUEST_CONTRACT = "dq-pilot13-native-round-request-v1"
AUTHORIZATION_CONTRACT = "dq-pilot14-generation-authorization-v1"
AUTHORIZATION_CONTRACT_V2 = "dq-pilot17-generation-authorization-v2"
RUNTIME_CONTRACT = "dq-pilot14-gb10-runtime-v1"
RESULT_CONTRACT = "dq-pilot14-public-generation-v1"
TELEMETRY_CONTRACT = "dq-pilot14-runtime-telemetry-v1"
EXPECTED_MODEL_ID = "graysonggg/dlgpr"
EXPECTED_REVISION = "cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40"
EXPECTED_PARAMETER_COUNT = 8_292_166_656
GENERATION = {
    "do_sample": False,
    "num_beams": 1,
    "max_new_tokens": 1024,
    "repetition_penalty": 1.05,
    "eos_token_ids": [151645, 151643],
    "pad_token_id": 151643,
    "use_cache": True,
    "automatic_retries": 0,
    "fallbacks": 0,
}
FORBIDDEN_KEYS = {
    "ground_truth", "ground_truth_candidate", "target_candidate_id",
    "correct_candidate", "reference_coordinate", "evaluation_metrics",
    "latitude", "longitude", "ct2l_rank", "cosine_similarity",
}


class DQPilotRuntimeError(RuntimeError):
    def __init__(self, code: str, stage: str, message: str):
        self.code = code
        self.stage = stage
        super().__init__(message)


class DQPilotBackend(Protocol):
    @property
    def identity(self) -> Mapping[str, Any]: ...
    def load(self) -> Mapping[str, Any]: ...
    def generate(self, *, request: Mapping[str, Any], request_root: Path) -> Mapping[str, Any]: ...
    def release(self, *, reason: str) -> Mapping[str, Any]: ...
    def resource_snapshot(self) -> Mapping[str, Any]: ...


class ResourceProbe(Protocol):
    def snapshot(self) -> Mapping[str, Any]: ...


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_private_json(path: Path, document: Mapping[str, Any], *, mode: int = 0o600) -> None:
    payload = canonical(document) + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    if path.exists():
        if path.read_bytes() != payload:
            raise DQPilotRuntimeError("OUTPUT_ROOT_CONFLICT", "publication", f"artefacto divergente: {path.name}")
        return
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        os.chmod(path, mode)
    finally:
        temporary.unlink(missing_ok=True)


def _reject_forbidden(value: Any, path: str = "request") -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if str(key).casefold() in FORBIDDEN_KEYS:
                raise DQPilotRuntimeError("REQUEST_INVALID", "validation", f"campo prohibido: {path}.{key}")
            _reject_forbidden(child, f"{path}.{key}")
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for index, child in enumerate(value):
            _reject_forbidden(child, f"{path}[{index}]")


def concise_request_messages(request):
    from research.dq_pilot_e1_multivisual import adaptive_messages, grouped_messages
    from src.tfg_phase0 import dq_iterative_context as observer

    if request.get("observer_context_version") == observer.UNNUMBERED_OBSERVER_VERSION:
        anchored = {**request, "observer_context_version": observer.ANCHORED_OBSERVER_VERSION}
        native = concise_request_messages(anchored)
        task = observer.unnumbered_observer_prompt(native, request)
        native.update(observer_context_version=observer.UNNUMBERED_OBSERVER_VERSION,
                      system_prompt_sha256=sha256_bytes(native["messages"][0]["content"].encode()),
                      instruction_sha256=sha256_bytes(task.encode()))
        return native

    images = request["images"]
    profile = multi_profile(request.get("session_id"))
    refs = ["I1", "I2", "I3", "I4"] if profile else [row["image_ref"] for row in images]
    native = build_concise_messages(image_refs=refs, dialogue_history=request["history"]["native_text"],
                                    spanish=is_spanish_request(request))
    if request.get("observer_context_version") in {
        "dq-flexible-physical-observer-v3", "dq-flexible-physical-observer-v4",
        "dq-flexible-physical-observer-v5",
    }:
        from src.tfg_phase0 import dq_iterative_context

        accumulated = request.get("accumulated_description")
        if (profile != "DEV" or request.get("visual_profile") != ADAPTIVE
                or is_batch(request) or request.get("automatic_abstention")
                or ("iterative_context" in request) != (request["round_index"] > 0)
                or not isinstance(accumulated, str) or not accumulated.strip() or "\x00" in accumulated):
            raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "prompt Flexible conciso incompatible")
        try:
            compact = request["observer_context_version"] == dq_iterative_context.COMPACT_OBSERVER_VERSION
            if compact and request["round_index"]:
                history = dq_iterative_context.render_observations(request)
            else:
                history = (dq_iterative_context.render(request, compact=True) if request["round_index"]
                           else request["history"]["native_text"])
        except (KeyError, TypeError, ValueError) as error:
            raise DQPilotRuntimeError("REQUEST_INVALID", "validation", str(error)) from error
        version = request["observer_context_version"]
        prompt = dq_iterative_context.CONCISE_OBSERVER_PROMPT
        if version in (dq_iterative_context.ANCHORED_OBSERVER_VERSION, dq_iterative_context.COMPACT_OBSERVER_VERSION):
            prompt += dq_iterative_context.ANCHOR_INSTRUCTION
        native["messages"][0]["content"] = prompt
        native["messages"][1]["content"][-1]["text"] = (
            "\nDialogue History:\n" + history + "\nDescripción acumulada:\n" + accumulated
        )
        if compact and request["round_index"]:
            native["messages"][1]["content"][-1]["text"] = "\n" + history
        native["observer_context_version"] = version
        native["system_prompt_sha256"] = sha256_bytes(prompt.encode())
        if request["round_index"]:
            native["iterative_context_version"] = dq_iterative_context.VERSION
        return adaptive_messages(native, request)
    if "observer_context_version" in request:
        from src.tfg_phase0 import dq_iterative_context

        version = request["observer_context_version"]
        if (version != dq_iterative_context.OBSERVER_CONTEXT_VERSION or profile != "DEV"
                or request.get("visual_profile") != ADAPTIVE
                or is_batch(request) or request.get("automatic_abstention")):
            raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "prompt del observador físico incompatible")
        native["observer_context_version"] = version
        native["messages"][0]["content"] += dq_iterative_context.OBSERVER_SYSTEM_INSTRUCTION
        native["messages"][1]["content"][0]["text"] = dq_iterative_context.OBSERVER_TASK
        native["instruction_sha256"] = sha256_bytes(dq_iterative_context.OBSERVER_TASK.encode())
    if request.get("automatic_abstention") is True:
        if profile != "DEV" or is_batch(request):
            raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "abstención exclusiva de Flexible B")
        accumulated = request.get("accumulated_description")
        if not isinstance(accumulated, str) or not accumulated.strip() or "\x00" in accumulated:
            raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "descripción acumulada inválida")
        instruction = "Decide si hay una pregunta adicional útil siguiendo el formato indicado."
        if request.get("abstention_format") == abstention.COMPACT_CONTRACT:
            historical_question_prompt = native["messages"][0]["content"]
            prompt_version = request.get("question_prompt_version")
            if prompt_version == abstention.OBSERVER_PROMPT_VERSION:
                historical_question_prompt += "\n" + abstention.OBSERVER_QUESTION_INSTRUCTION
                native["question_prompt_version"] = prompt_version
            native["messages"][0]["content"] = (
                "Elige una sola salida. Si hay una pregunta útil, sigue estas instrucciones: "
                + historical_question_prompt + "\n" + abstention.COMPACT_INSTRUCTION
            )
        else:
            native["messages"][0]["content"] = abstention.SYSTEM_PROMPT
        native["messages"][1]["content"][0]["text"] = instruction
        native["messages"][1]["content"][-1]["text"] += "\nDescripción acumulada:\n" + accumulated
        native["system_prompt_sha256"] = sha256_bytes(native["messages"][0]["content"].encode())
        native["instruction_sha256"] = sha256_bytes(instruction.encode())
    if is_batch(request):
        native["messages"][0]["content"] = BATCH_PROMPT
        native["system_prompt_sha256"] = hashlib.sha256(BATCH_PROMPT.encode()).hexdigest()
    if request.get('visual_profile') == ADAPTIVE:
        request_image_layout(request)
        accumulated = request.get('accumulated_description')
        if not isinstance(accumulated, str) or not accumulated.strip() or "\x00" in accumulated:
            raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "descripción acumulada inválida")
        history_text = native["messages"][1]["content"][-1]
        message = native["messages"][0]
        if "iterative_context" in request:
            from src.tfg_phase0 import dq_iterative_context

            try:
                history_text["text"] = dq_iterative_context.render(request)
            except (KeyError, TypeError, ValueError) as error:
                raise DQPilotRuntimeError("REQUEST_INVALID", "validation", str(error)) from error
            message["content"] += dq_iterative_context.INSTRUCTION
            native["iterative_context_version"] = dq_iterative_context.VERSION
        if not request.get("automatic_abstention"):
            history_text["text"] += "\nDescripción acumulada:\n" + accumulated
        message["content"] += (
            " Una celda sin evidencia visual sigue siendo candidata. No infieras ni inventes rasgos "
            "de esa celda, ni interpretes la falta de foto como ausencia física. No descartes ningún "
            "lugar por cobertura. Considera solo diferencias visibles y la descripción acumulada; "
            "en la pregunta al testigo omite posiciones, identificadores y referencias al panel."
        )
        native["system_prompt_sha256"] = sha256_bytes(message["content"].encode())
        return adaptive_messages(native, request)
    return grouped_messages(native, images) if profile else native


def load_and_validate_request(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    file_hash = sha256_bytes(raw)
    try:
        request = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "request JSON inválido") from error
    if request.get("schema_version") != "1.0" or request.get("contract_version") != REQUEST_CONTRACT:
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "contrato request incompatible")
    expected_id = "dq-pilot13-round-request-sha256-" + hashlib.sha256(canonical({key: value for key, value in request.items() if key != "request_id"})).hexdigest()
    if request.get("request_id") != expected_id:
        raise DQPilotRuntimeError("REQUEST_HASH_MISMATCH", "validation", "request_id divergente")
    if type(request.get("round_index")) is not int or request.get("round_index") not in {0, 1, 2}:
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "DQ-Pilot solo admite rounds 0-2")
    if request.get("generation") != {key: GENERATION[key] for key in ("do_sample", "num_beams", "max_new_tokens", "repetition_penalty", "eos_token_ids", "pad_token_id", "use_cache", "automatic_retries", "fallbacks")}:
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "configuración generativa divergente")
    constraints = request.get("constraints", {})
    if constraints != {"ground_truth_used": False, "coordinates_sent": False, "ranks_sent": False, "scores_sent": False, "answerer_used": False, "cmpl_used": False, "question_templates_used": False, "translation_performed": False}:
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "restricciones request divergentes")
    images = request.get("images", [])
    profile = multi_profile(request.get("session_id"))
    if profile and (request["round_index"] not in (range(3) if profile=="DEV" and not is_batch(request) else
                      (0,) if profile=="DEV" else (1,))
                    or request.get("processor_expectation", {}).get("profile") !=
                       (ADAPTIVE_PROCESSOR if request.get("visual_profile") == ADAPTIVE else
                        "dq-development-profile-b" if profile=="DEV" else f"dq-e1-multivisual-{profile}")):
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "perfil multivisual ajeno a E1")
    try:
        layout = request_image_layout(request)
    except ValueError as error:
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", str(error)) from error
    if [(row.get("image_ref"), row.get("candidate_ref")) for row in images] != layout:
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "grupo u orden visual divergente")
    if len({row.get("sha256") for row in images}) != len(layout):
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "imágenes físicas duplicadas")
    history = request.get("history")
    if not isinstance(history, Mapping) or type(history.get("native_text")) is not str or type(history.get("turn_count")) is not int or not isinstance(history.get("prior_questions"), list) or any(type(value) is not str for value in history["prior_questions"]):
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "historial inválido")
    if history.get("sha256") != hashlib.sha256(history["native_text"].encode()).hexdigest() or history["turn_count"] != len(history["prior_questions"]):
        raise DQPilotRuntimeError("REQUEST_HASH_MISMATCH", "validation", "historial divergente")
    prompt_identity = request.get("native_prompt_identity", {})
    instruction_index = prompt_identity.get("instruction_index")
    if (type(request.get("automatic_abstention", False)) is not bool
            or request.get("automatic_abstention") and (profile != "DEV" or is_batch(request))
            or "abstention_format" in request and (
                request.get("automatic_abstention") is not True
                or request["abstention_format"] != abstention.COMPACT_CONTRACT)
            or "question_prompt_version" in request and (
                request.get("abstention_format") != abstention.COMPACT_CONTRACT
                or request["question_prompt_version"] != abstention.OBSERVER_PROMPT_VERSION)):
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "perfil de abstención inválido")
    if "iterative_context" in request and (profile != "DEV" or request.get("visual_profile") != ADAPTIVE):
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "contexto iterativo exclusivo de Flexible adaptativo")
    if "observer_context_version" in request and not is_concise_request(request):
        raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "prompt del observador físico ajeno a Flexible")
    if is_concise_request(request):
        regenerated = concise_request_messages(request)
        if (request.get("native_messages") != regenerated.pop("messages")
                or prompt_identity != regenerated or history["turn_count"] != request["round_index"]):
            raise DQPilotRuntimeError("REQUEST_HASH_MISMATCH", "validation", "prompt Flexible divergente")
    elif type(instruction_index) is not int or instruction_index not in range(len(INSTRUCTIONS)) or prompt_identity.get("instruction_sha256") != hashlib.sha256(INSTRUCTIONS[instruction_index].encode()).hexdigest() or prompt_identity.get("system_prompt_sha256") != hashlib.sha256(SYSTEM_PROMPT.encode()).hexdigest() or type(prompt_identity.get("seed")) is not int:
        raise DQPilotRuntimeError("REQUEST_HASH_MISMATCH", "validation", "identidad prompt nativo divergente")
    _reject_forbidden(request)
    root = path.parent.resolve()
    for row in images:
        if type(row.get("size_bytes")) is not int or row["size_bytes"] < 1 or type(row.get("sha256")) is not str or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
            raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "metadata imagen inválida")
        logical = Path(str(row.get("logical_path", "")))
        image = (root / logical).resolve()
        if logical.is_absolute() or ".." in logical.parts or root not in image.parents or not image.is_file() or image.is_symlink():
            raise DQPilotRuntimeError("REQUEST_INVALID", "validation", "ruta de imagen inválida")
        if image.stat().st_size != row.get("size_bytes") or sha256_file(image) != row.get("sha256"):
            raise DQPilotRuntimeError("REQUEST_HASH_MISMATCH", "validation", "imagen divergente")
    return request, file_hash


def validate_authorization(
    document: Mapping[str, Any],
    *,
    request_sha256: str,
    runtime_sha256: str,
    runtime_implementation_sha256: str,
    checkpoint_manifest_sha256: str,
    worker_sha256: str,
    execution_supervisor_sha256: str,
    panel_artifact_sha256: str,
    ranking_artifact_sha256: str,
    configuration_sha256: str,
    preflight_sha256: str,
    source_panel_sha256: str,
    source_ranking_sha256: str,
    output_root: str,
    normalized_runtime_sha256: str | None = None,
    checkpoint_root: str | None = None,
    checkpoint_auxiliary_sha256: Mapping[str, str] | None = None,
    panel_ranking_lineage_sha256: str | None = None,
    source_package_manifest_sha256: str | None = None,
    failed_run_manifest_sha256: str | None = None,
    mode: str,
    require_approved: bool = True,
    cpu_only: bool = False,
    image_count: int = 4,
    adaptive_visual: bool = False,
    ats_sequential: bool = False,
) -> None:
    allowed_images = range(11) if adaptive_visual else (10, 39)
    adaptive_draft = adaptive_visual and not require_approved
    if (ats_sequential and not adaptive_visual
            or (adaptive_visual or image_count != 4) and (image_count not in allowed_images
                or not (cpu_only or ats_sequential or adaptive_draft) or mode != "one_shot")):
        raise DQPilotRuntimeError("AUTHORIZATION_SCOPE_MISMATCH", "authorization", "images")
    expected = {
        "schema_version": "1.0",
        "contract_version": document.get("contract_version"),
        "request_sha256": request_sha256,
        "runtime_sha256": runtime_sha256,
        "runtime_implementation_sha256": runtime_implementation_sha256,
        "checkpoint_manifest_sha256": checkpoint_manifest_sha256,
        "worker_sha256": worker_sha256,
        "execution_supervisor_sha256": execution_supervisor_sha256,
        "panel_artifact_sha256": panel_artifact_sha256,
        "ranking_artifact_sha256": ranking_artifact_sha256,
        "configuration_sha256": configuration_sha256,
        "preflight_sha256": preflight_sha256,
        "source_panel_sha256": source_panel_sha256,
        "source_ranking_sha256": source_ranking_sha256,
        "output_root": output_root,
        "mode": mode,
        "maximum_model_loads": 1,
        "maximum_generate_calls": 1,
        "queries": 1,
        "images": image_count,
        "generation": GENERATION,
        "network_permitted": False,
        "downloads_permitted": False,
        "training_permitted": False,
        "ground_truth_permitted": False,
        "retain_private_output": True,
        "automatic_retries": 0,
        "fallbacks": 0,
        "authorization_consumed": False,
        "one_shot": True,
        "reusable": False,
    }
    contract = document.get("contract_version")
    if contract not in {AUTHORIZATION_CONTRACT, AUTHORIZATION_CONTRACT_V2}:
        raise DQPilotRuntimeError("AUTHORIZATION_SCOPE_MISMATCH", "authorization", "contract_version")
    if contract == AUTHORIZATION_CONTRACT_V2:
        expected.update({
            "normalized_runtime_sha256": normalized_runtime_sha256,
            "checkpoint_root": checkpoint_root,
            "checkpoint_auxiliary_sha256": dict(checkpoint_auxiliary_sha256 or {}),
            "panel_ranking_lineage_sha256": panel_ranking_lineage_sha256,
            "source_package_manifest_sha256": source_package_manifest_sha256,
            "failed_run_manifest_sha256": failed_run_manifest_sha256,
        })
    divergent = [key for key, value in expected.items() if document.get(key) != value]
    if divergent:
        raise DQPilotRuntimeError("AUTHORIZATION_SCOPE_MISMATCH", "authorization", ",".join(sorted(divergent)))
    if require_approved and (document.get("status") != "OPERATOR_AUTHORIZED" or document.get("approved") is not True
                             or document.get("gpu_authorized") is not (not cpu_only)
                             or (cpu_only and document.get("execution_variant") != "cpu_resident")):
        raise DQPilotRuntimeError("AUTHORIZATION_INVALID", "authorization", "autorización incompatible con el dispositivo")
    if not require_approved and (document.get("approved") not in {False, True} or document.get("gpu_authorized") not in {False, True}):
        raise DQPilotRuntimeError("AUTHORIZATION_INVALID", "authorization", "estado de autorización inválido")


@dataclass(frozen=True)
class RuntimePolicy:
    mode: str = "one_shot"
    idle_unload_seconds: float | None = None
    lock_timeout_seconds: float = 0.0
    minimum_host_available_bytes: int = 40 * 1024**3
    maximum_available_spread_bytes: int = 1024**3
    maximum_psi_avg10: float = 0.10
    minimum_disk_free_bytes: int = 128 * 1024**2
    maximum_requests_per_session: int = 3
    maximum_model_loads_per_session: int = 3

    def __post_init__(self):
        if self.mode not in {"one_shot", "resident"}:
            raise ValueError("modo runtime inválido")
        if self.mode == "one_shot" and self.idle_unload_seconds is not None:
            raise ValueError("one-shot no admite idle timeout")
        if self.maximum_requests_per_session < 1 or self.maximum_model_loads_per_session < 1:
            raise ValueError("presupuesto de sesión inválido")


def evaluate_resource_guard(snapshot: Mapping[str, Any], policy: RuntimePolicy) -> list[str]:
    reasons = []
    if int(snapshot.get("host_available_bytes", 0)) < policy.minimum_host_available_bytes:
        reasons.append("host_available_below_threshold")
    if int(snapshot.get("host_available_spread_bytes", 0)) > policy.maximum_available_spread_bytes:
        reasons.append("host_memory_unstable")
    if float(snapshot.get("memory_psi_avg10", 999.0)) >= policy.maximum_psi_avg10:
        reasons.append("memory_psi_high_or_unverified")
    if snapshot.get("foreign_cuda_processes"):
        reasons.append("foreign_cuda_processes")
    if snapshot.get("ollama_models"):
        reasons.append("ollama_resident_or_unverified")
    if snapshot.get("blocking_vmstat_deltas"):
        reasons.append("active_swap_reclaim_or_oom")
    if int(snapshot.get("disk_free_bytes", 0)) < policy.minimum_disk_free_bytes:
        reasons.append("disk_free_below_threshold")
    return reasons


class LinuxGB10ResourceProbe:
    """Sonda host read-only; no importa Torch ni inicializa CUDA."""

    def __init__(self, *, disk_path: Path, samples: int = 5, interval_seconds: float = 2.0, sleep: Callable[[float], None] = time.sleep, ollama_observer=None):
        self.disk_path = disk_path
        self.samples = samples
        self.interval_seconds = interval_seconds
        self.sleep = sleep
        self.ollama_observer = ollama_observer

    @staticmethod
    def _sample() -> dict[str, Any]:
        mem = {line.split(":", 1)[0]: int(line.split(":", 1)[1].strip().split()[0]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()}
        wanted = {"pswpin", "pswpout", "pgmajfault", "pgscan_direct", "pgsteal_direct", "oom_kill"}
        vmstat = {key: int(value) for key, value in (line.split() for line in Path("/proc/vmstat").read_text().splitlines()) if key in wanted}
        psi_rows = {}
        for line in Path("/proc/pressure/memory").read_text().splitlines():
            parts = line.split(); psi_rows[parts[0]] = float(dict(item.split("=", 1) for item in parts[1:])["avg10"])
        gpu = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,process_name", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=False)
        processes = []
        if gpu.returncode != 0:
            processes = ["NOT_VERIFIED"]
        else:
            for line in gpu.stdout.splitlines():
                value = line.strip()
                if value and value.split(",", 1)[0].strip() != str(os.getpid()):
                    processes.append(value)
        return {"available": mem["MemAvailable"], "swap_used": mem["SwapTotal"] - mem["SwapFree"], "vmstat": vmstat, "psi": max(psi_rows.values()), "gpu": processes}

    def snapshot(self) -> Mapping[str, Any]:
        rows = []
        for index in range(self.samples):
            rows.append(self._sample())
            if index + 1 < self.samples:
                self.sleep(self.interval_seconds)
        first, last = rows[0], rows[-1]
        deltas = {key: last["vmstat"][key] - first["vmstat"][key] for key in first["vmstat"]}
        available = [row["available"] for row in rows]
        if self.ollama_observer is not None:
            ollama_models = self.ollama_observer()
        else:
            ollama = subprocess.run(["ollama", "ps"], capture_output=True, text=True, check=False)
            if ollama.returncode != 0:
                ollama_models = ["NOT_VERIFIED"]
            else:
                lines = [line.strip() for line in ollama.stdout.splitlines() if line.strip()]
                ollama_models = lines[1:] if lines and lines[0].casefold().startswith("name") else lines
        return {
            "host_available_bytes": min(available),
            "host_available_spread_bytes": max(available) - min(available),
            "memory_psi_avg10": max(row["psi"] for row in rows),
            "swap_used_bytes": max(row["swap_used"] for row in rows),
            "foreign_cuda_processes": sorted({process for row in rows for process in row["gpu"]}),
            "ollama_models": ollama_models,
            "vmstat_deltas": deltas,
            "blocking_vmstat_deltas": {key: value for key, value in deltas.items() if key != "pgmajfault" and value != 0},
            "diagnostic_pgmajfault_delta": deltas.get("pgmajfault"),
            "disk_free_bytes": shutil.disk_usage(self.disk_path).free,
            "samples": rows,
        }


class DQPilotRuntime:
    """Lifecycle serializado one-shot/residente con autorizaciones por request."""

    def __init__(self, *, backend: DQPilotBackend, probe: ResourceProbe, policy: RuntimePolicy, outcome_schema: Mapping[str, Any], clock: Callable[[], float] = time.monotonic, stage_sink=None, cpu_only=False):
        self.backend = backend
        self.probe = probe
        self.policy = policy
        self.outcome_schema = outcome_schema
        self.clock = clock
        self.stage_sink = stage_sink
        self.cpu_only = cpu_only
        self.state = "NEW"
        self.load_count = 0
        self.generate_count = 0
        self.request_sequence = 0
        self.last_activity: float | None = None
        self.completed_request_ids: set[str] = set()
        self.completed_rounds: set[int] = set()
        self.session_id: str | None = None
        self._lock = threading.Lock()

    def _stage(self, stage: str, **detail: Any) -> None:
        if self.stage_sink is not None:
            try:
                self.stage_sink.emit(stage, detail)
            except Exception as error:
                raise DQPilotRuntimeError("MONITOR_INTEGRITY_FAILURE", "monitor", type(error).__name__) from error

    def execute(self, *, request_path: Path, authorization: Mapping[str, Any], operation_root: Path, identities: Mapping[str, str]) -> dict[str, Any]:
        acquired = self._lock.acquire(timeout=self.policy.lock_timeout_seconds)
        if not acquired:
            raise DQPilotRuntimeError("RUNTIME_BUSY", "admission", "runtime ocupado")
        request = None
        request_sha = None
        started = self.clock()
        loaded_this_call = False
        try:
            if self.state in {"CLOSED", "FAILED"}:
                raise DQPilotRuntimeError("RUNTIME_FAILED", "admission", f"runtime {self.state}")
            request, request_sha = load_and_validate_request(request_path)
            concise = is_concise_request(request)
            ats_sequential = getattr(self.backend, "ats_adaptive_cuda", False)
            if concise and (not (self.cpu_only or ats_sequential) or self.policy.mode != "one_shot"):
                raise DQPilotRuntimeError("REQUEST_INVALID", "admission", "Flexible requiere CPU one-shot")
            if self.session_id is None:
                self.session_id = request.get("session_id")
            elif request.get("session_id") != self.session_id:
                raise DQPilotRuntimeError("REQUEST_INVALID", "admission", "request pertenece a otra sesión")
            if request["request_id"] in self.completed_request_ids or request["round_index"] in self.completed_rounds:
                raise DQPilotRuntimeError("REQUEST_INVALID", "admission", "request o ronda ya ejecutados en esta sesión")
            if self.generate_count >= self.policy.maximum_requests_per_session:
                raise DQPilotRuntimeError("AUTHORIZATION_SCOPE_MISMATCH", "admission", "máximo de requests de la sesión")
            if self.request_sequence == 0:
                self._stage("PRELOAD", request_id=request["request_id"], request_sequence=1)
            validate_authorization(authorization, request_sha256=request_sha, runtime_sha256=identities["runtime_sha256"], runtime_implementation_sha256=identities["runtime_implementation_sha256"], checkpoint_manifest_sha256=identities["checkpoint_manifest_sha256"], worker_sha256=identities["worker_sha256"], execution_supervisor_sha256=identities["execution_supervisor_sha256"], panel_artifact_sha256=identities["panel_artifact_sha256"], ranking_artifact_sha256=identities["ranking_artifact_sha256"], configuration_sha256=identities["configuration_sha256"], preflight_sha256=identities["preflight_sha256"], source_panel_sha256=request["source_panel_sha256"], source_ranking_sha256=request["source_ranking_sha256"], output_root=str(operation_root), normalized_runtime_sha256=identities.get("normalized_runtime_sha256"), checkpoint_root=identities.get("checkpoint_root"), checkpoint_auxiliary_sha256=identities.get("checkpoint_auxiliary_sha256"), panel_ranking_lineage_sha256=identities.get("panel_ranking_lineage_sha256"), source_package_manifest_sha256=identities.get("source_package_manifest_sha256"), failed_run_manifest_sha256=identities.get("failed_run_manifest_sha256"), mode=self.policy.mode, cpu_only=self.cpu_only, image_count=len(request["images"]),
                                   adaptive_visual=request.get("visual_profile") == ADAPTIVE, ats_sequential=ats_sequential)
            snapshot = dict(self.probe.snapshot())
            resource_snapshot = getattr(self.backend, "resource_snapshot", None)
            if callable(resource_snapshot):
                snapshot["backend"] = dict(resource_snapshot())
            reasons = evaluate_resource_guard(snapshot, self.policy)
            if reasons:
                raise DQPilotRuntimeError("MEMORY_PRESSURE_BLOCKED", "resource_guard", ",".join(reasons))
            operation_root.mkdir(parents=True, exist_ok=True)
            if self.state == "NEW":
                if self.policy.mode == "resident" and self.load_count > 0:
                    self.state = "FAILED"
                    raise DQPilotRuntimeError("RUNTIME_FAILED", "load", "sesión residente no permite recarga tras unload")
                if self.load_count >= self.policy.maximum_model_loads_per_session:
                    raise DQPilotRuntimeError("AUTHORIZATION_SCOPE_MISMATCH", "load", "presupuesto de cargas agotado")
                self.state = "LOADING"
                self._stage("MODEL_LOADING", load_sequence=self.load_count + 1)
                try:
                    load_metrics = dict(self.backend.load())
                except DQPilotRuntimeError:
                    raise
                except Exception as error:
                    raise DQPilotRuntimeError("BACKEND_LOAD_FAILED", "load", type(error).__name__) from error
                self.load_count += 1
                loaded_this_call = True
                self.state = "READY"
                self._stage("MODEL_READY", load_count=self.load_count)
            else:
                load_metrics = {"cache_hit": True, "load_ms": 0.0}
            self._stage("PROCESSING", request_id=request["request_id"])
            self.state = "GENERATING"
            self._stage("GENERATING", request_id=request["request_id"])
            transaction = GenerationTransaction.prepare(operation_root, request_sha256=request_sha, request_id=request["request_id"])
            transaction.mark_generate_started()
            try:
                generation = dict(self.backend.generate(request=request, request_root=request_path.parent))
            except DQPilotRuntimeError:
                raise
            except Exception as error:
                raise DQPilotRuntimeError("BACKEND_GENERATE_FAILED", "generation", type(error).__name__) from error
            self.generate_count += 1
            if generation.get("raw_output") is None:
                raise DQPilotRuntimeError("BACKEND_GENERATE_FAILED", "generation", "raw output ausente")
            private = transaction.commit_private(generation["raw_output"], {key: value for key, value in generation.items() if key != "raw_output"})
            transaction.validation_started()
            prior_questions = request.get("history", {}).get("prior_questions", [])
            abstention_reason = None
            try:
                if request.get("automatic_abstention"):
                    try:
                        kind, body = abstention.parse_output(
                            generation["raw_output"], generation.get("termination_reason"),
                            contract=request.get("abstention_format", abstention.CONTRACT),
                        )
                    except ValueError as error:
                        raise DQPilotHostError(["native_output:invalid_flexible_decision"]) from error
                    if kind == "no_useful_question":
                        abstention_reason = body
                        checked = {"public_question": None}
                    else:
                        checked = project_flexible_round(
                            generation["raw_output"], request=request, request_sha256=request_sha,
                        )
                elif is_batch(request):
                    if generation.get("termination_reason") not in (BATCH_REASON,"eos_or_stop_token"):
                        raise DQPilotHostError(["batch:termination_incomplete"])
                    checked = project_batch(generation["raw_output"], request=request, request_sha256=request_sha)
                elif concise:
                    reason = generation.get("termination_reason")
                    if reason != "eos_or_stop_token" and not (
                            uses_question_stop(request) and reason == "question_block_closed"):
                        raise DQPilotHostError(["native_output:termination_incomplete"])
                    checked = project_flexible_round(
                        generation["raw_output"], request=request, request_sha256=request_sha,
                    )
                else:
                    checked = validate_native_question(generation["raw_output"], history_questions=prior_questions, outcome_schema=self.outcome_schema)
            except DQPilotHostError as error:
                transaction.host_decision(decision="REJECT", reasons=list(error.reasons), question=None, raw_commit_sha256=private["raw_commit_sha256"])
                transaction.terminal(status="HOST_REJECTED")
                raise DQPilotRuntimeError("PUBLIC_OUTPUT_INVALID", "validation", ",".join(error.reasons)) from error
            host_decision = transaction.host_decision(decision="ACCEPT", reasons=[abstention_reason] if abstention_reason else [], question=checked["public_question"], raw_commit_sha256=private["raw_commit_sha256"])
            result = {
                "schema_version": "1.0", "contract_version": RESULT_CONTRACT,
                "status": "generated", "request_id": request["request_id"],
                "request_sha256": request_sha, "panel_sha256": request["source_panel_sha256"],
                "source_ranking_sha256": request["source_ranking_sha256"],
                "question": checked["public_question"], "raw_output_sha256": private["raw_output_sha256"],
                "private_output_retained": True, "private_output_sha256": private["private_output_sha256"],
                "raw_commit_sha256": private["raw_commit_sha256"], "host_decision_sha256": host_decision["sha256"],
                "reasoning_public": False, "ground_truth_used": False,
                "host_validation": {"format": True, "text_safety": True, "exact_redundancy": True},
            }
            if abstention_reason:
                result.update(
                    contract_version=request.get("abstention_format", abstention.CONTRACT),
                    kind="no_useful_question",
                    reason=abstention_reason,
                    host_validation={"structure": "accepted", "semantic": "not_evaluated"},
                )
            self.request_sequence += 1
            self.completed_request_ids.add(request["request_id"])
            self.completed_rounds.add(request["round_index"])
            self.last_activity = self.clock()
            self.state = "READY"
            self._stage("IDLE", request_id=request["request_id"], generate_count=self.generate_count)
            telemetry = {
                "schema_version": "1.0", "contract_version": TELEMETRY_CONTRACT,
                "request_id": request["request_id"], "request_sha256": request_sha,
                "mode": self.policy.mode, "request_sequence": self.request_sequence,
                "model_loads_total": self.load_count, "generate_calls_total": self.generate_count,
                "loaded_this_call": loaded_this_call, "load": load_metrics,
                "generation": {key: value for key, value in generation.items() if key != "raw_output"},
                "resource_guard": snapshot, "wall_ms": (self.clock() - started) * 1000,
                "automatic_retries": 0, "fallbacks": 0, "private_reasoning_exposed": False,
            }
            atomic_private_json(operation_root / "telemetry.json", telemetry)
            result["telemetry_sha256"] = sha256_file(operation_root / "telemetry.json")
            if self.policy.mode == "one_shot":
                release = self._release_locked("one_shot_complete")
                atomic_private_json(operation_root / "release.json", release)
                result["release_sha256"] = sha256_file(operation_root / "release.json")
            transaction.public_projection(result)
            atomic_private_json(operation_root / "public-result.json", result)
            transaction.terminal(status="PUBLISHED")
            return result
        except GenerationTransactionError as error:
            try:
                if 'transaction' in locals() and transaction.journal_path.exists() and transaction.journal().get("state") not in {"PRIVATE_RAW_COMMITTED", "HOST_ACCEPTED", "HOST_REJECTED", "PUBLIC_PROJECTION_COMMITTED", "TERMINAL_COMMITTED"}:
                    transaction._state("UNCERTAIN", persistence_error_code=error.code, persistence_error_stage=error.stage)
            except Exception:
                pass
            self.state = "FAILED"
            try:
                release = self._release_locked("private_persistence_failure")
                atomic_private_json(operation_root / "release.json", release)
            except Exception:
                self.state = "FAILED"
            raise DQPilotRuntimeError("PRIVATE_PERSISTENCE_FAILED", error.stage, error.code) from error
        except DQPilotRuntimeError as error:
            failure = {"schema_version": "1.0", "contract_version": "dq-pilot14-runtime-failure-v1", "status": "failed", "code": error.code, "stage": error.stage, "error_type": type(error).__name__, "message": str(error)[:500], "request_sha256": request_sha, "model_loads": self.load_count, "generate_calls": self.generate_count, "retry_permitted": False}
            operation_root.mkdir(parents=True, exist_ok=True)
            atomic_private_json(operation_root / "failure.json", failure)
            if self.state in {"LOADING", "READY", "GENERATING"}:
                try:
                    release = self._release_locked("runtime_failure")
                    atomic_private_json(operation_root / "release.json", release)
                except Exception:
                    self.state = "FAILED"
            raise
        finally:
            self._lock.release()

    def _release_locked(self, reason: str) -> dict[str, Any]:
        self.state = "RELEASING"
        self._stage("RELEASING", reason=reason)
        try:
            release = dict(self.backend.release(reason=reason))
        except Exception as error:
            self.state = "FAILED"
            raise DQPilotRuntimeError("BACKEND_RELEASE_FAILED", "release", type(error).__name__) from error
        residual = int(release.get("cuda_allocated_after_release_bytes", 0)) > 0
        if residual and self.policy.mode == "resident":
            self.state = "FAILED"
        else:
            self.state = "CLOSED" if self.policy.mode == "one_shot" or reason == "operator_close" else "NEW"
        return {"schema_version": "1.0", "contract_version": "dq-pilot14-release-v1", "reason": reason, **release, "exit_required": residual, "runtime_state": self.state}

    def reap_if_needed(self, *, memory_pressure: bool = False) -> bool:
        if not self._lock.acquire(blocking=False):
            return False
        try:
            if self.state != "READY":
                return False
            idle = self.policy.idle_unload_seconds is not None and self.last_activity is not None and self.clock() - self.last_activity >= self.policy.idle_unload_seconds
            if not idle and not memory_pressure:
                return False
            self._release_locked("memory_pressure" if memory_pressure else "idle_timeout")
            return True
        finally:
            self._lock.release()

    def close(self) -> Mapping[str, Any]:
        with self._lock:
            if self.state in {"CLOSED", "NEW"}:
                self.state = "CLOSED"
                return {"status": "already_released", "runtime_state": self.state}
            if self.state == "FAILED":
                raise DQPilotRuntimeError("RUNTIME_FAILED", "release", "runtime fallido")
            return self._release_locked("operator_close")


def _load_pretrained_weights(loader, model_root, *, sequential, **kwargs):
    """Opción upstream acotada a la carga en el proceso dedicado y sellado."""
    if not sequential:
        return loader(model_root, **kwargs)
    switch = 'HF_DEACTIVATE_ASYNC_LOAD'
    previous = os.environ.get(switch)
    os.environ[switch] = '1'
    try:
        return loader(model_root, **kwargs)
    finally:
        if previous is None:
            os.environ.pop(switch, None)
        else:
            os.environ[switch] = previous


def _verify_cpu_mapped_weights(model, model_root, dtype, *, maps_path=Path('/proc/self/maps')):
    """Fail closed before CUDA transfer if the CPU model is not backed by the sealed shards."""
    index = json.loads((model_root/'model.safetensors.index.json').read_bytes())
    names = set(index['weight_map'].values())
    paths = {str(model_root/name) for name in names if Path(name).name == name and name.endswith('.safetensors')}
    if not paths or len(paths) != len(names):
        raise DQPilotRuntimeError('BACKEND_LOAD_FAILED', 'cpu_mapped_weights', 'rutas de shards divergentes')
    ranges = []
    for line in maps_path.read_text().splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) == 6 and fields[5] in paths:
            ranges.append(tuple(int(value, 16) for value in fields[0].split('-')))
    count = 0
    for tensor in model.parameters():
        ptr = tensor.data_ptr()
        end = ptr + tensor.numel() * tensor.element_size()
        if (tensor.device.type != 'cpu' or tensor.dtype != dtype or not tensor.is_contiguous()
                or not any(lo <= ptr < end <= hi for lo, hi in ranges)):
            raise DQPilotRuntimeError('BACKEND_LOAD_FAILED', 'cpu_mapped_weights', 'peso BF16 no respaldado por un shard')
        count += 1
    if count != len(index['weight_map']):
        raise DQPilotRuntimeError('BACKEND_LOAD_FAILED', 'cpu_mapped_weights', 'recuento de pesos mapeados divergente')
    return count


def _transfer_cpu_mapped_weights(model, model_root, dtype, target):
    count = _verify_cpu_mapped_weights(model, model_root, dtype)
    print(f'DQ-Pilot CPU mmap: {count}/{count} pesos comprobados; empieza la transferencia', flush=True)
    # Module.to uses the public in-place conversion, without retaining a CPU state_dict.
    if model.to(target, non_blocking=False) is not model:
        raise DQPilotRuntimeError('BACKEND_LOAD_FAILED', 'cuda_transfer', 'transferencia no conservó la instancia')
    return count


class TransformersGB10Backend:
    """Backend real con imports perezosos; construirlo no toca CUDA."""
    execution_device = "cuda:0"

    def __init__(self, *, model_root: Path, runtime_manifest: RuntimeManifestSpec, sequential_weight_load: bool = False,
                 cpu_mmap_then_cuda: bool = False):
        if not isinstance(runtime_manifest, RuntimeManifestSpec):
            raise DQPilotRuntimeError("RUNTIME_MANIFEST_INVALID", "static_contract", "backend requiere RuntimeManifestSpec v2")
        if model_root.resolve() != Path(runtime_manifest.checkpoint_root).resolve():
            raise DQPilotRuntimeError("RUNTIME_MANIFEST_INVALID", "static_contract", "model_root divergente del runtime normalizado")
        self.model_root = model_root
        self.runtime_manifest = runtime_manifest
        self.sequential_weight_load = sequential_weight_load
        if cpu_mmap_then_cuda and not sequential_weight_load:
            raise DQPilotRuntimeError('RUNTIME_MANIFEST_INVALID', 'static_contract', 'CPU mmap requiere carga secuencial')
        self.cpu_mmap_then_cuda = cpu_mmap_then_cuda
        self.model = self.processor = self.torch = None
        self._identity = {"backend": "transformers-gb10-bf16-sdpa-v1", "model_id": EXPECTED_MODEL_ID, "revision": EXPECTED_REVISION, "device_map": {"": "cuda:0"}, "dtype": "bfloat16", "attention": "sdpa"}

    @property
    def identity(self) -> Mapping[str, Any]:
        return self._identity

    def load(self) -> Mapping[str, Any]:
        started = time.perf_counter()
        import torch
        import transformers
        from transformers import AutoConfig, AutoProcessor, Qwen2_5_VLForConditionalGeneration
        expected = self.runtime_manifest.versions
        if platform.machine() != self.runtime_manifest.architecture or torch.__version__ != expected.torch or transformers.__version__ != expected.transformers or torch.version.cuda != expected.cuda_build:
            raise DQPilotRuntimeError("BACKEND_LOAD_FAILED", "runtime_identity", "runtime efectivo divergente")
        if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
            raise DQPilotRuntimeError("BACKEND_LOAD_FAILED", "runtime_identity", "se requiere una GPU visible")
        torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats(0)
        config = AutoConfig.from_pretrained(self.model_root, local_files_only=True)
        config._attn_implementation = self.runtime_manifest.attention
        self.processor = AutoProcessor.from_pretrained(self.model_root, local_files_only=True)
        self.model = _load_pretrained_weights(
            Qwen2_5_VLForConditionalGeneration.from_pretrained, self.model_root, sequential=self.sequential_weight_load,
            config=config, local_files_only=True, dtype=torch.bfloat16, attn_implementation=self.runtime_manifest.attention,
            device_map=None if self.cpu_mmap_then_cuda else dict(self.runtime_manifest.device_map),
            low_cpu_mem_usage=True, use_safetensors=True,
        )
        transfer_metrics = {}
        if self.cpu_mmap_then_cuda:
            transfer_start = time.perf_counter()
            count = _transfer_cpu_mapped_weights(self.model, self.model_root, torch.bfloat16, 'cuda:0')
            torch.cuda.synchronize(0)
            transfer_metrics = {"weight_load_variant": "cpu_safetensors_mmap_then_cuda", "cpu_mapped_parameters": count,
                                "cuda_transfer_ms": (time.perf_counter() - transfer_start) * 1000}
            print('DQ-Pilot CPU mmap: transferencia CUDA completada', flush=True)
        self.model.eval(); torch.cuda.synchronize(0)
        if sum(parameter.numel() for parameter in self.model.parameters()) != self.runtime_manifest.parameter_count or {str(parameter.device) for parameter in self.model.parameters()} != {"cuda:0"} or {str(parameter.dtype) for parameter in self.model.parameters()} != {"torch.bfloat16"}:
            raise DQPilotRuntimeError("BACKEND_LOAD_FAILED", "model_identity", "placement/dtype/parámetros divergentes")
        configured_eos = self.model.generation_config.eos_token_id
        configured_eos = [configured_eos] if isinstance(configured_eos, int) else list(configured_eos or [])
        if configured_eos != GENERATION["eos_token_ids"] or self.processor.tokenizer.pad_token_id != GENERATION["pad_token_id"]:
            raise DQPilotRuntimeError("BACKEND_LOAD_FAILED", "generation_identity", "tokens especiales divergentes")
        self.torch = torch
        return {"cache_hit": False, "load_ms": (time.perf_counter() - started) * 1000,
                **({"sequential_weight_load_requested": True} if self.sequential_weight_load else {}),
                **transfer_metrics,
                "cuda_allocated_bytes": torch.cuda.memory_allocated(0), "cuda_reserved_bytes": torch.cuda.memory_reserved(0),
                "device_name": torch.cuda.get_device_name(0), "compute_capability": list(torch.cuda.get_device_capability(0))}

    def generate(self, *, request: Mapping[str, Any], request_root: Path) -> Mapping[str, Any]:
        from PIL import Image
        images = {}
        preparation_started = time.perf_counter()
        try:
            for row in request["images"]:
                with Image.open(request_root / row["logical_path"]) as image:
                    images[row["image_ref"]] = image.convert("RGB").copy()
            messages = []
            image_order = []
            for message in request["native_messages"]:
                if isinstance(message["content"], str):
                    messages.append(message); continue
                content = []
                for item in message["content"]:
                    if item["type"] == "image":
                        image_order.append(item["image_ref"]); content.append({"type": "image", "image": images[item["image_ref"]]})
                    else:
                        content.append(item)
                messages.append({"role": message["role"], "content": content})
            inputs = self.processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt")
        finally:
            for image in images.values(): image.close()
        preparation_ms = (time.perf_counter() - preparation_started) * 1000
        expectation = request.get("processor_expectation")
        observed_grid = inputs["image_grid_thw"].tolist() if "image_grid_thw" in inputs else []
        observed_shape = list(inputs["pixel_values"].shape) if "pixel_values" in inputs else []
        observed_tokens = int(inputs.input_ids.shape[1])
        if not isinstance(expectation, Mapping) or set(expectation) != {"profile", "preprocessing", "image_order", "input_tokens", "pixel_values_shape", "image_grid_thw"} or type(expectation.get("profile")) is not str or expectation.get("preprocessing") != "rgb-convert-no-exif-transpose" or expectation.get("image_order") != [r["image_ref"] for r in request["images"]] or type(expectation.get("input_tokens")) is not int or not isinstance(expectation.get("pixel_values_shape"), list) or not isinstance(expectation.get("image_grid_thw"), list):
            raise DQPilotRuntimeError("REQUEST_INVALID", "processor", "perfil processor no congelado")
        profile = multi_profile(request.get("session_id"))
        ats_cuda = (getattr(self, "ats_adaptive_cuda", False) and profile == "DEV"
                    and request.get("visual_profile") == ADAPTIVE and not request.get("automatic_abstention"))
        if profile:
            visual_tokens = sum(t*h*w//4 for t,h,w in observed_grid)
            max_positions = self.model.config.text_config.max_position_embeddings
            if (self.execution_device != "cpu" and not ats_cuda) or (profile != "DEV" and visual_tokens != PROFILES[profile]["visual_tokens"]) or observed_tokens + GENERATION["max_new_tokens"] > max_positions:
                raise DQPilotRuntimeError("REQUEST_INVALID", "processor", "presupuesto multivisual divergente")
        if image_order != expectation["image_order"] or observed_grid != expectation["image_grid_thw"] or observed_shape != expectation["pixel_values_shape"] or observed_tokens != expectation["input_tokens"]:
            raise DQPilotRuntimeError("REQUEST_INVALID", "processor", "processor H27 divergente")
        if self.execution_device == "cpu":
            if any(tensor.device.type != "cpu" for tensor in inputs.values()):
                raise DQPilotRuntimeError("REQUEST_INVALID", "processor", "entrada fuera de CPU")
        else:
            inputs = inputs.to(self.execution_device)
        timer = _FirstTokenTimer(time.perf_counter, getattr(self, "on_first_token", None))
        stop = None
        stop_options = {}
        if uses_question_stop(request):
            if self.execution_device != "cpu" and not ats_cuda:
                raise DQPilotRuntimeError("REQUEST_INVALID", "generation", "parada experimental exclusiva CPU")
            from transformers import StoppingCriteriaList
            from research.dq_pilot_question_stop import GeneratedQuestionStop
            if request.get("automatic_abstention"):
                stop = abstention.generation_stopper(
                    self.processor.tokenizer, observed_tokens, GENERATION["eos_token_ids"],
                    contract=request.get("abstention_format", abstention.CONTRACT),
                )
            else:
                stop = GeneratedQuestionStop(self.processor.tokenizer, observed_tokens, GENERATION["eos_token_ids"], batch=is_batch(request))
            stop_options["stopping_criteria"] = StoppingCriteriaList([stop])
            recovery = request.get("question_recovery", {})
            if ats_cuda or recovery.get("version") == "dq-flexible-admission-v11-variable-panel":
                from transformers import LogitsProcessorList
                from scripts.dq_exact_question_repetition import ExactQuestionRepetition

                opening = request["native_messages"][1]["content"][0]["text"]
                focus = opening.partition("Propiedad pendiente para comprobar en el panel: ")[2].split(". ", 1)[0]
                exact_repeat = ExactQuestionRepetition(
                    self.processor.tokenizer, observed_tokens, request["history"]["prior_questions"],
                    physical_question=True,
                    presence_probe=focus.startswith(("presencia de ", "arbolado ")),
                    require_concrete_question=(request["round_index"] == 2
                                       and request.get("question_recovery", {}).get("retry") == "semantic"),
                )
                exact_repeat.bind_semantic_retry(request.get("question_recovery"))
                timer.on_generated_token = exact_repeat.observe
                stop_options["logits_processor"] = LogitsProcessorList([exact_repeat])
        on_model_generate = getattr(self, 'on_model_generate', None)
        if on_model_generate is not None:
            on_model_generate()
        started = time.perf_counter()
        with self.torch.inference_mode():
            output = self.model.generate(**inputs, do_sample=False, num_beams=1, max_new_tokens=1024, repetition_penalty=1.05, eos_token_id=GENERATION["eos_token_ids"], pad_token_id=GENERATION["pad_token_id"], use_cache=True, streamer=timer, return_dict_in_generate=True, **stop_options)
        if self.execution_device != "cpu":
            self.torch.cuda.synchronize(0)
        generation_ms = (time.perf_counter() - started) * 1000
        input_tokens = int(inputs.input_ids.shape[1])
        if output.sequences.device.type != self.execution_device.split(':')[0]:
            raise DQPilotRuntimeError("BACKEND_GENERATE_FAILED", "generation", "salida fuera del dispositivo configurado")
        token_ids = output.sequences[0, input_tokens:].detach().cpu().tolist()
        raw = self.processor.decode(token_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        generated = len(token_ids)
        metrics = {"raw_output": raw, "image_preparation_ms": preparation_ms, "input_tokens": input_tokens, "generated_tokens": generated, "generation_ms": generation_ms, "time_to_first_token_ms": (timer.first_token_at - started) * 1000 if timer.first_token_at else None, "tokens_per_second": generated / (generation_ms / 1000) if generation_ms > 0 else None, "image_grid_thw": observed_grid, "pixel_values_shape": observed_shape, "termination_reason": "eos_or_stop_token" if token_ids and token_ids[-1] in GENERATION["eos_token_ids"] else "maximum_new_tokens" if generated >= 1024 else "other"}
        if stop is not None and stop.matched_at == generated and token_ids[-1] not in GENERATION["eos_token_ids"]:
            from research.dq_pilot_question_stop import QUESTION_CLOSED
            metrics["termination_reason"] = (
                stop.termination_reason if request.get("automatic_abstention")
                else BATCH_REASON if is_batch(request) else QUESTION_CLOSED
            )
            if stop.token_overhang:
                if not raw.endswith(stop.token_overhang):
                    raise DQPilotRuntimeError("BACKEND_GENERATE_FAILED", "generation", "frontera de cierre divergente")
                metrics["raw_output"] = raw.removesuffix(stop.token_overhang)
                metrics["question_stop_token_overhang"] = stop.token_overhang
        if timer.on_generated_token is not None:
            metrics["exact_repeat_masked_steps"] = exact_repeat.masked_steps
        if self.execution_device != "cpu":
            metrics.update(cuda_peak_allocated_bytes=self.torch.cuda.max_memory_allocated(0),
                           cuda_peak_reserved_bytes=self.torch.cuda.max_memory_reserved(0))
        if (request.get("abstention_format") == abstention.COMPACT_CONTRACT
                or multi_profile(request["session_id"]) == "DEV" and not request.get("automatic_abstention")):
            metrics["termination_evidence"] = abstention.termination_evidence(
                self.processor.tokenizer, token_ids, eos_ids=GENERATION["eos_token_ids"],
                pad_id=GENERATION["pad_token_id"], maximum=GENERATION["max_new_tokens"],
                stopper=stop, reason=metrics["termination_reason"],
            )
        del output, inputs, messages, images
        return metrics

    def resource_snapshot(self) -> Mapping[str, Any]:
        if self.torch is None:
            return {"model_resident": False, "cuda_allocated_bytes": 0, "cuda_reserved_bytes": 0}
        return {"model_resident": self.model is not None, "cuda_allocated_bytes": self.torch.cuda.memory_allocated(0), "cuda_reserved_bytes": self.torch.cuda.memory_reserved(0), "cuda_peak_allocated_bytes": self.torch.cuda.max_memory_allocated(0), "cuda_peak_reserved_bytes": self.torch.cuda.max_memory_reserved(0)}

    def release(self, *, reason: str) -> Mapping[str, Any]:
        started = time.perf_counter()
        self.model = None; self.processor = None
        gc.collect()
        if self.torch is not None:
            self.torch.cuda.empty_cache()
            try: self.torch.cuda.synchronize(0)
            except Exception: pass
            allocated = self.torch.cuda.memory_allocated(0); reserved = self.torch.cuda.memory_reserved(0)
        else:
            allocated = reserved = 0
        status = "IN_PROCESS_RELEASE_COMPLETE" if allocated == 0 and reserved == 0 else "IN_PROCESS_RESIDUAL_ALLOCATIONS"
        self.torch = None
        return {"status": status, "release_ms": (time.perf_counter() - started) * 1000, "cuda_allocated_after_release_bytes": allocated, "cuda_reserved_after_release_bytes": reserved}


class _FirstTokenTimer:
    def __init__(self, clock: Callable[[], float], on_first_token=None):
        self.clock = clock; self.calls = 0; self.first_token_at = None
        self.on_first_token = on_first_token
        self.on_generated_token = None
    def put(self, value) -> None:
        self.calls += 1
        if self.calls == 2:
            self.first_token_at = self.clock()
            if self.on_first_token is not None:
                self.on_first_token()
        if self.calls > 1 and self.on_generated_token is not None:
            self.on_generated_token(value.item())
    def end(self) -> None: pass


class DQPilotRuntimeExecutionPort:
    """Conecta PreparedDQPilotQuestionerAdapter con un runtime ya construido."""

    def __init__(self, *, runtime: DQPilotRuntime, authorization_resolver: Callable[[Path], tuple[Mapping[str, Any], Mapping[str, str]]]):
        self.runtime = runtime
        self.authorization_resolver = authorization_resolver

    def execute(self, *, request_path: Path, operation_root: Path) -> Mapping[str, Any]:
        authorization, identities = self.authorization_resolver(request_path)
        runtime_root = operation_root / "runtime"
        try:
            return self.runtime.execute(request_path=request_path, authorization=authorization, operation_root=runtime_root, identities=identities)
        except DQPilotRuntimeError as error:
            terminal_path, decision_path = runtime_root / "terminal-commit.json", runtime_root / "host-decision.json"
            if error.code == "PUBLIC_OUTPUT_INVALID" and terminal_path.is_file() and decision_path.is_file():
                terminal, decision = json.loads(terminal_path.read_text()), json.loads(decision_path.read_text())
                if terminal.get("status") == "HOST_REJECTED" and decision.get("decision") == "REJECT" and decision.get("publishable") is False:
                    request = json.loads(request_path.read_text())
                    return {"schema_version": "1.0", "contract_version": RESULT_CONTRACT, "status": "host_rejected", "request_id": request["request_id"], "request_sha256": sha256_file(request_path), "panel_sha256": request["source_panel_sha256"], "source_ranking_sha256": request["source_ranking_sha256"], "question": None, "private_output_retained": True, "reasoning_public": False, "ground_truth_used": False, "host_validation": {"status": "rejected", "reason_codes": decision.get("reason_codes", [])}, "host_decision_sha256": sha256_file(decision_path), "terminal_commit_sha256": sha256_file(terminal_path)}
            raise
