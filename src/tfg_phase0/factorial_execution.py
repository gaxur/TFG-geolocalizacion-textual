"""Fase 5. Persistencia y evaluación separada del factorial 2³."""

from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
from itertools import combinations, product
import json
from math import isfinite, prod
import os
from pathlib import Path
from datetime import datetime, timezone
from statistics import mean
from tempfile import TemporaryDirectory
from time import monotonic
from typing import Callable

from .append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock, finalize_json_atomic
from .dialogue_continuity import PARTIAL_OUTCOME, PARTIAL_POLICY, PARTIAL_STOP
from .dq_recovery_policy import MAX_GENERATIONS, TECHNICAL_END
from .f4_evaluation import haversine_m
from .mapillary_visual_pilot import reject_ground_truth
from .refinement_pipeline import (
    FACTORIAL_LOCATION_COUNT, PGX_DEVELOPMENT_TEXT_SHA256, pgx_development_case, plan_factorial_runs,
)

K_VALUES = (1, 5, 10)
DEFAULT_THRESHOLDS_M = (25, 50, 100, 500)
PROTOCOL = {"reserve": 50, "k_dialogue": 10, "k_output": 10, "automatic_retries": 0}
PREFIX_REUSE = "released-factorial-prefix/v1"
DEVELOPMENT_BLOCK = "factorial-development-block/v1"
VALID_STATES = {"succeeded", "valid_without_refinement", PARTIAL_OUTCOME}
TERMINAL_STATES = VALID_STATES | {"coverage_missing", "failed"}
DISPATCH_STOPS = frozenset({
    "RELEASE_UNVERIFIED", "STOPPED_MEMORY",
    "INVALID_TERMINAL", "PREFLIGHT_FAILED", "NIGHT_WINDOW_EXPIRED_IN_STAGE", "WORKER_INTERRUPTED",
})
FACTOR_NAMES = ("dialogue", "osm", "vlm")
FACTOR_LEVELS = tuple(product((-1, 1), repeat=len(FACTOR_NAMES)))


class CampaignPaused(Exception):
    """Estado explícitamente reanudable que conserva la misma sesión nativa."""

    def __init__(self, detail):
        super().__init__(detail["status"])
        self.detail = detail


class CampaignUnsuccessful(Exception):
    """Un cierre técnico o de cobertura con recibos e historial parcial."""

    def __init__(self, status, code, diagnostic):
        super().__init__(code)
        if status not in {"failed", "coverage_missing"}:
            raise ValueError("Cierre factorial incompatible")
        self.status = status
        self.code = code
        self.diagnostic = diagnostic


def digest(value):
    return sha256(canonical_bytes(value)).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def sealed(body):
    return {**body, "sha256": digest(body)}


def verify(document):
    body = {key: value for key, value in document.items() if key != "sha256"}
    if document != sealed(body):
        raise ValueError("Sello de contenido divergente")
    return body


def _write(path, body):
    finalize_json_atomic(output_path=path, document=sealed(body))


def plan_campaign(cohort, catalog, runtime, *, development=False):
    reject_ground_truth((cohort, catalog, runtime))
    if (not isinstance(catalog, list) or len(catalog) < 50
            or any(not isinstance(cid, str) or not cid for cid in catalog)
            or len(catalog) != len(set(catalog))):
        raise ValueError("Se requiere un catálogo de candidatos únicos")
    if not isinstance(runtime, dict) or not runtime:
        raise ValueError("Falta la identidad del runtime")
    descriptions = {}
    locations = []
    for item in cohort:
        if set(item) != {"location_id", "region", "description_length", "description"}:
            raise ValueError("Campos de inferencia de la cohorte incompatibles")
        description = item["description"]
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Descripción vacía")
        bound_id = pgx_development_case(item["location_id"])
        bound_text = sha256(description.strip().encode()).hexdigest() == PGX_DEVELOPMENT_TEXT_SHA256
        if (bound_id or bound_text) and not (
                development and bound_id and bound_text and description == description.strip()):
            raise ValueError("La descripción no corresponde a la proyección de desarrollo de PGX")
        descriptions[item["location_id"]] = description
        locations.append({key: value for key, value in item.items() if key != "description"})
    if len(set(descriptions.values())) != len(locations):
        raise ValueError("Cada ubicación debe aportar una descripción distinta")
    jobs = []
    for row in plan_factorial_runs(locations, development=development):
        modules = row.pop("modules")
        switches = {name: getattr(modules, name) for name in ("dialogue", "osm", "vlm")}
        jobs.append({
            **row, "modules": {"qwen": True, "ct2l": True, **switches},
            "description_sha256": sha256(descriptions[row["location_id"]].encode()).hexdigest(),
        })
    if "pgx_session_config_sha256" in runtime:
        # Solo el bloque protegido de Centro empieza por el brazo de diálogo sin refinadores.
        if (not development or len(descriptions) != 1 or not pgx_development_case(jobs[0]["location_id"])
                or not all(isinstance(runtime.get(key), str) and len(runtime[key]) == 64
                           and all(c in "0123456789abcdef" for c in runtime[key])
                           for key in ("pgx_session_config_sha256", "pgx_runtime_config_sha256",
                                       "dialogue_development_sha256"))):
            raise ValueError("Identidad de sesión exterior fuera de desarrollo")
        jobs.sort(key=lambda job: job["variant"] != "D1-O0-V0")
    manifest = sealed({
        "contract": DEVELOPMENT_BLOCK if development else "factorial-inference/v1", "protocol": PROTOCOL, "runtime": runtime,
        "catalog_count": len(catalog), "catalog_sha256": digest(catalog), "jobs": jobs,
    })
    return manifest, descriptions


