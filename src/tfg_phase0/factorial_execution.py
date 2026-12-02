"""Fase 5. Persistencia y evaluación separada del factorial 2³."""

from collections import Counter
import csv
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from datetime import datetime, timezone
from time import monotonic
from typing import Callable

from .append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock, finalize_json_atomic
from .f4_evaluation import haversine_m
from .mapillary_visual_pilot import reject_ground_truth
from .refinement_pipeline import plan_factorial_runs

K_VALUES = (1, 5, 10)
DEFAULT_THRESHOLDS_M = (25, 50, 100, 500)
PROTOCOL = {"reserve": 50, "k_dialogue": 10, "k_output": 10, "automatic_retries": 0}
TERMINAL_STATES = {"succeeded", "valid_without_refinement", "coverage_missing", "failed"}
VALID_STATES = {"succeeded", "valid_without_refinement"}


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


def plan_campaign(cohort, catalog, runtime):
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
        descriptions[item["location_id"]] = description
        locations.append({key: value for key, value in item.items() if key != "description"})
    if len(set(descriptions.values())) != len(locations):
        raise ValueError("Cada ubicación debe aportar una descripción distinta")
    jobs = []
    for row in plan_factorial_runs(locations):
        modules = row.pop("modules")
        switches = {name: getattr(modules, name) for name in ("dialogue", "osm", "vlm")}
        jobs.append({
            **row, "modules": {"qwen": True, "ct2l": True, **switches},
            "description_sha256": sha256(descriptions[row["location_id"]].encode()).hexdigest(),
        })
    manifest = sealed({
        "contract": "factorial-inference/v1", "protocol": PROTOCOL, "runtime": runtime,
        "catalog_count": len(catalog), "catalog_sha256": digest(catalog), "jobs": jobs,
    })
    return manifest, descriptions


def _paths(directory, index):
    row = directory / "runs" / f"{index:03d}"
    return row / "start.json", row / "terminal.json"


def _check_result(job, result, catalog):
    reject_ground_truth(result)
    required = {"stages", "ct2l_e0", "ct2l_terminal", "reserve_order", "final_order"}
    if set(result) - {"runtime"} != required:
        raise ValueError("Salida del adaptador factorial incompatible")
    stages = result["stages"]
    expected = [name for name, enabled in job["modules"].items() if enabled]
    # El orden de módulos es de protocolo y el JSON canónico ordena claves.
    order = ("qwen", "ct2l", "dialogue", "osm", "vlm")
    if [row["name"] for row in stages] != [name for name in order if name in expected]:
        raise ValueError("Etapas incompletas o fuera de orden")
    for row in stages:
        seconds = row["elapsed_seconds"]
        allowed = {"succeeded"} if row["name"] in ("qwen", "ct2l") else {"succeeded", "fallback"}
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
    metadata = result.get("runtime")
    if metadata is not None and (
        metadata["outcome"] not in VALID_STATES or (metadata["outcome"] == "valid_without_refinement") != (final == base)
        or not isfinite(metadata["elapsed_seconds"]) or metadata["elapsed_seconds"] < 0
    ):
        raise ValueError("Estado o duración del runtime factorial incompatibles")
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


def _read_terminal(path, start, job, catalog):
    document = read(path)
    body = verify(document)
    if body["start_sha256"] != start["sha256"] or body["status"] not in TERMINAL_STATES:
        raise ValueError("Terminal de otra ejecución")
    if body["status"] in VALID_STATES:
        if body["error"] is not None:
            raise ValueError("Un resultado correcto no puede incluir un error terminal")
        _check_result(job, body["result"], catalog)
        if body["status"] != body["result"].get("runtime", {}).get("outcome", "succeeded"):
            raise ValueError("El estado terminal contradice el resultado del runtime")
    elif body["result"] is not None or not body["error"]:
        raise ValueError("Un cierre sin ranking requiere un diagnóstico")
    return document


