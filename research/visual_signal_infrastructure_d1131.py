"""Infraestructura CPU D113.1 para señales visuales tipadas y fail-closed."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
from typing import Any, Literal, Mapping, Protocol, Sequence

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock, finalize_json_atomic
from src.tfg_phase0.visual_statistics import wilson_interval


Dimension = Literal["technical_quality", "stable_urban_relevance", "cell_representativeness", "duplicate_diversity"]
Decision = Literal["PASS", "FAIL", "ABSTAIN", "ERROR", "NOT_IMPLEMENTED"]
ALL_DIMENSIONS: tuple[Dimension, ...] = ("technical_quality", "stable_urban_relevance", "cell_representativeness", "duplicate_diversity")
DECISIONS = {"PASS", "FAIL", "ABSTAIN", "ERROR", "NOT_IMPLEMENTED"}
HEX64 = set("0123456789abcdef")


class VisualSignalInfrastructureError(ValueError):
    pass


def valid_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and set(value) <= HEX64


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_sha256(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def validate_infrastructure_policy(policy: Mapping[str, Any]) -> None:
    if policy.get("contract_version") != "visual-signal-infrastructure-policy-d1131-v1" or policy.get("status") != "implemented_cpu_not_runtime_integrated":
        raise VisualSignalInfrastructureError("policy D113.1 incompatible")
    required = policy.get("required_dimensions_for_d112")
    if required != ["technical_quality", "stable_urban_relevance", "cell_representativeness"]:
        raise VisualSignalInfrastructureError("dimensiones D112 incompatibles")
    cpu = policy.get("cpu_screen", {})
    if cpu.get("technical_quality_pass_permitted") is not False or cpu.get("no_warning_decision") != "ABSTAIN":
        raise VisualSignalInfrastructureError("screening CPU podría producir aceptación")
    composer = policy.get("composer", {})
    if composer != {"preserve_unknown_states": True, "geometry_is_separate": True, "score_composition_permitted": False, "missing_required_dimension": "incomplete"}:
        raise VisualSignalInfrastructureError("composer no es fail-closed")
    adapter = policy.get("d112_adapter", {})
    if adapter != {"automatic_projection_enabled": False, "final_decision_synthesis_permitted": False, "incomplete_bundle_projects_annotation": False}:
        raise VisualSignalInfrastructureError("adapter D112 no está deshabilitado")
    cache = policy.get("cache", {})
    if cache.get("namespace") != "visual-signal-cache-d1131-v1" or cache.get("file_mode") != "0600":
        raise VisualSignalInfrastructureError("policy de caché incompatible")
    constraints = policy.get("constraints", {})
    if any(constraints.get(key) is not False for key in constraints):
        raise VisualSignalInfrastructureError("policy D113.1 habilita capacidad prohibida")


@dataclass(frozen=True)
class EvaluatorIdentity:
    evaluator_id: str
    evaluator_version: str
    implementation: str
    supported_dimensions: tuple[Dimension, ...]
    model_id: str | None
    revision: str | None
    weight_sha256: str | tuple[str, ...] | None
    prompt_sha256: str | None
    output_schema_sha256: str
    generation_sha256: str | None
    preprocessing_sha256: str
    policy_sha256: str
    real_model_inference: bool
    cpu_only: bool
    network_used: bool = False
    ground_truth_used: bool = False
    query_text_used: bool = False
    candidate_context_used: bool = False
    geometry_used: bool = False

    def as_dict(self) -> dict[str, Any]:
        value = {key: getattr(self, key) for key in self.__dataclass_fields__}
        value["supported_dimensions"] = list(self.supported_dimensions)
        if isinstance(value["weight_sha256"], tuple): value["weight_sha256"] = list(value["weight_sha256"])
        validate_evaluator_identity(value)
        return value


@dataclass(frozen=True)
class DimensionOutcome:
    dimension: Dimension
    decision: Decision
    predicted_label: str | None
    abstention_reason: str | None = None
    error_code: str | None = None

    def as_dict(self) -> dict[str, Any]:
        value = {"dimension": self.dimension, "decision": self.decision, "predicted_label": self.predicted_label, "abstention_reason": self.abstention_reason, "error_code": self.error_code}
        validate_outcome(value)
        return value


class VisualEvidenceSignalEvaluatorPort(Protocol):
    @property
    def identity(self) -> EvaluatorIdentity: ...
    def evaluate(self, *, image_path: Path, image_sha256: str, dimensions: tuple[Dimension, ...]) -> tuple[DimensionOutcome, ...]: ...
    def close(self) -> None: ...


def validate_evaluator_identity(value: Mapping[str, Any]) -> None:
    required = {"evaluator_id", "evaluator_version", "implementation", "supported_dimensions", "model_id", "revision", "weight_sha256", "prompt_sha256", "output_schema_sha256", "generation_sha256", "preprocessing_sha256", "policy_sha256", "real_model_inference", "cpu_only", "network_used", "ground_truth_used", "query_text_used", "candidate_context_used", "geometry_used"}
    if set(value) != required or any(not value[key] for key in ("evaluator_id", "evaluator_version", "implementation")):
        raise VisualSignalInfrastructureError("identidad de evaluator incompleta")
    dimensions = value["supported_dimensions"]
    if not isinstance(dimensions, (list, tuple)) or not dimensions or len(dimensions) != len(set(dimensions)) or not set(dimensions) <= set(ALL_DIMENSIONS):
        raise VisualSignalInfrastructureError("dimensiones de evaluator inválidas")
    for key in ("output_schema_sha256", "preprocessing_sha256", "policy_sha256"):
        if not valid_sha256(value[key]): raise VisualSignalInfrastructureError(f"hash evaluator inválido: {key}")
    for key in ("prompt_sha256", "generation_sha256"):
        if value[key] is not None and not valid_sha256(value[key]): raise VisualSignalInfrastructureError(f"hash evaluator inválido: {key}")
    weights = value["weight_sha256"]
    if weights is not None and not (valid_sha256(weights) or isinstance(weights, (list, tuple)) and weights and all(valid_sha256(row) for row in weights)):
        raise VisualSignalInfrastructureError("hashes de pesos inválidos")
    for key in ("network_used", "ground_truth_used", "query_text_used", "candidate_context_used", "geometry_used"):
        if value[key] is not False: raise VisualSignalInfrastructureError(f"evaluator usa contexto prohibido: {key}")


def validate_outcome(value: Mapping[str, Any]) -> None:
    if set(value) != {"dimension", "decision", "predicted_label", "abstention_reason", "error_code"} or value["dimension"] not in ALL_DIMENSIONS or value["decision"] not in DECISIONS:
        raise VisualSignalInfrastructureError("outcome incompatible")
    decision = value["decision"]
    if decision in {"PASS", "FAIL"} and (not value["predicted_label"] or value["abstention_reason"] is not None or value["error_code"] is not None): raise VisualSignalInfrastructureError("PASS/FAIL incoherente")
    if decision == "ABSTAIN" and (value["predicted_label"] is not None or not value["abstention_reason"] or value["error_code"] is not None): raise VisualSignalInfrastructureError("ABSTAIN incoherente")
    if decision == "ERROR" and (value["predicted_label"] is not None or value["abstention_reason"] is not None or not value["error_code"]): raise VisualSignalInfrastructureError("ERROR incoherente")
    if decision == "NOT_IMPLEMENTED" and (value["predicted_label"] is not None or value["abstention_reason"] != "dimension_not_implemented" or value["error_code"] is not None): raise VisualSignalInfrastructureError("NOT_IMPLEMENTED incoherente")
    labels={"technical_quality":{"PASS":{"acceptable"},"FAIL":{"limited","reject"}},"stable_urban_relevance":{"PASS":{"relevant_stable_environment","generic_but_usable"},"FAIL":{"irrelevant"}},"cell_representativeness":{"PASS":{"representative"},"FAIL":{"partially_representative","not_representative"}},"duplicate_diversity":{"PASS":{"distinct_screen"},"FAIL":{"exact_duplicate","near_duplicate_review"}}}
    if decision in {"PASS","FAIL"} and value["predicted_label"] not in labels[value["dimension"]][decision]:raise VisualSignalInfrastructureError("label incompatible con dimensión/decisión")


def visual_signal_task_payload(*, image_sha256: str, dimension: Dimension, evaluator: EvaluatorIdentity) -> dict[str, Any]:
    if not valid_sha256(image_sha256) or dimension not in ALL_DIMENSIONS: raise VisualSignalInfrastructureError("identidad física de tarea inválida")
    identity = evaluator.as_dict()
    return {"contract_version": "visual-signal-task-d113-v1", "image_sha256": image_sha256, "dimension": dimension, "evaluator_identity": identity, "output_schema_sha256": identity["output_schema_sha256"], "preprocessing_sha256": identity["preprocessing_sha256"], "policy_sha256": identity["policy_sha256"]}


def visual_signal_task_id(*, image_sha256: str, dimension: Dimension, evaluator: EvaluatorIdentity) -> str:
    return "visual-signal-task-d113-sha256-" + digest(visual_signal_task_payload(image_sha256=image_sha256, dimension=dimension, evaluator=evaluator))


def build_prediction(*, candidate_id: str, image_id: str, image_sha256: str, outcome: DimensionOutcome, evaluator: EvaluatorIdentity, source: str, cache_entry_sha256: str | None) -> dict[str, Any]:
    if not candidate_id or not image_id or not valid_sha256(image_sha256): raise VisualSignalInfrastructureError("asociación de predicción inválida")
    outcome_value = outcome.as_dict();task_id = visual_signal_task_id(image_sha256=image_sha256, dimension=outcome.dimension, evaluator=evaluator)
    document = {"schema_version": "1.0", "contract_version": "visual-signal-prediction-d113-v1", "prediction_id": "", "task_id": task_id, "candidate_id": candidate_id, "image_id": image_id, "image_sha256": image_sha256, **outcome_value, "evaluator": evaluator.as_dict(), "source": source, "cache_entry_sha256": cache_entry_sha256}
    if source == "not_implemented" and outcome.decision != "NOT_IMPLEMENTED": raise VisualSignalInfrastructureError("source not_implemented incoherente")
    document["prediction_id"] = "visual-signal-prediction-d113-sha256-" + digest({key: value for key, value in document.items() if key != "prediction_id"})
    validate_prediction(document)
    return document


def validate_prediction(document: Mapping[str, Any]) -> None:
    required={"schema_version","contract_version","prediction_id","task_id","candidate_id","image_id","image_sha256","dimension","decision","predicted_label","abstention_reason","error_code","evaluator","source","cache_entry_sha256"}
    if set(document)!=required or document.get("schema_version")!="1.0" or document.get("contract_version")!="visual-signal-prediction-d113-v1" or not document.get("candidate_id") or not document.get("image_id") or not valid_sha256(document.get("image_sha256")):
        raise VisualSignalInfrastructureError("predicción incompleta")
    validate_evaluator_identity(document["evaluator"]);validate_outcome({key:document[key] for key in ("dimension","decision","predicted_label","abstention_reason","error_code")})
    expected_task=visual_signal_task_id(image_sha256=document["image_sha256"],dimension=document["dimension"],evaluator=EvaluatorIdentity(**{**document["evaluator"],"supported_dimensions":tuple(document["evaluator"]["supported_dimensions"]),"weight_sha256":tuple(document["evaluator"]["weight_sha256"]) if isinstance(document["evaluator"]["weight_sha256"],list) else document["evaluator"]["weight_sha256"]}))
    if document["task_id"]!=expected_task:raise VisualSignalInfrastructureError("task ID de predicción divergente")
    expected_prediction="visual-signal-prediction-d113-sha256-"+digest({key:value for key,value in document.items() if key!="prediction_id"})
    if document["prediction_id"]!=expected_prediction:raise VisualSignalInfrastructureError("prediction ID divergente")
    if document["source"] not in {"executed","cache","cpu_baseline","not_implemented"}:raise VisualSignalInfrastructureError("source de predicción inválido")
    if document["source"] in {"executed","cache"} and not valid_sha256(document["cache_entry_sha256"]):raise VisualSignalInfrastructureError("predicción ejecutada/cache sin entry hash")
    if document["source"] in {"cpu_baseline","not_implemented"} and document["cache_entry_sha256"] is not None:raise VisualSignalInfrastructureError("predicción sin cache contiene entry hash")
    if document["source"]=="not_implemented" and document["decision"]!="NOT_IMPLEMENTED":raise VisualSignalInfrastructureError("source not_implemented incoherente")


class ContentAddressedVisualSignalCache:
    def __init__(self, root: Path): self.root = root.resolve()
    def entry_path(self, task_id: str) -> Path:
        if not task_id.startswith("visual-signal-task-d113-sha256-") or len(task_id.rsplit("-", 1)[-1]) != 64: raise VisualSignalInfrastructureError("task ID inválido")
        return self.root / "entries" / task_id.rsplit("-", 1)[-1][:2] / f"{task_id}.json"
    def load(self, *, task_payload: Mapping[str, Any]) -> tuple[str, Mapping[str, Any] | None]:
        task_id = "visual-signal-task-d113-sha256-" + digest(task_payload);path = self.entry_path(task_id)
        if not path.exists(): return "MISS", None
        if path.is_symlink() or self.root not in path.resolve().parents:raise VisualSignalInfrastructureError("cache CORRUPT: ruta insegura")
        try: document = json.loads(path.read_text(encoding="utf-8"))
        except Exception as error: raise VisualSignalInfrastructureError("cache CORRUPT: JSON inválido") from error
        expected_keys = {"schema_version", "contract_version", "task_id", "task_payload", "outcome", "outcome_sha256"}
        if set(document) != expected_keys or document.get("task_id") != task_id or document.get("task_payload") != task_payload: raise VisualSignalInfrastructureError("cache IDENTITY_MISMATCH")
        try: validate_outcome(document["outcome"])
        except VisualSignalInfrastructureError as error: raise VisualSignalInfrastructureError("cache CORRUPT: outcome inválido") from error
        if document["outcome_sha256"] != digest(document["outcome"]): raise VisualSignalInfrastructureError("cache CORRUPT: hash divergente")
        return "HIT", document
    def store(self, *, task_payload: Mapping[str, Any], outcome: Mapping[str, Any]) -> Mapping[str, Any]:
        validate_outcome(outcome);task_id = "visual-signal-task-d113-sha256-" + digest(task_payload);path = self.entry_path(task_id);document = {"schema_version": "1.0", "contract_version": "visual-signal-cache-entry-d113-v1", "task_id": task_id, "task_payload": dict(task_payload), "outcome": dict(outcome), "outcome_sha256": digest(outcome)}
        with checkpoint_writer_lock(path):
            status, existing = self.load(task_payload=task_payload)
            if status == "HIT":
                if existing != document: raise VisualSignalInfrastructureError("cache conflictiva")
                return existing  # type: ignore[return-value]
            finalize_json_atomic(output_path=path, document=document);os.chmod(path, 0o600)
            status, loaded = self.load(task_payload=task_payload)
            if status != "HIT" or loaded != document: raise VisualSignalInfrastructureError("publicación de cache no verificable")
            return document
    def manifest(self) -> dict[str, Any]:
        entries=[]
        for path in sorted((self.root/"entries").glob("*/*.json")) if (self.root/"entries").exists() else []:
            if path.is_symlink() or self.root not in path.resolve().parents:raise VisualSignalInfrastructureError("cache manifest contiene ruta insegura")
            document=json.loads(path.read_text(encoding="utf-8"));task_id=document.get("task_id")
            if path.name!=f"{task_id}.json":raise VisualSignalInfrastructureError("nombre de entrada cache divergente")
            entries.append({"task_id":task_id,"logical_path":path.relative_to(self.root).as_posix(),"file_sha256":file_sha256(path),"outcome_sha256":document.get("outcome_sha256")})
        manifest={"schema_version":"1.0","contract_version":"visual-signal-cache-manifest-d113-v1","manifest_id":"","namespace":"visual-signal-cache-d1131-v1","entry_count":len(entries),"entries":entries}
        manifest["manifest_id"]="visual-signal-cache-manifest-sha256-"+digest({key:value for key,value in manifest.items() if key!="manifest_id"});return manifest


class CpuExtremeTechnicalQualityEvaluator:
    def __init__(self, *, policy: Mapping[str, Any], policy_sha256: str, output_schema_sha256: str):
        validate_infrastructure_policy(policy)
        if not valid_sha256(policy_sha256) or not valid_sha256(output_schema_sha256): raise VisualSignalInfrastructureError("hash de policy/schema inválido")
        self.policy = dict(policy);self._identity = EvaluatorIdentity("cpu-extreme-technical-quality", "1.0.0", "Pillow grayscale histogram and FIND_EDGES", ("technical_quality",), None, None, None, None, output_schema_sha256, None, digest({"mode": "RGB_to_grayscale_no_resize"}), policy_sha256, False, True)
    @property
    def identity(self) -> EvaluatorIdentity: return self._identity
    def evaluate(self, *, image_path: Path, image_sha256: str, dimensions: tuple[Dimension, ...]) -> tuple[DimensionOutcome, ...]:
        if dimensions != ("technical_quality",): raise VisualSignalInfrastructureError("evaluator CPU solo admite technical_quality")
        if not image_path.is_file() or file_sha256(image_path) != image_sha256: return (DimensionOutcome("technical_quality", "ERROR", None, error_code="image_integrity_error"),)
        try:
            from PIL import Image, ImageFilter, ImageStat
            with Image.open(image_path) as image:
                image.load();gray=image.convert("L");stat=ImageStat.Stat(gray);hist=gray.histogram();pixels=gray.width*gray.height;dark=sum(hist[:16])/pixels;bright=sum(hist[240:])/pixels;edge=float(ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).var[0]);width,height=image.size
        except Exception: return (DimensionOutcome("technical_quality", "ERROR", None, error_code="image_decode_error"),)
        reasons=[]
        if dark>=.8:reasons.append("extreme_dark_fraction")
        if bright>=.8:reasons.append("extreme_bright_fraction")
        if float(stat.stddev[0])<12:reasons.append("very_low_global_contrast")
        if edge<20:reasons.append("very_low_edge_variance_possible_blur_or_uniformity")
        if min(width,height)<480:reasons.append("small_dimensions")
        severe=set(reasons)&set(self.policy["cpu_screen"]["severe_fail_reasons"]);ambiguous=set(reasons)&set(self.policy["cpu_screen"]["ambiguous_reasons"])
        if severe:return (DimensionOutcome("technical_quality", "FAIL", "reject" if severe-{"small_dimensions"} else "limited"),)
        reason=";".join(sorted(ambiguous)) if ambiguous else "no_extreme_defect_detected_quality_not_proven"
        return (DimensionOutcome("technical_quality", "ABSTAIN", None, abstention_reason=reason),)
    def close(self) -> None: return None


class SyntheticVisualSignalEvaluator:
    """Evaluator determinista exclusivo de fixtures CPU."""
    def __init__(self, identity: EvaluatorIdentity, outcomes_by_sha_dimension: Mapping[tuple[str, str], DimensionOutcome]): self._identity=identity;self.outcomes=dict(outcomes_by_sha_dimension);self.calls=[]
    @property
    def identity(self) -> EvaluatorIdentity:return self._identity
    def evaluate(self, *, image_path: Path, image_sha256: str, dimensions: tuple[Dimension, ...]) -> tuple[DimensionOutcome, ...]:
        self.calls.append((image_sha256,dimensions));return tuple(self.outcomes[(image_sha256,dimension)] for dimension in dimensions)
    def close(self)->None:return None


def evaluate_with_cache(*, evaluator: VisualEvidenceSignalEvaluatorPort, cache: ContentAddressedVisualSignalCache, candidate_id: str, image_id: str, image_path: Path, image_sha256: str, dimensions: Sequence[Dimension]) -> list[dict[str, Any]]:
    requested=tuple(sorted(set(dimensions),key=ALL_DIMENSIONS.index));identity=evaluator.identity;identity.as_dict();unsupported=[dimension for dimension in requested if dimension not in identity.supported_dimensions];predictions=[];missing=[]
    for dimension in requested:
        if dimension in unsupported:
            outcome=DimensionOutcome(dimension,"NOT_IMPLEMENTED",None,"dimension_not_implemented");predictions.append(build_prediction(candidate_id=candidate_id,image_id=image_id,image_sha256=image_sha256,outcome=outcome,evaluator=identity,source="not_implemented",cache_entry_sha256=None));continue
        payload=visual_signal_task_payload(image_sha256=image_sha256,dimension=dimension,evaluator=identity);status,entry=cache.load(task_payload=payload)
        if status=="HIT":
            outcome=DimensionOutcome(**entry["outcome"]);predictions.append(build_prediction(candidate_id=candidate_id,image_id=image_id,image_sha256=image_sha256,outcome=outcome,evaluator=identity,source="cache",cache_entry_sha256=digest(entry)));continue
        missing.append(dimension)
    if missing:
        outcomes=evaluator.evaluate(image_path=image_path,image_sha256=image_sha256,dimensions=tuple(missing));by_dimension={outcome.dimension:outcome for outcome in outcomes}
        if set(by_dimension)!=set(missing) or len(outcomes)!=len(missing):raise VisualSignalInfrastructureError("evaluator no devolvió dimensiones exactas")
        for dimension in missing:
            outcome=by_dimension[dimension];entry=cache.store(task_payload=visual_signal_task_payload(image_sha256=image_sha256,dimension=dimension,evaluator=identity),outcome=outcome.as_dict());predictions.append(build_prediction(candidate_id=candidate_id,image_id=image_id,image_sha256=image_sha256,outcome=outcome,evaluator=identity,source="executed",cache_entry_sha256=digest(entry)))
    return sorted(predictions,key=lambda row:ALL_DIMENSIONS.index(row["dimension"]))


def compose_signal_bundle(*, candidate_id: str, image_id: str, image_sha256: str, predictions: Sequence[Mapping[str, Any]], geometry: Mapping[str, Any], required_dimensions: Sequence[Dimension]) -> dict[str, Any]:
    if not candidate_id or not image_id or not valid_sha256(image_sha256):raise VisualSignalInfrastructureError("identidad de bundle inválida")
    by_dimension={}
    for prediction in predictions:
        validate_prediction(prediction)
        if prediction.get("candidate_id")!=candidate_id or prediction.get("image_id")!=image_id or prediction.get("image_sha256")!=image_sha256:raise VisualSignalInfrastructureError("predicción mezclada en bundle")
        dimension=prediction["dimension"]
        if dimension in by_dimension:raise VisualSignalInfrastructureError("dimensión duplicada")
        by_dimension[dimension]=prediction
    states={}
    for dimension in ALL_DIMENSIONS:
        prediction=by_dimension.get(dimension)
        if prediction is None:states[dimension]={"status":"missing","decision":"NOT_IMPLEMENTED","label":None,"prediction_id":None,"source":"missing"};continue
        status={"PASS":"observed","FAIL":"observed","ABSTAIN":"abstained","ERROR":"error","NOT_IMPLEMENTED":"missing"}[prediction["decision"]]
        states[dimension]={"status":status,"decision":prediction["decision"],"label":prediction["predicted_label"],"prediction_id":prediction["prediction_id"],"source":prediction["source"]}
    required=list(dict.fromkeys(required_dimensions));missing=[dimension for dimension in required if states[dimension]["decision"]!="PASS"]
    geometry_status=geometry.get("status");geometry_label=geometry.get("label");geometry_sha=geometry.get("source_sha256")
    if geometry_status not in {"observed","missing","error"} or geometry_status=="observed" and (not geometry_label or not valid_sha256(geometry_sha)):raise VisualSignalInfrastructureError("geometría de bundle inválida")
    document={"schema_version":"1.0","contract_version":"visual-signal-bundle-d113-v1","bundle_id":"","candidate_id":candidate_id,"image_id":image_id,"image_sha256":image_sha256,"dimensions":states,"geometry":{"status":geometry_status,"label":geometry_label,"source_sha256":geometry_sha,"provenance":dict(geometry.get("provenance",{}))},"required_dimensions":required,"missing_or_nonpassing_dimensions":missing,"complete_for_d112_projection":not missing and geometry_status=="observed" and geometry_label in {"supported","limited"},"source_prediction_ids":sorted(prediction["prediction_id"] for prediction in predictions)}
    document["bundle_id"]="visual-signal-bundle-d113-sha256-"+digest({key:value for key,value in document.items() if key!="bundle_id"});return document


def project_complete_bundle_to_d112_annotation(bundle: Mapping[str, Any], *, enabled: bool, projection_policy_id: str | None = None) -> dict[str, Any] | None:
    if not enabled:return None
    if not projection_policy_id or not bundle.get("complete_for_d112_projection"):return None
    dimensions=bundle["dimensions"]
    labels={dimension:dimensions[dimension]["label"] for dimension in ("technical_quality","stable_urban_relevance","cell_representativeness")}
    if labels["technical_quality"]!="acceptable" or labels["stable_urban_relevance"] not in {"relevant_stable_environment","generic_but_usable"} or labels["cell_representativeness"]!="representative":return None
    return {"candidate_id":bundle["candidate_id"],"image_id":bundle["image_id"],"image_sha256":bundle["image_sha256"],"technical_quality":labels["technical_quality"],"relevance":labels["stable_urban_relevance"],"representativeness":labels["cell_representativeness"],"geometry_compatibility":bundle["geometry"]["label"],"final_decision":"accept","signal_source":projection_policy_id,"source_sha256":digest(bundle)}


def _rate(numerator: int, denominator: int) -> dict[str, Any]:return {"numerator":numerator,"denominator":denominator,"value":numerator/denominator if denominator else None}


def selective_metrics(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    if not rows:return {"total":0,"counts":{},"rates":{}}
    valid_reference={"positive","negative","unresolved"};valid_prediction={"PASS","FAIL","ABSTAIN","ERROR","NOT_IMPLEMENTED"}
    if any(row.get("reference") not in valid_reference or row.get("decision") not in valid_prediction for row in rows):raise VisualSignalInfrastructureError("fila de métricas inválida")
    tp=sum(r["reference"]=="positive" and r["decision"]=="PASS" for r in rows);fp=sum(r["reference"]=="negative" and r["decision"]=="PASS" for r in rows);tn=sum(r["reference"]=="negative" and r["decision"]=="FAIL" for r in rows);fn=sum(r["reference"]=="positive" and r["decision"]=="FAIL" for r in rows);abstain=sum(r["decision"]=="ABSTAIN" for r in rows);error=sum(r["decision"]=="ERROR" for r in rows);not_impl=sum(r["decision"]=="NOT_IMPLEMENTED" for r in rows);unresolved=sum(r["reference"]=="unresolved" for r in rows);unresolved_pass=sum(r["reference"]=="unresolved" and r["decision"]=="PASS" for r in rows);decided=tp+fp+tn+fn;total=len(rows)
    low,high=wilson_interval(fp,total)
    return {"total":total,"counts":{"tp":tp,"fp":fp,"tn":tn,"fn":fn,"abstain":abstain,"error":error,"not_implemented":not_impl,"reference_unresolved":unresolved,"unresolved_pass":unresolved_pass},"rates":{"decision_coverage":_rate(decided,total),"abstention":_rate(abstain,total),"error":_rate(error,total),"not_implemented":_rate(not_impl,total),"unsafe_pass":{**_rate(fp,total),"wilson_95":[low,high]},"pass_precision":_rate(tp,tp+fp),"conditional_fpr":_rate(fp,fp+tn),"false_fail":_rate(fn,tp+fn),"selective_accuracy":_rate(tp+tn,decided)}}


def grouped_selective_metrics(rows: Sequence[Mapping[str, Any]], *, group_field: str) -> dict[str, Any]:
    groups={}
    for row in rows:
        if not row.get(group_field):raise VisualSignalInfrastructureError("grupo ausente")
        groups.setdefault(str(row[group_field]),[]).append(row)
    return {"group_field":group_field,"group_count":len(groups),"groups":{key:selective_metrics(values) for key,values in sorted(groups.items())}}


def latency_cache_metrics(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    executed=sorted(float(row["latency_ms"]) for row in rows if row.get("source")=="executed" and row.get("latency_ms") is not None)
    def percentile(value: float):
        if not executed:return None
        index=min(len(executed)-1,max(0,math.ceil(value*len(executed))-1));return executed[index]
    return {"associations":len(rows),"executed":sum(row.get("source")=="executed" for row in rows),"cache_hits":sum(row.get("source")=="cache" for row in rows),"errors":sum(row.get("decision")=="ERROR" for row in rows),"executed_latency_ms":{"mean":statistics.fmean(executed) if executed else None,"p50":percentile(.5),"p90":percentile(.9),"p95":percentile(.95),"max":max(executed) if executed else None}}


def build_signal_evaluation_report(*, predictions: Sequence[Mapping[str, Any]], references: Sequence[Mapping[str, Any]], reference_mapping: Mapping[str, Mapping[str, Sequence[str]]], latency_rows: Sequence[Mapping[str, Any]], input_hashes: Mapping[str, str], status: str = "completed_cpu_fixture") -> dict[str, Any]:
    if set(input_hashes) != {"predictions_sha256", "references_sha256", "policy_sha256"} or any(not valid_sha256(value) for value in input_hashes.values()):raise VisualSignalInfrastructureError("hashes de evaluación inválidos")
    prediction_by_key={}
    for prediction in predictions:
        validate_prediction(prediction);key=(prediction["candidate_id"],prediction["image_id"],prediction["dimension"])
        if key in prediction_by_key:raise VisualSignalInfrastructureError("predicción duplicada en evaluación")
        prediction_by_key[key]=prediction
    rows=[]
    for reference in references:
        required={"candidate_id","image_id","image_sha256","dimension","reference_label","sequence_id"}
        if not required<=set(reference) or not valid_sha256(reference["image_sha256"]):raise VisualSignalInfrastructureError("referencia de evaluación inválida")
        key=(reference["candidate_id"],reference["image_id"],reference["dimension"]);prediction=prediction_by_key.get(key)
        if prediction is None or prediction["image_sha256"]!=reference["image_sha256"]:raise VisualSignalInfrastructureError("predicción/referencia no alineada")
        mapping=reference_mapping.get(reference["dimension"])
        if mapping is None:raise VisualSignalInfrastructureError("mapping de referencia ausente")
        matches=[kind for kind in ("positive","negative","unresolved") if reference["reference_label"] in mapping.get(kind,())]
        if len(matches)!=1:raise VisualSignalInfrastructureError("label humano no tiene mapping único")
        rows.append({"candidate_id":reference["candidate_id"],"image_id":reference["image_id"],"image_sha256":reference["image_sha256"],"sequence_group":reference["sequence_id"] or f"image:{reference['image_sha256']}","dimension":reference["dimension"],"reference":matches[0],"decision":prediction["decision"],"source":prediction["source"]})
    if set(prediction_by_key)!={(row["candidate_id"],row["image_id"],row["dimension"]) for row in rows}:raise VisualSignalInfrastructureError("predicciones extra fuera de referencia")
    dimensions={}
    for dimension in sorted({row["dimension"] for row in rows}):
        dimension_rows=[row for row in rows if row["dimension"]==dimension]
        dimensions[dimension]={"micro":selective_metrics(dimension_rows),"by_candidate":grouped_selective_metrics(dimension_rows,group_field="candidate_id"),"by_image_sha":grouped_selective_metrics(dimension_rows,group_field="image_sha256"),"by_sequence":grouped_selective_metrics(dimension_rows,group_field="sequence_group")}
    document={"schema_version":"1.0","contract_version":"visual-signal-evaluation-report-d113-v1","report_id":"","status":status,"inputs":dict(input_hashes),"protocol":{"ground_truth_used":False,"query_text_used":False,"rankings_used":False,"threshold_tuning_used":False,"grouping":["candidate_id","image_sha256","sequence_group"]},"dimensions":dimensions,"latency_cache":latency_cache_metrics(latency_rows),"limitations":["grouped_descriptive_not_independent_validation","single_reviewer_if_using_d111","no_selector_or_questioner_effect_inferred"]}
    document["report_id"]="visual-signal-report-d113-sha256-"+digest({key:value for key,value in document.items() if key!="report_id"});return document