def _paths(directory, index):
    row = directory / "runs" / f"{index:03d}"
    return row / "start.json", row / "terminal.json"


def outcome_class(status, stages, runtime):
    if status == PARTIAL_OUTCOME:
        return "partial_dialogue_with_top10"
    if status not in VALID_STATES:
        return "failed_without_result"
    if runtime.get("recovery_used"):
        return "complete_after_technical_recovery"
    if any(row["status"] == "fallback" for row in stages):
        return "complete_with_fallback"
    return "complete_satisfactory"


def _generation_limit():
    from . import pgx_purpose
    if pgx_purpose.CAMPAIGN:
        from .pgx_reviewed_trajectory import LIMITS
        return LIMITS["attempts_per_question"]
    return MAX_GENERATIONS


def _check_result(job, result, catalog, *, continuity=False):
    reject_ground_truth(result)
    required = {"stages", "ct2l_e0", "ct2l_terminal", "reserve_order", "final_order"}
    if set(result) - {"runtime"} != required:
        raise ValueError("Salida del adaptador factorial incompatible")
    stages = result["stages"]
    metadata = result.get("runtime")
    partial = metadata is not None and metadata["outcome"] == PARTIAL_OUTCOME
    expected = [name for name, enabled in job["modules"].items() if enabled]
    # El orden de módulos es de protocolo y el JSON canónico ordena claves.
    order = ("qwen", "ct2l", "dialogue", "osm", "vlm")
    if [row["name"] for row in stages] != [name for name in order if name in expected]:
        raise ValueError("Etapas incompletas o fuera de orden")
    for row in stages:
        seconds = row["elapsed_seconds"]
        allowed = {"succeeded", "fallback"} if row["name"] in ("osm", "vlm") else {"succeeded"}
        if row["name"] == "dialogue" and partial:
            allowed = {"partial"}
        if (row["status"] not in allowed or type(seconds) not in (int, float)
                or not isfinite(seconds) or seconds < 0):
            raise ValueError("Estado o duración de etapa inválidos")

    def validate_ranking(rows):
        if (len(rows) != len(catalog) or {row["candidate_id"] for row in rows} != catalog
                or any(type(row["cosine_similarity"]) not in (int, float)
                       or not isfinite(row["cosine_similarity"])
                       or not -1.00001 <= row["cosine_similarity"] <= 1.00001 for row in rows)
                or any(prev["cosine_similarity"] < curr["cosine_similarity"]
                       for prev, curr in zip(rows, rows[1:]))):
            raise ValueError("Ranking CT2L incoherente con el catálogo exhaustivo")
        return [row["candidate_id"] for row in rows[:50]]

    e0 = result["ct2l_e0"]
    terminal = result["ct2l_terminal"]
    validate_ranking(e0)
    base = validate_ranking(terminal)
    if not job["modules"]["dialogue"] and terminal != e0:
        raise ValueError("El brazo sin diálogo debe conservar E0")
    if result["reserve_order"] != base:
        raise ValueError("La reserva debe ser el Top-50 CT2L terminal")
    final = result["final_order"]
    if len(final) != 50 or set(final) != set(base):
        raise ValueError("El ranking final debe conservar la reserva completa")
    if not any(row["name"] in {"osm", "vlm"} and row["status"] == "succeeded" for row in stages) and final != base:
        raise ValueError("El orden cambió sin refinamiento efectivo")
    if metadata is not None and (
        metadata["outcome"] not in VALID_STATES
        or (not partial and (metadata["outcome"] == "valid_without_refinement") != (final == base))
        or not isfinite(metadata["elapsed_seconds"]) or metadata["elapsed_seconds"] < 0
    ):
        raise ValueError("Estado o duración del runtime factorial incompatibles")
    if partial:
        receipt = metadata["dialogue_continuation"]
        rounds = receipt["completed_rounds"]
        if (not continuity or not job["modules"]["dialogue"] or type(rounds) is not int or rounds not in range(3)
                or metadata["stop_code"] != PARTIAL_STOP or metadata["completed_rounds"] != rounds
                or metadata["last_ct2l_round"] != rounds or receipt["policy"] != PARTIAL_POLICY
                or receipt["exhausted_round"] != rounds + 1 or receipt["cause"] != TECHNICAL_END
                or [row["attempt"] for row in receipt["attempts"]] != list(range(1, _generation_limit() + 1))
                or (rounds == 0 and terminal != e0)):
            raise ValueError("El resultado parcial diverge del cierre de DialogueVPR")
    completed = rounds if partial else 3 * job["modules"]["dialogue"]
    if continuity and (metadata is None or metadata.get("outcome_class") != outcome_class(metadata["outcome"], stages, metadata)
                       or metadata.get("completed_rounds") != completed):
        raise ValueError("Falta la clase terminal o el número de rondas admitidas")
    if metadata is not None and "stage_top10" in metadata:
        tops = metadata["stage_top10"]
        refiners = [row for row in stages if row["name"] in ("osm", "vlm")]
        keys = {f"E{i}" for i in range(completed + 1)} | {row["name"] for row in refiners}
        if (not isinstance(tops, dict) or set(tops) != keys
                or any(not isinstance(ids, list) or len(ids) != 10
                       or any(not isinstance(cid, str) or cid not in catalog for cid in ids)
                       or len(set(ids)) != 10 for ids in tops.values())
                or tops["E0"] != [row["candidate_id"] for row in e0[:10]]
                or tops[f"E{completed}"] != base[:10]):
            raise ValueError("Top-10 de las rondas incompatible con las recuperaciones")
        previous = base[:10]
        for row in refiners:
            current = tops[row["name"]]
            if not set(current) <= set(base) or (row["status"] == "fallback" and current != previous):
                raise ValueError("Top-10 de refinamiento incompatible con la reserva o el fallback")
            previous = current
        if previous != final[:10]:
            raise ValueError("Top-10 final distinto del último publicado")
    canonical_bytes(result)