def run_campaign(directory: Path, *, cohort, catalog, runtime, execute: Callable, maximum_new=None, resume=None, admit_new=None):
    """El adaptador reanuda una sesión existente por identidad, sin relanzar un intento."""
    if maximum_new is not None and (type(maximum_new) is not int or maximum_new < 0):
        raise ValueError("El límite de nuevas filas debe ser un entero no negativo")
    manifest, descriptions = plan_campaign(cohort, catalog, runtime)
    universe = set(catalog)
    with checkpoint_writer_lock(directory / "campaign"):
        finalize_json_atomic(output_path=directory / "manifest.json", document=manifest)
        terminal_hashes = []
        new = 0
        for index, job in enumerate(manifest["jobs"]):
            start_path, terminal_path = _paths(directory, index)
            expected = _run_identity(manifest, index)
            if start_path.exists():
                start = read(start_path)
                _verify_start(start, expected)
                if terminal_path.exists():
                    record = _read_terminal(terminal_path, start, job, universe)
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
                try:
                    result = callback(job, descriptions[job["location_id"]])
                    _check_result(job, result, universe)
                except CampaignPaused as pause:
                    reject_ground_truth(pause.detail)
                    wait = {**pause.detail, "start_sha256": start["sha256"]}
                    _write(start_path.parent / f"pause-{digest(wait)}.json", wait)
                    return {"finished": len(terminal_hashes), "new": new, "planned": len(manifest["jobs"]),
                            "pending": {"location_id": job["location_id"], "variant": job["variant"], **pause.detail}}
                except CampaignUnsuccessful as error:
                    record = _terminal(terminal_path, start, elapsed=error.diagnostic.get("elapsed_seconds"),
                                       status=error.status, diagnostic=error.diagnostic,
                                       error={"type": type(error).__name__, "message": str(error)})
                except Exception as error:
                    record = _terminal(terminal_path, start, elapsed=monotonic() - before,
                                       error={"type": type(error).__name__, "message": str(error)})
                else:
                    metadata = result.get("runtime", {})
                    record = _terminal(terminal_path, start, result=result,
                                       status=metadata.get("outcome"),
                                       elapsed=metadata.get("elapsed_seconds", monotonic() - before))
            terminal_hashes.append(record["sha256"])
        if len(terminal_hashes) == len(manifest["jobs"]):
            _write(directory / "completion.json", {"manifest_sha256": manifest["sha256"],
                                                    "terminal_sha256": terminal_hashes})
    return {"finished": len(terminal_hashes), "new": new, "planned": len(manifest["jobs"])}


def score_order(order, reference, centers, *, thresholds=DEFAULT_THRESHOLDS_M):
    """Recall y GeoRecall oficiales por centros, con denominadores explícitos."""
    status = reference["assignment_status"]
    if status not in {"assigned", "outside_catalog_coverage", "boundary", "insufficient_precision"}:
        raise ValueError("Referencia fuera del alcance de evaluación")
    candidate = reference.get("candidate_id")
    if (status == "assigned") != (candidate is not None) or (candidate is not None and candidate not in centers):
        raise ValueError("Asignación exacta incompatible con el catálogo")
    latitude, longitude = reference["latitude"], reference["longitude"]
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("Coordenadas de referencia inválidas")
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
    if not thresholds or any(not isfinite(t) or t <= 0 for t in thresholds) or len(set(thresholds)) != len(thresholds):
        raise ValueError("Umbrales geográficos incompatibles")
    with checkpoint_writer_lock(directory / "campaign"):
        manifest = read(directory / "manifest.json")
        verify(manifest)
        completion = read(directory / "completion.json")
        verify(completion)
        jobs = manifest["jobs"]
        universe = set(catalog)
        if (manifest["contract"] != "factorial-inference/v1" or manifest["protocol"] != PROTOCOL
                or len(jobs) != 400 or manifest["catalog_sha256"] != digest(list(catalog))
                or completion["manifest_sha256"] != manifest["sha256"]):
            raise ValueError("Campaña, protocolo o catálogo incompatibles")
        records = []
        for index, job in enumerate(jobs):
            start_path, terminal_path = _paths(directory, index)
            start = read(start_path)
            _verify_start(start, _run_identity(manifest, index))
            records.append(_read_terminal(terminal_path, start, job, universe))
        if [row["sha256"] for row in records] != completion["terminal_sha256"]:
            raise ValueError("Los resultados difieren del cierre sellado")

    references, centers = load_references()
    if set(references) != {job["location_id"] for job in jobs} or set(centers) != universe:
        raise ValueError("Referencias o centros incompatibles con la cohorte")
    rows = []
    for job, record in zip(jobs, records, strict=True):
        result = record["result"]
        order = result["final_order"] if result else []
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
    summary = {}
    for name in sorted({row["variant"] for row in rows}):
        group = [row for row in rows if row["variant"] == name]
        summary[name] = {
            "outcomes": dict(Counter(row["status"] for row in group)),
            "recall": {str(k): _rate(row["recall"][str(k)] for row in group) for k in K_VALUES},
            "georecall": {str(k): {str(t): _rate(row["georecall"][str(k)][str(t)] for row in group)
                                  for t in thresholds} for k in K_VALUES},
        }
    return sealed({"contract": "factorial-evaluation/v1", "completion_sha256": completion["sha256"],
                   "reference_sha256": digest({"references": references, "centers": centers}),
                   "thresholds_m": list(thresholds), "rows": rows, "summary": summary})


def _rate(values):
    counts = Counter(value for value in values if value is not None)
    total = counts[True] + counts[False]
    return {"hits": counts[True], "n": total, "rate": counts[True] / total if total else None}


def export_report(output, report):
    finalize_json_atomic(output_path=output / "evaluation.json", document=report)
    with (output / "metrics.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("variant", "metric", "k", "distance_m", "hits", "n", "rate"))
        for variant, measures in report["summary"].items():
            for k, value in measures["recall"].items():
                writer.writerow((variant, "Recall", k, "", value["hits"], value["n"], value["rate"]))
            for k, thresholds in measures["georecall"].items():
                for threshold, value in thresholds.items():
                    writer.writerow((variant, "GeoRecall", k, threshold, value["hits"], value["n"], value["rate"]))
