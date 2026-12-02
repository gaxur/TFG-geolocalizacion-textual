"""Frontera secuencial por artefactos para el primer turno development."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from .dialogue_en_cartographic_integration import CompiledRetrievalQuery, SpanishRoundSource
from .dialogue_multiquery import DialogueMultiqueryError, canonical

COMPILED_CONTRACT = "dialogue-development-compiled-query-v1"


def compiled_artifact_id(document: Mapping[str, Any]) -> str:
    payload = {key: document[key] for key in ("contract_version", "status", "query_id", "round", "spanish_source", "compiled_query", "provenance")}
    return "dialogue-development-compiled-query-sha256-" + hashlib.sha256(canonical(payload)).hexdigest()


def build_compiled_artifact(source: SpanishRoundSource, compiled: CompiledRetrievalQuery, *, worker_sha256: str, image_id: str) -> dict[str, Any]:
    if compiled.query_id != f"{source.query_id}-E{source.round_index}" or compiled.source_spanish_sha256 != source.spanish_text_sha256:
        raise DialogueMultiqueryError("consulta compilada no corresponde a la fuente española")
    document = {
        "schema_version": "1.0", "contract_version": COMPILED_CONTRACT, "artifact_id": "", "status": "compiled_qwen_worker_complete",
        "query_id": source.query_id, "round": source.round_index, "spanish_source": asdict(source), "compiled_query": asdict(compiled),
        "provenance": {"worker_sha256": worker_sha256, "container_image_id": image_id, "model_loads": 1, "model_calls": 1, "automatic_retries": 0, "network_used": False, "ground_truth_used": False, "references_used": False, "vlm_used": False}
    }
    document["artifact_id"] = compiled_artifact_id(document)
    return document


def validate_compiled_artifact(document: Mapping[str, Any], *, expected_query_id: str = "H26", expected_round: int | None = None) -> CompiledRetrievalQuery:
    round_index = document.get("round") if expected_round is None else expected_round
    if not isinstance(round_index, int) or round_index < 0 or document.get("contract_version") != COMPILED_CONTRACT or document.get("status") != "compiled_qwen_worker_complete" or document.get("query_id") != expected_query_id or document.get("round") != round_index:
        raise DialogueMultiqueryError("artefacto Qwen incompatible")
    if document.get("artifact_id") != compiled_artifact_id(document):
        raise DialogueMultiqueryError("hash interno del artefacto Qwen divergente")
    source = document["spanish_source"]; compiled = document["compiled_query"]
    if compiled["query_id"] != f"{expected_query_id}-E{round_index}" or compiled["round_index"] != round_index or compiled["language"] != "en" or compiled["variant"] != "en_cartographic":
        raise DialogueMultiqueryError(f"identidad EN{round_index} incompatible")
    if compiled["source_spanish_sha256"] != source["spanish_text_sha256"] or hashlib.sha256(compiled["text"].encode()).hexdigest() != compiled["text_sha256"]:
        raise DialogueMultiqueryError("lineage o hash EN0 divergente")
    if compiled.get("validation", {}).get("structurally_valid") is not True:
        raise DialogueMultiqueryError("EN0 no superó validación estructural")
    return CompiledRetrievalQuery(**compiled)


class FrozenCompiledQueryCompiler:
    """Entrega una única EN0 ya validada y rechaza cualquier otra fuente."""
    def __init__(self, artifact: Mapping[str, Any]):
        self.document = dict(artifact)
        self.compiled = validate_compiled_artifact(artifact, expected_query_id=artifact.get("query_id"), expected_round=artifact.get("round"))
        self.used = False

    @property
    def metadata(self) -> Mapping[str, Any]:
        return {"adapter": "frozen-compiled-query-v1", "artifact_id": self.document["artifact_id"], "calls": int(self.used)}

    def compile(self, source: SpanishRoundSource) -> CompiledRetrievalQuery:
        expected = self.document["spanish_source"]
        if self.used or source.query_id != expected["query_id"] or source.round_index != expected["round_index"] or source.spanish_text_sha256 != expected["spanish_text_sha256"] or source.spanish_text != expected["spanish_text"]:
            raise DialogueMultiqueryError("fuente española distinta de la autorizada para EN0")
        self.used = True
        return self.compiled


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def f511_worker_command(*, image: str, project_root: Path, output_root: Path, worker: str, arguments: Sequence[str], qwen_model_path: Path | None = None, clip_cache: Path | None = None, use_gpu: bool = True) -> list[str]:
    command = ["docker", "run", "--rm", "--network", "none", "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=1g"]
    if use_gpu:
        command.extend(["--gpus", "all"])
    command.extend(["-e", "HOME=/root", "-e", "HF_HOME=/tmp/huggingface", "-e", "GIT_CONFIG_COUNT=1", "-e", "GIT_CONFIG_KEY_0=safe.directory", "-e", "GIT_CONFIG_VALUE_0=/workspace/project/external/CVG-Text", "-v", f"{project_root.resolve()}:/workspace/project:ro", "-v", f"{output_root.resolve()}:/run-output:rw"])
    if qwen_model_path is not None:
        command.extend(["-v", f"{qwen_model_path.resolve()}:/models/Qwen3-8B:ro"])
    if clip_cache is not None:
        command.extend(["-v", f"{clip_cache.resolve()}:/root/.cache/clip:ro"])
    command.extend(["-w", "/workspace/project", "--entrypoint", "python", image, f"/workspace/project/{worker}", *arguments])
    return command


def run_h26_sequential(*, cohort: Mapping[str, Any], plan: Mapping[str, Any], output_root: Path, image: str, project_root: Path, qwen_model_path: Path, clip_cache: Path, f3_bundle: Path, runtime_config: Path, region_config: Path, cvg_utils_sha256: str, executor: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run, use_gpu: bool = True) -> dict[str, Any]:
    if plan.get("query_id") != "H26" or plan.get("action") != "start" or plan.get("runtime", {}).get("backend") != "f511-ephemeral-sequential-v1":
        raise DialogueMultiqueryError("plan H26 secuencial incompatible")
    if output_root.exists():
        raise DialogueMultiqueryError("output-root ya existe")
    query = next((row for row in cohort["queries"] if row["query_id"] == "H26"), None)
    if query is None or query["description_sha256"] != plan["description_sha256"]:
        raise DialogueMultiqueryError("H26 no corresponde al plan")
    output_root.mkdir(parents=True)
    qwen_request = {"contract_version": "dialogue-development-qwen-request-v1", "query_id": "H26", "round": 0, "description": query["description_es"], "description_sha256": query["description_sha256"]}
    (output_root / "qwen-request.json").write_bytes(canonical(qwen_request) + b"\n")
    qwen_command = f511_worker_command(image=image, project_root=project_root, output_root=output_root, worker="scripts/run_dialogue_development_qwen_worker.py", arguments=["--request", "/run-output/qwen-request.json", "--model-path", "/models/Qwen3-8B", "--output", "/run-output/compiled-query.json"], qwen_model_path=qwen_model_path, use_gpu=use_gpu)
    qwen_result = executor(qwen_command, capture_output=True, text=True, timeout=plan["runtime"]["qwen_timeout_seconds"])
    if qwen_result.returncode != 0:
        raise DialogueMultiqueryError(f"worker Qwen falló; CT2L no ejecutado: {qwen_result.stderr.strip()}")
    compiled_path = output_root / "compiled-query.json"
    if not compiled_path.is_file():
        raise DialogueMultiqueryError("worker Qwen no publicó EN0")
    artifact = json.loads(compiled_path.read_text())
    validate_compiled_artifact(artifact)
    ct2l_request = {"contract_version": "dialogue-development-ct2l-request-v1", "query_id": "H26", "round": 0, "description": query["description_es"], "description_sha256": query["description_sha256"], "compiled_artifact_sha256": sha256_file(compiled_path)}
    (output_root / "ct2l-request.json").write_bytes(canonical(ct2l_request) + b"\n")
    relative_f3 = f3_bundle.resolve().relative_to(project_root.resolve()).as_posix(); relative_runtime = runtime_config.resolve().relative_to(project_root.resolve()).as_posix(); relative_region = region_config.resolve().relative_to(project_root.resolve()).as_posix()
    ct2l_command = f511_worker_command(image=image, project_root=project_root, output_root=output_root, worker="scripts/run_dialogue_development_ct2l_worker.py", arguments=["--request", "/run-output/ct2l-request.json", "--compiled-query", "/run-output/compiled-query.json", "--runtime-config", f"/workspace/project/{relative_runtime}", "--region-config", f"/workspace/project/{relative_region}", "--f3-bundle", f"/workspace/project/{relative_f3}", "--clip-weights", "/root/.cache/clip/ViT-L-14-336px.pt", "--cvg-utils-sha256", cvg_utils_sha256, "--output", "/run-output/H26-state.json"], clip_cache=clip_cache, use_gpu=use_gpu)
    ct2l_result = executor(ct2l_command, capture_output=True, text=True, timeout=plan["runtime"]["ct2l_timeout_seconds"])
    if ct2l_result.returncode != 0:
        raise DialogueMultiqueryError(f"worker CT2L falló: {ct2l_result.stderr.strip()}")
    session_path = output_root / "H26-state.json"
    if not session_path.is_file():
        raise DialogueMultiqueryError("worker CT2L no publicó la sesión")
    session = json.loads(session_path.read_text())
    if session.get("query_id") != "H26" or session.get("status") != "awaiting_answer" or len(session.get("rounds", [])) != 1 or len(session.get("turns", [])) != 1 or session.get("rankings_frozen_before_reference_access") is not True:
        raise DialogueMultiqueryError("sesión H26 no se detuvo después de pregunta 1")
    if session["rounds"][0]["compiled_query"]["text_sha256"] != artifact["compiled_query"]["text_sha256"] or session["sequential_runtime"]["qwen_artifact_sha256"] != sha256_file(compiled_path):
        raise DialogueMultiqueryError("EN0 no se preservó entre workers")
    return {"session": session, "session_path": str(session_path), "compiled_path": str(compiled_path), "qwen_command": qwen_command, "ct2l_command": ct2l_command}