def _terminal(path, start, *, result=None, error=None, elapsed=None, status=None, diagnostic=None):
    body = {
        "start_sha256": start["sha256"], "status": status or ("succeeded" if error is None else "failed"),
        "elapsed_seconds": elapsed, "result": result, "error": error,
    }
    if diagnostic is not None:
        reject_ground_truth(diagnostic)
        body["diagnostic"] = diagnostic
    _write(path, body)
    return sealed(body)


def _run_identity(manifest, index):
    return {"manifest_sha256": manifest["sha256"], "index": index, "job": manifest["jobs"][index]}


def _verify_start(start, expected):
    if {key: value for key, value in verify(start).items() if key != "started_at"} != expected:
        raise ValueError("Identidad de intento divergente")


def _read_terminal(path, start, job, catalog, *, continuity=False):
    document = read(path)
    body = verify(document)
    if body["start_sha256"] != start["sha256"] or body["status"] not in TERMINAL_STATES:
        raise ValueError("Terminal de otra ejecución")
    if body["status"] in VALID_STATES:
        if body["error"] is not None:
            raise ValueError("Un resultado correcto no puede incluir un error terminal")
        _check_result(job, body["result"], catalog, continuity=continuity)
        if body["status"] != body["result"].get("runtime", {}).get("outcome", "succeeded"):
            raise ValueError("El estado terminal contradice el resultado del runtime")
    elif body["result"] is not None or not body["error"]:
        raise ValueError("Un cierre sin ranking requiere un diagnóstico")
    return document


