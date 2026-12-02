"""Telemetria incremental sin contenido sensible para workers visuales."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import socket
import tempfile
import time
from typing import Any, Callable, Mapping
import uuid


TELEMETRY_CONTRACT = "dialogue-visual-question-telemetry-v1"


class TelemetryError(RuntimeError):
    pass


class JsonNormalizationError(TypeError):
    def __init__(self, path: str, value: Any, reason: str):
        self.path = path
        self.qualified_type = f"{type(value).__module__}.{type(value).__name__}"
        super().__init__(f"{reason} en {path}: {self.qualified_type}")


class AtomicWriteError(OSError):
    def __init__(self, phase: str, commit_state: str, error: BaseException):
        self.phase = phase
        self.commit_state = commit_state
        super().__init__(f"atomic_write {phase} ({commit_state}): {type(error).__name__}")


@dataclass(frozen=True)
class AtomicWriteResult:
    path: Path
    payload_sha256: str
    bytes_written: int
    committed: bool
    directory_synced: bool


def json_safe(value: Any, *, path: str = "$", seen: set[int] | None = None) -> Any:
    seen = seen if seen is not None else set()
    if value is None or isinstance(value, (str, int, float, bool)):
        if isinstance(value, float) and not math.isfinite(value):
            raise JsonNormalizationError(path, value, "float no finito")
        return value
    identity = id(value)
    if identity in seen:
        raise JsonNormalizationError(path, value, "estructura ciclica")
    module, name = type(value).__module__, type(value).__name__
    if isinstance(value, Mapping):
        seen.add(identity); output = {}
        try:
            for key, child in value.items():
                if not isinstance(key, str):
                    raise JsonNormalizationError(path, value, "clave no string")
                if key in output:
                    raise JsonNormalizationError(path, value, "clave duplicada")
                output[key] = json_safe(child, path=f"{path}.{key}", seen=seen)
            return output
        finally: seen.remove(identity)
    if isinstance(value, (list, tuple)):
        seen.add(identity)
        try:return [json_safe(child, path=f"{path}[{index}]", seen=seen) for index, child in enumerate(value)]
        finally:seen.remove(identity)
    if module.startswith("numpy"):
        if hasattr(value, "item") and not hasattr(value, "shape") or getattr(value, "shape", None) == ():
            return json_safe(value.item(), path=path, seen=seen)
        if hasattr(value, "tolist"):
            return json_safe(value.tolist(), path=path, seen=seen)
    if module.startswith("torch"):
        if name in {"dtype", "device"}: return str(value)
        if name == "Size": return [int(child) for child in value]
        if hasattr(value, "numel") and value.numel() == 1:return json_safe(value.item(),path=path,seen=seen)
        raise JsonNormalizationError(path,value,"tensor no escalar prohibido")
    if module.startswith("transformers") and name == "SizeDict":
        fields=("height","width","longest_edge","shortest_edge","max_height","max_width")
        return {field:json_safe(getattr(value,field,None),path=f"{path}.{field}",seen=seen) for field in fields if getattr(value,field,None) is not None}
    raise JsonNormalizationError(path, value, "tipo no soportado")


def _atomic_write(path: Path, document: Mapping[str, Any]) -> AtomicWriteResult:
    try:normalized=json_safe(document)
    except Exception as error:raise AtomicWriteError("normalize","not_committed",error) from error
    try:raw=(json.dumps(normalized,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    except Exception as error:raise AtomicWriteError("serialize","not_committed",error) from error
    digest=hashlib.sha256(raw).hexdigest()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary=None;committed=False;directory_synced=False
    try:
        fd,name=tempfile.mkstemp(prefix=f".{path.name}.",suffix=".tmp",dir=path.parent);temporary=Path(name);os.fchmod(fd,0o600)
        with os.fdopen(fd,"wb") as handle:handle.write(raw);handle.flush();os.fsync(handle.fileno())
        os.replace(temporary,path);committed=True
        directory_fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory_fd);directory_synced=True
        finally:os.close(directory_fd)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise OSError("verificacion SHA divergente")
        return AtomicWriteResult(path,digest,len(raw),True,directory_synced)
    except Exception as error:
        state="committed" if committed and path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest else "unknown" if committed else "not_committed"
        raise AtomicWriteError("verify" if committed else "write",state,error) from error
    finally:
        if temporary and temporary.exists():temporary.unlink()


def utc_now() -> str:return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")


def owner_identity() -> dict[str,Any]:
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip() if Path("/proc/sys/kernel/random/boot_id").is_file() else "unavailable"
    ticks=Path(f"/proc/{os.getpid()}/stat").read_text().split()[21] if Path(f"/proc/{os.getpid()}/stat").is_file() else "unavailable"
    return {"pid":os.getpid(),"hostname":socket.gethostname(),"boot_id":boot,"process_start_ticks":ticks}


def write_emergency_error(path:Path,*,primary:BaseException,request_id:str|None,context_id:str|None,active_stage:str|None,completed_stage:str|None,secondary_errors:tuple[BaseException,...]=()) -> None:
    def error_row(error):return {"type":type(error).__name__,"message":str(error)[:1000],"phase":getattr(error,"phase",None),"commit_state":getattr(error,"commit_state",None)}
    document={"schema_version":"1.0","contract_version":"dialogue-visual-worker-emergency-error-v1","status":"failed","primary_error":error_row(primary),"secondary_errors":[error_row(row) for row in secondary_errors],"request_id":request_id,"context_id":context_id,"active_stage":active_stage,"completed_stage":completed_stage,"automatic_retry":False,"recorded_at_utc":utc_now()}
    try:_atomic_write(path,document)
    except Exception:pass


write_json_atomic=_atomic_write


class TelemetryRecorder:
    def __init__(
        self,
        path: Path,
        *,
        profile_identity: Mapping[str, Any],
        request_id: str,
        context_id: str,
        clock: Callable[[], float] = time.perf_counter,
        persist_interval_seconds: float = 1.0,
        persist_every_tokens: int = 8,
    ):
        if persist_interval_seconds <= 0 or persist_every_tokens <= 0:
            raise TelemetryError("intervalos de telemetria invalidos")
        self.path = path
        self.clock = clock
        self.started = clock()
        self.last_persisted = self.started
        self.persist_interval_seconds = persist_interval_seconds
        self.persist_every_tokens = persist_every_tokens
        self.document = {
            "schema_version": "1.0",
            "contract_version": TELEMETRY_CONTRACT,
            "profile_identity": dict(profile_identity),
            "request_id": request_id,
            "context_id": context_id,
            "status": "running",
            "run_id":str(uuid.uuid4()),"created_at_utc":utc_now(),"updated_at_utc":utc_now(),"owner":owner_identity(),
            "active_stage": None,
            "completed_stage": "validated",
            "stages": {},
            "input": {
                "image_count": None,
                "original_dimensions": [],
                "pixel_values_shape": None,
                "image_grid_thw": None,
                "input_tokens": None,
                "visual_tokens": None,
                "processor": {},
            },
            "generation": {
                "maximum_new_tokens": None,
                "generated_tokens_observed": 0,
                "first_prefix_callback_ms": None,
                "first_token_ms": None,
                "latest_token_ms": None,
                "tokens_per_second_after_first": None,
                "stream_ended": False,
                "structured_decoder_metrics": None,
            },
            "resources": {},
            "timeout": None,
            "error": None,
            "automatic_retry": False,
            "elapsed_ms": 0.0,
        }
        self.persist()

    def _elapsed_ms(self) -> float:
        return max(0.0, (self.clock() - self.started) * 1000)

    def persist(self) -> None:
        candidate=copy.deepcopy(self.document);candidate["elapsed_ms"]=self._elapsed_ms();candidate["updated_at_utc"]=utc_now();_atomic_write(self.path,candidate);self.document=candidate
        self.last_persisted = self.clock()

    def start_stage(self, stage: str) -> None:
        if self.document["active_stage"] is not None:
            raise TelemetryError("otra etapa sigue activa")
        self.document["active_stage"] = stage
        self.document["stages"].setdefault(stage, {})["started_ms"] = self._elapsed_ms()
        self.document["stages"][stage]["completed_ms"] = None
        self.document["stages"][stage]["duration_ms"] = None
        self.persist()

    def complete_stage(self, stage: str) -> None:
        if self.document["active_stage"] != stage:
            raise TelemetryError("etapa completada fuera de orden")
        completed = self._elapsed_ms()
        row = self.document["stages"][stage]
        row["completed_ms"] = completed
        row["duration_ms"] = completed - row["started_ms"]
        self.document["active_stage"] = None
        self.document["completed_stage"] = stage
        self.persist()

    def record_input(self, **values: Any) -> None:
        unknown = set(values) - set(self.document["input"])
        if unknown:
            raise TelemetryError(f"campos input desconocidos: {sorted(unknown)}")
        normalized=json_safe(values,path="$.input");self.document["input"].update(normalized)
        self.persist()

    def record_generation_limit(self, maximum_new_tokens: int) -> None:
        self.document["generation"]["maximum_new_tokens"] = maximum_new_tokens
        self.persist()

    def record_first_prefix_callback(self, metrics: Mapping[str, Any] | None = None) -> None:
        generation = self.document["generation"]
        if generation["first_prefix_callback_ms"] is None:
            generation["first_prefix_callback_ms"] = self._elapsed_ms() - self.document["stages"]["generation"]["started_ms"]
            if metrics is not None:
                generation["structured_decoder_metrics"] = dict(metrics)
            self.persist()

    def record_lmfe(self, metrics: Mapping[str, Any]) -> None:
        self.record_structured_decoder(metrics)

    def record_structured_decoder(self, metrics: Mapping[str, Any]) -> None:
        self.document["generation"]["structured_decoder_metrics"] = dict(metrics)
        if self.clock() - self.last_persisted >= self.persist_interval_seconds:
            self.persist()

    def record_tokens(self, count: int) -> None:
        if count <= 0:
            return
        generation = self.document["generation"]
        before = generation["generated_tokens_observed"]
        generation["generated_tokens_observed"] += count
        elapsed = self._elapsed_ms() - self.document["stages"]["generation"]["started_ms"]
        if generation["first_token_ms"] is None:
            generation["first_token_ms"] = elapsed
        generation["latest_token_ms"] = elapsed
        if generation["generated_tokens_observed"] >= 2 and generation["latest_token_ms"] > generation["first_token_ms"]:
            generation["tokens_per_second_after_first"] = (generation["generated_tokens_observed"] - 1) / ((generation["latest_token_ms"] - generation["first_token_ms"]) / 1000)
        crossed = before // self.persist_every_tokens != generation["generated_tokens_observed"] // self.persist_every_tokens
        if before == 0 or crossed or self.clock() - self.last_persisted >= self.persist_interval_seconds:
            self.persist()

    def stream_ended(self) -> None:
        self.document["generation"]["stream_ended"] = True
        self.persist()

    def record_resources(self, label: str, resources: Mapping[str, Any] | None) -> None:
        self.document["resources"][label] = dict(resources) if resources is not None else None
        self.persist()

    def finish(self, *, status: str, timeout_stage: str | None = None, timeout_seconds: int | None = None, error_type: str | None = None, error_message: str | None = None) -> dict[str, Any]:
        if status not in {"completed", "failed", "timeout"}:
            raise TelemetryError("estado terminal invalido")
        if self.document["status"]!="running":raise TelemetryError("telemetria ya terminal")
        self.document["status"] = status
        if timeout_stage is not None:
            self.document["timeout"] = {"stage": timeout_stage, "limit_seconds": timeout_seconds}
        if error_type is not None:
            self.document["error"] = {"type": error_type, "message": (error_message or "")[:1000]}
        self.persist()
        return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        return copy.deepcopy(self.document)


def reconcile_stale_telemetry(path:Path,*,process_alive:Callable[[Mapping[str,Any]],bool],authorized:bool=False)->dict[str,Any]:
    document=json.loads(path.read_text())
    if document.get("status")!="running":return document
    alive=process_alive(document.get("owner",{}))
    if alive and not authorized:raise TelemetryError("ejecucion running con owner vivo")
    if not authorized and alive:raise TelemetryError("sin evidencia de interrupcion")
    document["status"]="interrupted";document["reconciliation"]={"recorded_at_utc":utc_now(),"reason":"operator_authorized" if authorized else "owner_not_alive","automatic_retry":False};_atomic_write(path,document);return document


class GenerationTelemetryStreamer:
    """Cuenta callbacks de salida sin conservar IDs ni texto."""

    def __init__(self, recorder: TelemetryRecorder, *, input_token_count: int):
        self.recorder = recorder
        self.input_token_count = input_token_count
        self.prompt_seen = False
        self.ended = False

    @staticmethod
    def _shape_and_count(value: Any) -> tuple[int, int]:
        shape = tuple(getattr(value, "shape", ()))
        if shape:
            if len(shape) == 0:
                return 1, 1
            if len(shape) == 1:
                return 1, int(shape[0])
            return int(shape[0]), int(shape[-1])
        data = value.tolist() if hasattr(value, "tolist") else value
        if isinstance(data, int):
            return 1, 1
        if isinstance(data, list) and data and isinstance(data[0], list):
            return len(data), len(data[0])
        if isinstance(data, list):
            return 1, len(data)
        raise TelemetryError("payload streamer incompatible")

    def put(self, value: Any) -> None:
        batch, count = self._shape_and_count(value)
        if batch != 1:
            raise TelemetryError("streamer solo admite batch 1")
        if not self.prompt_seen and count == self.input_token_count:
            self.prompt_seen = True
            return
        self.prompt_seen = True
        self.recorder.record_tokens(count)

    def end(self) -> None:
        if not self.ended:
            self.ended = True
            self.recorder.stream_ended()


class InstrumentedPrefix:
    def __init__(self, prefix, recorder: TelemetryRecorder):
        self.prefix = prefix
        self.recorder = recorder

    def __call__(self, batch_id: int, sent) -> list[int]:
        first = self.recorder.document["generation"]["first_prefix_callback_ms"] is None
        allowed = self.prefix(batch_id, sent)
        metrics = self.prefix.metrics_snapshot() if hasattr(self.prefix, "metrics_snapshot") else None
        if first:
            self.recorder.record_first_prefix_callback(metrics)
        elif metrics is not None:
            self.recorder.record_structured_decoder(metrics)
        return allowed


class InstrumentedLogitsProcessor:
    """Mide un logits processor estructurado sin conservar logits ni tokens."""
    def __init__(self,processor,recorder:TelemetryRecorder,clock:Callable[[],float]=time.perf_counter):self.processor=processor;self.recorder=recorder;self.clock=clock;self.calls=0;self.total_ms=0.0;self.maximum_ms=0.0
    def __call__(self,input_ids,scores):
        started=self.clock();result=self.processor(input_ids,scores);elapsed=(self.clock()-started)*1000;self.calls+=1;self.total_ms+=elapsed;self.maximum_ms=max(self.maximum_ms,elapsed);metrics={'engine':'xgrammar','calls':self.calls,'total_ms':self.total_ms,'maximum_ms':self.maximum_ms,'mean_ms':self.total_ms/self.calls}
        if self.calls==1:self.recorder.record_first_prefix_callback(metrics)
        else:self.recorder.record_structured_decoder(metrics)
        return result
    def metrics_snapshot(self):return {'engine':'xgrammar','calls':self.calls,'total_ms':self.total_ms,'maximum_ms':self.maximum_ms,'mean_ms':self.total_ms/self.calls if self.calls else 0.0}


def generate_with_telemetry(*, model, inputs: Mapping[str, Any], max_new_tokens: int, prefix_allowed_tokens_fn, streamer):
    return model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False, prefix_allowed_tokens_fn=prefix_allowed_tokens_fn, streamer=streamer)


def generate_with_logits_processor_telemetry(*,model,inputs:Mapping[str,Any],max_new_tokens:int,logits_processor,streamer):
    return model.generate(**inputs,max_new_tokens=max_new_tokens,do_sample=False,logits_processor=[logits_processor],streamer=streamer)


WORKER_STAGES=("model_load","image_decode","multimodal_processing","guidance_setup","generation","decode","decision_validation")


def run_staged_fixture(*,recorder:TelemetryRecorder,operations:Mapping[str,Callable[[],Any]],response_path:Path,response_document:Mapping[str,Any],failure_stage:str|None=None,response_writer:Callable[[Path,Mapping[str,Any]],Any]=write_json_atomic)->dict[str,Any]:
    """Seam CPU para probar fronteras; no importa modelos ni ejecuta inferencia real."""
    values={}
    try:
        for stage in WORKER_STAGES:
            recorder.start_stage(stage)
            if failure_stage==stage:raise RuntimeError(f"fixture_failure:{stage}")
            values[stage]=operations.get(stage,lambda:None)()
            recorder.complete_stage(stage)
        response_result=response_writer(response_path,response_document)
        recorder.finish(status="completed")
        telemetry_sha=hashlib.sha256(recorder.path.read_bytes()).hexdigest();response_sha=getattr(response_result,"payload_sha256",hashlib.sha256(response_path.read_bytes()).hexdigest());write_json_atomic(response_path.parent/"commit.json",{"schema_version":"1.0","contract_version":"dialogue-visual-worker-commit-v1","request_id":recorder.document["request_id"],"context_id":recorder.document["context_id"],"response_sha256":response_sha,"telemetry_sha256":telemetry_sha,"status":"committed","automatic_retry":False})
        return {"status":"completed","values":values}
    except Exception as primary:
        secondary=[]
        try:recorder.finish(status="failed",error_type=type(primary).__name__,error_message=str(primary))
        except Exception as error:secondary.append(error)
        write_emergency_error(response_path.parent/"emergency-error.json",primary=primary,request_id=recorder.document.get("request_id"),context_id=recorder.document.get("context_id"),active_stage=recorder.document.get("active_stage"),completed_stage=recorder.document.get("completed_stage"),secondary_errors=tuple(secondary))
        return {"status":"failed","primary":primary,"secondary":secondary}