def _read_campaign_terminals(directory, manifest, catalog):
    continuity = manifest["runtime"].get("dialogue_continuation_policy") == PARTIAL_POLICY
    records = []
    for index, job in enumerate(manifest["jobs"]):
        start_path, terminal_path = _paths(directory, index)
        start = read(start_path)
        _verify_start(start, _run_identity(manifest, index))
        records.append(_read_terminal(terminal_path, start, job, catalog, continuity=continuity))
    return records


def _write_operational_export(directory, manifest, terminal_hashes, rows):
    completion = {"manifest_sha256": manifest["sha256"], "terminal_sha256": terminal_hashes}
    _write(directory / "completion.json", completion)
    report = {
        "contract": "factorial-operation-report/v1",
        "campaign_contract": manifest["contract"],
        "manifest_sha256": manifest["sha256"],
        "completion_sha256": digest(completion),
        "rows": rows,
        "continuity": _continuity_rates(rows),
        "question_rounds": _question_rounds([row for row in rows if row["variant"].startswith("D1-")]),
    }
    _write(directory / "operations.json", report)
    return sealed(report)


def export_operations(directory, *, catalog, expected_manifest=None):
    """Reconstruye el cierre y el informe a partir de todos los terminales verificados."""
    with checkpoint_writer_lock(directory / "campaign"):
        manifest = read(directory / "manifest.json")
        verify(manifest)
        if expected_manifest is not None and manifest != expected_manifest:
            raise ValueError("El manifiesto de cierre no coincide con el plan autorizado")
        reject_ground_truth(manifest)
        contract = manifest["contract"]
        if (contract not in {DEVELOPMENT_BLOCK, "factorial-inference/v1"} or manifest["protocol"] != PROTOCOL
                or manifest["catalog_sha256"] != digest(list(catalog)) or manifest["catalog_count"] != len(catalog)):
            raise ValueError("Campaña, protocolo o catálogo incompatibles")
        jobs = manifest["jobs"]
        _factorial_blocks(jobs, locations=1 if contract == DEVELOPMENT_BLOCK else FACTORIAL_LOCATION_COUNT)
        records = _read_campaign_terminals(directory, manifest, set(catalog))
        rows = [_operational_row(job, record) for job, record in zip(jobs, records, strict=True)]
        return _write_operational_export(directory, manifest, [row["sha256"] for row in records], rows)


def run_campaign(directory: Path, *, cohort, catalog, runtime, execute: Callable,
                 maximum_new=None, resume=None, admit_new=None, development=False):
    """El adaptador reanuda una sesión existente por identidad, sin relanzar un intento."""
    if maximum_new is not None and (type(maximum_new) is not int or maximum_new < 0):
        raise ValueError("El límite de nuevas filas debe ser un entero no negativo")
    manifest, descriptions = plan_campaign(cohort, catalog, runtime, development=development)
    continuity = runtime.get("dialogue_continuation_policy") == PARTIAL_POLICY
    protected = "pgx_runtime_config_sha256" in runtime
    universe = set(catalog)
    with checkpoint_writer_lock(directory / "campaign"):
        finalize_json_atomic(output_path=directory / "manifest.json", document=manifest)
        terminal_hashes = []
        operational_rows = []
        new = 0
        for index, job in enumerate(manifest["jobs"]):
            start_path, terminal_path = _paths(directory, index)
            expected = _run_identity(manifest, index)
            if start_path.exists():
                start = read(start_path)
                _verify_start(start, expected)
                if terminal_path.exists():
                    record = _read_terminal(terminal_path, start, job, universe, continuity=continuity)
                elif resume is None:
                    record = _terminal(terminal_path, start, error={"type": "Interrupted",
                                                                    "message": "Inicio persistido sin terminal"})
                else:
                    record = None
                callback = resume
            elif terminal_path.exists():
                raise ValueError("Terminal huérfano")
            elif maximum_new is not None and new >= maximum_new:
                break
            elif admit_new is not None and not admit_new():
                return {"finished": len(terminal_hashes), "new": new, "planned": len(manifest["jobs"]),
                        "pending": {"location_id": job["location_id"], "variant": job["variant"],
                                    "status": "awaiting_execution_window"}}
            else:
                start = sealed({**expected, "started_at": datetime.now(timezone.utc).isoformat()})
                finalize_json_atomic(output_path=start_path, document=start)
                new += 1
                record = None
                callback = execute
            if record is None:
                before = monotonic()
                stop_dispatch = False
                try:
                    result = callback(job, descriptions[job["location_id"]])
                    _check_result(job, result, universe, continuity=continuity)
                except CampaignPaused as pause:
                    reject_ground_truth(pause.detail)
                    wait = {**pause.detail, "start_sha256": start["sha256"]}
                    _write(start_path.parent / f"pause-{digest(wait)}.json", wait)
                    return {"finished": len(terminal_hashes), "new": new, "planned": len(manifest["jobs"]),
                            "pending": {"location_id": job["location_id"], "variant": job["variant"], **pause.detail}}
                except CampaignUnsuccessful as error:
                    stop_dispatch = protected and (error.code in DISPATCH_STOPS or str(error.code).startswith("PGX_"))
                    record = _terminal(terminal_path, start, elapsed=error.diagnostic.get("elapsed_seconds"),
                                       status=error.status, diagnostic=error.diagnostic,
                                       error={"type": type(error).__name__, "message": str(error),
                                              **({"code": error.code} if continuity else {}),
                                              **({"dispatch_stopped": True} if stop_dispatch else {})})
                except Exception as error:
                    stop_dispatch = protected
                    record = _terminal(terminal_path, start, elapsed=monotonic() - before,
                                       error={"type": type(error).__name__, "message": str(error),
                                              **({"dispatch_stopped": True} if stop_dispatch else {})})
                else:
                    metadata = result.get("runtime", {})
                    record = _terminal(terminal_path, start, result=result,
                                       status=metadata.get("outcome"),
                                       elapsed=metadata.get("elapsed_seconds", monotonic() - before))
                # El veto cierra esta fila y corta el despacho. Al reabrir se
                # verifica su terminal sin repetirlo ni descontarlo dos veces.
                if stop_dispatch and index + 1 < len(manifest["jobs"]):
                    return {"finished": index + 1, "new": new, "planned": len(manifest["jobs"]),
                            "pending": {"status": "pgx_dispatch_stopped"}}
            terminal_hashes.append(record["sha256"])
            operational_rows.append(_operational_row(job, record))
        if len(terminal_hashes) == len(manifest["jobs"]):
            _write_operational_export(directory, manifest, terminal_hashes, operational_rows)
    return {"finished": len(terminal_hashes), "new": new, "planned": len(manifest["jobs"])}


def _operational_row(job, record):
    result = record["result"] or {}
    runtime = result.get("runtime") or record.get("diagnostic") or {}
    stages = result.get("stages", [])
    continuation = runtime.get("dialogue_continuation", {})
    error = record["error"] or {}
    reserve = result.get("reserve_order", [])
    final = result.get("final_order", [])
    failure = continuation.get("cause")
    if error:
        failure = error.get("code") or runtime.get("stop_code") or error["type"]
    return {
        "location_id": job["location_id"], "variant": job["variant"],
        "terminal_sha256": record["sha256"], "status": record["status"],
        "elapsed_seconds": record["elapsed_seconds"], "stages": stages,
        "outcome_class": outcome_class(record["status"], stages, runtime),
        "completed_rounds": runtime.get("completed_rounds", 3 if final and job["modules"]["dialogue"] else 0),
        "final_top10_available": bool(final),
        "top1_changed": reserve[0] != final[0] if final else None,
        "top10_order_changed": reserve[:10] != final[:10] if final else None,
        "top10_membership_changed": set(reserve[:10]) != set(final[:10]) if final else None,
        "failure_cause": failure,
        "recovery_used": runtime.get("recovery_used", []),
        "runtime": {key: runtime[key] for key in (
            "dialogue_continuation", "question_attempts", "observer_answers", "execution_window_wait_seconds",
            "stage_top10",
        ) if key in runtime},
    }


def _check_position(latitude, longitude):
    if (type(latitude) not in (int, float) or type(longitude) not in (int, float)
            or not (-90 <= latitude <= 90 and -180 <= longitude <= 180)):
        raise ValueError("Coordenadas de evaluación inválidas")


def _check_radii(thresholds):
    if (not isinstance(thresholds, (list, tuple)) or not thresholds
            or any(type(t) not in (int, float) or not isfinite(t) or t <= 0 for t in thresholds)
            or len(set(thresholds)) != len(thresholds)):
        raise ValueError("Umbrales geográficos incompatibles")


def score_order(order, reference, centers, *, thresholds=DEFAULT_THRESHOLDS_M):
    """Recall y GeoRecall oficiales por centros, con denominadores explícitos."""
    status = reference["assignment_status"]
    if status not in {"assigned", "outside_catalog_coverage", "boundary", "insufficient_precision"}:
        raise ValueError("Referencia fuera del alcance de evaluación")
    candidate = reference.get("candidate_id")
    if (status == "assigned") != (candidate is not None) or (candidate is not None and candidate not in centers):
        raise ValueError("Asignación exacta incompatible con el catálogo")
    latitude, longitude = reference["latitude"], reference["longitude"]
    _check_radii(thresholds)
    _check_position(latitude, longitude)
    for cid in order[:10]:
        _check_position(*centers[cid])
    distances = [haversine_m(latitude, longitude, *centers[cid]) for cid in order[:10]]
    exact_eligible = status in {"assigned", "outside_catalog_coverage"}
    return {
        "assignment_status": status,
        "minimum_error_m": {str(k): min(distances[:k]) if distances else None for k in K_VALUES},
        "recall": {str(k): candidate in order[:k] if exact_eligible else None for k in K_VALUES},
        "georecall": {str(k): {str(t): bool(distances and min(distances[:k]) <= t) for t in thresholds}
                      for k in K_VALUES},
    }


def evaluate_campaign(directory, *, catalog, load_references, thresholds=DEFAULT_THRESHOLDS_M):
    """Verifica las 400 filas selladas antes de abrir el archivo de referencias."""
    _check_radii(thresholds)
    with checkpoint_writer_lock(directory / "campaign"):
        manifest = read(directory / "manifest.json")
        verify(manifest)
        completion = read(directory / "completion.json")
        verify(completion)
        jobs = manifest["jobs"]
        universe = set(catalog)
        if (manifest["contract"] != "factorial-inference/v1" or digest(manifest["protocol"]) != digest(PROTOCOL)
                or len(jobs) != 400 or len(universe) != len(catalog) or len(universe) < 50
                or type(manifest["catalog_count"]) is not int or manifest["catalog_count"] != len(universe)
                or any(not isinstance(cid, str) or not cid for cid in universe)
                or manifest["catalog_sha256"] != digest(list(catalog))
                or completion["manifest_sha256"] != manifest["sha256"]):
            raise ValueError("Campaña, protocolo o catálogo incompatibles")
        blocks = _factorial_blocks(jobs)
        continuity = manifest["runtime"].get("dialogue_continuation_policy") == PARTIAL_POLICY
        records = _read_campaign_terminals(directory, manifest, universe)
        if [row["sha256"] for row in records] != completion["terminal_sha256"]:
            raise ValueError("Los resultados difieren del cierre sellado")

        # La carga relee las identidades de campaña. Conservar su exclusión
        # hasta recibir los dos mapas y detectar una sustitución no cooperativa.
        references, centers = load_references()
        if (digest(read(directory / "manifest.json")) != digest(manifest)
                or digest(read(directory / "completion.json")) != digest(completion)):
            raise ValueError("La identidad de campaña cambió durante la carga de referencias")
    if set(references) != {job["location_id"] for job in jobs} or set(centers) != universe:
        raise ValueError("Referencias o centros incompatibles con la cohorte")
    rows = []
    for job, record in zip(jobs, records, strict=True):
        result = record["result"]
        order = result["final_order"] if result else []
        runtime = (result.get("runtime") if result else record.get("diagnostic")) or {}
        reference = references[job["location_id"]]
        rows.append({
            "location_id": job["location_id"], "region": job["region"],
            "description_length": job["description_length"], "variant": job["variant"],
            "status": record["status"], "elapsed_seconds": record["elapsed_seconds"],
            "stages": result["stages"] if result else [],
            "runtime": result.get("runtime") if result else record.get("diagnostic"),
            "error": record["error"],
            "reference_in_reserve": reference.get("candidate_id") in order if reference.get("candidate_id") else None,
            **score_order(order, reference, centers, thresholds=thresholds),
        })
        if result and "stage_top10" in runtime:
            rows[-1]["stage_scores"] = {
                name: score_order(top, reference, centers, thresholds=thresholds)
                for name, top in runtime["stage_top10"].items()
            }
        if continuity:
            rows[-1].update(
                outcome_class=outcome_class(record["status"], rows[-1]["stages"], runtime),
                completed_rounds=runtime.get("completed_rounds", 0), final_top10_available=bool(order),
                failure_cause=(runtime.get("dialogue_continuation", {}).get("cause") if result
                               else record["error"].get("code") or runtime.get("stop_code") or record["error"]["message"]),
                recovery_used=runtime.get("recovery_used", []),
            )
    summary = {}
    for name in sorted({row["variant"] for row in rows}):
        group = [row for row in rows if row["variant"] == name]
        summary[name] = {
            "outcomes": dict(Counter(row["status"] for row in group)),
            "recall": {str(k): _rate(row["recall"][str(k)] for row in group) for k in K_VALUES},
            "georecall": {str(k): {str(t): _rate(row["georecall"][str(k)][str(t)] for row in group)
                                  for t in thresholds} for k in K_VALUES},
        }
        if continuity:
            summary[name]["continuity"] = _continuity_rates(group)
    factorial_effects = {
        "n_locations": len(blocks),
        "unit": "proportion_difference",
        "recall": {
            str(k): _paired_effects(blocks, [row["recall"][str(k)] for row in rows])
            for k in K_VALUES
        },
        "georecall": {
            str(k): {
                str(t): _paired_effects(blocks, [row["georecall"][str(k)][str(t)] for row in rows])
                for t in thresholds
            }
            for k in K_VALUES
        },
    }
    report = {"contract": "factorial-evaluation/v2" if continuity else "factorial-evaluation/v1",
                   "completion_sha256": completion["sha256"],
                   "reference_sha256": digest({"references": references, "centers": centers}),
                   "thresholds_m": list(thresholds), "rows": rows, "summary": summary,
                   "factorial_effects": factorial_effects}
    if continuity:
        dialogue = [row for row in rows if row["variant"].startswith("D1-")]
        report["dialogue_continuation_policy"] = PARTIAL_POLICY
        report["continuity"] = {
            "all": _continuity_rates(rows), "dialogue_enabled": _continuity_rates(dialogue),
            "dialogue_disabled": _continuity_rates([row for row in rows if row["variant"].startswith("D0-")]),
            "question_rounds": _question_rounds(dialogue),
        }
    return sealed(report)


def _continuity_rates(rows):
    dialogue = [row for row in rows if row["variant"].startswith("D1-")]
    return {
        "planned_rows": len(rows),
        "outcome_classes": dict(Counter(row["outcome_class"] for row in rows)),
        "final_top10": _rate(row["final_top10_available"] for row in rows),
        "complete": _rate(row["outcome_class"].startswith("complete_") for row in rows),
        "three_dialogue_rounds": _rate(row["completed_rounds"] == 3 for row in dialogue),
        "technical_recovery": _rate(bool(row["recovery_used"]) and row["final_top10_available"] for row in rows),
        "dialogue_exhaustions": _rate(bool((row["runtime"] or {}).get("dialogue_continuation")) for row in dialogue),
        "partial_dialogue_with_top10": _rate(row["outcome_class"] == "partial_dialogue_with_top10" for row in rows),
        "failed_without_result": _rate(not row["final_top10_available"] for row in rows),
    }


def _question_rounds(rows):
    rounds = []
    for number in range(1, 4):
        attempts = [item for row in rows for item in (row["runtime"] or {}).get("question_attempts", [])
                    if item["round"] == number]
        by_attempt = []
        for trial in range(1, _generation_limit() + 1):
            group = [row for row in attempts if row["attempt"] == trial]
            by_attempt.append({
                "attempt": trial, "operational": len(group),
                "new_attempts": sum(not row.get("reused", False) for row in group),
                "levels": {level: sum(row.get("level") == level for row in group) for level in "ABC"},
                "admission_evaluable": _rate(row["level"] in {"A", "B"} for row in group if "level" in row),
                "admission_operational": _rate(row.get("level") in {"A", "B"} for row in group),
                "technical_vetoes": sum(row["technical_veto"] for row in group),
                "redundancies": sum("nonredundant" in row.get("reasons", []) for row in group),
            })
        rounds.append({
            "round": number, "planned_rows": len(rows),
            "admitted_rows": sum(any(item["round"] == number and item.get("level") in {"A", "B"}
                                     for item in (row["runtime"] or {}).get("question_attempts", [])) for row in rows),
            "completed_rows": sum(row["completed_rounds"] >= number for row in rows),
            "by_attempt": by_attempt,
        })
    return rounds


def _factorial_blocks(jobs, *, locations=FACTORIAL_LOCATION_COUNT):
    blocks = {}
    descriptions = {}
    for index, job in enumerate(jobs):
        if (set(job) != {"location_id", "region", "description_length", "description_sha256", "variant", "modules"}
                or set(job["modules"]) != {"qwen", "ct2l", *FACTOR_NAMES}
                or job["modules"]["qwen"] is not True or job["modules"]["ct2l"] is not True):
            raise ValueError("Identidad o módulos comunes del factorial incompatibles")
        seal = job["description_sha256"]
        pair = (job["region"], job["description_length"], seal)
        if (not isinstance(seal, str) or len(seal) != 64 or any(c not in "0123456789abcdef" for c in seal)
                or descriptions.setdefault(job["location_id"], pair) != pair):
            raise ValueError("Los brazos de un bloque deben compartir descripción, región y estrato")
        switches = tuple(job["modules"][name] for name in FACTOR_NAMES)
        if any(type(switch) is not bool for switch in switches):
            raise ValueError("Factor distinto de ON u OFF")
        variant = f"D{int(switches[0])}-O{int(switches[1])}-V{int(switches[2])}"
        if job["variant"] != variant:
            raise ValueError("Los módulos no corresponden a su variante factorial")
        levels = tuple(1 if switch else -1 for switch in switches)
        block = blocks.setdefault(job["location_id"], {})
        if levels in block:
            raise ValueError("Variante factorial duplicada para una ubicación")
        block[levels] = index

    if len({v[2] for v in descriptions.values()}) != len(descriptions):
        raise ValueError("Una descripción compartida entre ubicaciones no es independiente")
    # Volver a validar los estratos sin recuperar texto, fotografías o referencias.
    plan_factorial_runs([dict(location_id=key, region=row[0], description_length=row[1])
                         for key, row in descriptions.items()], development=locations == 1)
    if len(blocks) != locations or any(len(block) != len(FACTOR_LEVELS) for block in blocks.values()):
        raise ValueError(f"El manifiesto exige {locations} ubicaciones con las ocho variantes emparejadas")
    return [tuple(block[levels] for levels in FACTOR_LEVELS) for block in blocks.values()]


def _paired_effects(blocks, outcomes):
    eligible = []
    for block in blocks:
        values = [outcomes[index] for index in block]
        if all(value is None for value in values):
            continue
        if any(value is None for value in values):
            raise ValueError("La elegibilidad de un bloque difiere entre variantes")
        eligible.append(values)

    effects = {}
    for order in range(1, len(FACTOR_NAMES) + 1):
        for factors in combinations(range(len(FACTOR_NAMES)), order):
            label = "*".join(FACTOR_NAMES[factor] for factor in factors)
            signs = [prod(levels[factor] for factor in factors) for levels in FACTOR_LEVELS]
            contrasts = [
                sum(sign * value for sign, value in zip(signs, values, strict=True)) / (len(signs) / 2)
                for values in eligible
            ]
            effects[label] = {"effect": mean(contrasts) if contrasts else None, "n": len(contrasts)}
    return effects


def _rate(values):
    counts = Counter(value for value in values if value is not None)
    total = counts[True] + counts[False]
    return {"hits": counts[True], "n": total, "rate": counts[True] / total if total else None}


def export_report(output, report):
    report_path = output / "evaluation.json"
    metrics_path = output / "metrics.csv"
    with StringIO(newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("variant", "metric", "k", "distance_m", "hits", "n", "rate"))
        for variant, measures in report["summary"].items():
            for k, value in measures["recall"].items():
                writer.writerow((variant, "Recall", k, "", value["hits"], value["n"], value["rate"]))
            for k, thresholds in measures["georecall"].items():
                for threshold, value in thresholds.items():
                    writer.writerow((variant, "GeoRecall", k, threshold, value["hits"], value["n"], value["rate"]))
        payload = stream.getvalue().encode("utf-8")

    with checkpoint_writer_lock(output / ".evaluation"):
        if metrics_path.exists() and not report_path.is_file():
            raise ValueError("CSV existente sin informe JSON de origen")
        finalize_json_atomic(output_path=report_path, document=report)
        if metrics_path.exists():
            existing = metrics_path.read_bytes()
            if existing == payload:
                return
            if not payload.startswith(existing):
                raise ValueError("output existente diferente")

        with TemporaryDirectory(prefix=".metrics-", dir=output) as temporary:
            staged = Path(temporary) / metrics_path.name
            with staged.open("wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            staged.replace(metrics_path)
            directory = os.open(output, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
