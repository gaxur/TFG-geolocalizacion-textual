"""Informe pareado del tiempo de servicio. Lee un cierre factorial verificado, sin GT."""
import argparse
from collections import Counter
from itertools import combinations
import json
from math import ceil, isfinite
import os
from pathlib import Path
from statistics import mean, median
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.tfg_phase0 import factorial_execution as fx


# El orden cartesiano de los bloques alterna VLM primero. La numeración Vxx alterna OSM.
LABELS = {f"D{d}-O{o}-V{v}": f"V{1+4*d+o+2*v:02d}"
              for d in (0, 1) for v in (0, 1) for o in (0, 1)}


def seconds(value):
    if value is not None and (type(value) not in (int, float) or not isfinite(value) or value < 0):
        raise ValueError("Duración inválida")
    return value


def stats(values):
    sample = sorted(x for x in values if x is not None)
    n = len(sample)
    return dict(n=n, mean=mean(sample) if n else None, median=median(sample) if n else None,
                p95=sample[ceil(.95*n)-1] if n else None)


def read_sealed(path):
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("Ruta indirecta en el cierre")
    doc = fx.read(path)
    fx.verify(doc)
    return doc


def load_block(directory):
    manifest = read_sealed(directory / "manifest.json")
    completion = read_sealed(directory / "completion.json")
    report = read_sealed(directory / "operations.json")
    contract = manifest["contract"]
    if (contract not in (fx.DEVELOPMENT_BLOCK, "factorial-inference/v1") or manifest["protocol"] != fx.PROTOCOL
            or report["contract"] != "factorial-operation-report/v1" or report["campaign_contract"] != contract
            or report["completion_sha256"] != completion["sha256"]
            or not report["manifest_sha256"] == completion["manifest_sha256"] == manifest["sha256"]):
        raise ValueError("Cierre incompatible")
    jobs = manifest["jobs"]
    blocks = fx._factorial_blocks(jobs, locations=1 if contract == fx.DEVELOPMENT_BLOCK else fx.FACTORIAL_LOCATION_COUNT)
    rows = []
    for i, (job, row, seal) in enumerate(zip(jobs, report["rows"], completion["terminal_sha256"], strict=True)):
        start_path, terminal_path = fx._paths(directory, i)
        start = read_sealed(start_path)
        fx._verify_start(start, fx._run_identity(manifest, i))
        terminal = read_sealed(terminal_path)
        if (terminal["sha256"] != seal or terminal["start_sha256"] != start["sha256"]
                or terminal["status"] not in fx.TERMINAL_STATES
                or fx.digest(row) != fx.digest(fx._operational_row(job, terminal))):
            raise ValueError("Terminal o fila operativa divergente")
        runtime = (terminal["result"] or {}).get("runtime") or terminal.get("diagnostic") or {}
        total = seconds(row["elapsed_seconds"])
        wait = seconds(runtime.get("execution_window_wait_seconds"))
        if "elapsed_seconds" in runtime and seconds(runtime["elapsed_seconds"]) != total:
            raise ValueError("Tiempo divergente del terminal")
        if wait is not None and total is not None and wait > total:
            raise ValueError("Espera mayor que la duración registrada")
        prefix = runtime.get("prefix_reuse")
        if prefix is not None and (manifest["runtime"].get("prefix_reuse") != fx.PREFIX_REUSE
                                   or prefix["contract"] != fx.PREFIX_REUSE
                                   or prefix["campaign_sha256"] != manifest["sha256"]):
            raise ValueError("Reutilización de otro manifiesto")
        if row["final_top10_available"] != (row["status"] in fx.VALID_STATES):
            raise ValueError("Estado y resultado incoherentes")
        complete = row["final_top10_available"] and row["status"] != fx.PARTIAL_OUTCOME
        rows.append(dict(variant=row["variant"], outcome=row["outcome_class"], total=total,
                         top10=total if row["final_top10_available"] else None,
                         complete=total if complete else None, wait=wait, reused=prefix is not None,
                         recovered=bool(row["recovery_used"]),
                         fallback=any(s["status"] == "fallback" for s in row["stages"]),
                         stages={s["name"]: seconds(s["elapsed_seconds"]) for s in row["stages"]}))
    return report, blocks, rows


def summary(group):
    stages = sorted({key for row in group for key in row["stages"]})
    return dict(rows=len(group), outcomes=dict(Counter(r["outcome"] for r in group)),
                missing_elapsed=sum(r["total"] is None for r in group),
                refinement_fallback=sum(r["fallback"] for r in group),
                recovery=sum(r["recovered"] for r in group),
                terminal_s=stats(r["total"] for r in group), top10_s=stats(r["top10"] for r in group),
                complete_s=stats(r["complete"] for r in group), window_wait_s=stats(r["wait"] for r in group),
                stage_s={k: stats(r["stages"].get(k) for r in group) for k in stages})


def analyze(directory):
    report, blocks, rows = load_block(directory)
    labels = LABELS
    by_variant = {}
    for key, code in labels.items():
        group = [r for r in rows if r["variant"] == key]
        by_variant[code] = dict(variant=key, all=summary(group),
                                no_shared_prefix=summary([r for r in group if not r["reused"]]),
                                shared_prefix=summary([r for r in group if r["reused"]]))
    pairs = {}
    for a, b in combinations(labels.values(), 2):
        deltas = []
        fresh = []
        for block in blocks:
            arm = {labels[rows[i]["variant"]]: rows[i] for i in block}
            left, right = arm[a], arm[b]
            if left["complete"] is not None and right["complete"] is not None:
                delta = right["complete"] - left["complete"]
                deltas.append(delta)
                if not left["reused"] and not right["reused"]:
                    fresh.append(delta)
        pairs[b+"-"+a] = dict(observed_s=stats(deltas), no_shared_prefix_s=stats(fresh))

    def effects(exclude_shared):
        eligible = [block for block in blocks if all(rows[i]["complete"] is not None
                    and not (exclude_shared and rows[i]["reused"]) for i in block)]
        return fx._paired_effects(eligible, [r["complete"] for r in rows])

    return fx.sealed(dict(contract="factorial-latency/v1", campaign_contract=report["campaign_contract"],
                          operations_sha256=report["sha256"], completion_sha256=report["completion_sha256"],
                          locations=len(blocks), variants=by_variant, paired_complete=pairs,
                          effects_complete_s=effects(False), effects_complete_no_shared_prefix_s=effects(True)))


def progress(directory):
    """Instantánea del prefijo persistido. La ETA utiliza solo bloques completos de esta ejecución."""
    manifest = read_sealed(directory / "manifest.json")
    development = manifest["contract"] == fx.DEVELOPMENT_BLOCK
    if manifest["protocol"] != fx.PROTOCOL or not development and manifest["contract"] != "factorial-inference/v1":
        raise ValueError("Protocolo de ejecución incompatible")
    jobs = manifest["jobs"]
    blocks = fx._factorial_blocks(jobs, locations=1 if development else fx.FACTORIAL_LOCATION_COUNT)
    seals, durations, by_variant = [], [], {label: Counter() for label in LABELS.values()}
    pending = False
    for i, job in enumerate(jobs):
        start, terminal = fx._paths(directory, i)
        variant = LABELS[job["variant"]]
        if not os.path.lexists(start):
            if os.path.lexists(terminal):
                raise ValueError("Terminal huérfano")
            by_variant[variant]["planned"] += 1
            continue
        if len(seals) != i:
            raise ValueError("Hay un hueco en el prefijo persistido")
        attempt = read_sealed(start)
        fx._verify_start(attempt, fx._run_identity(manifest, i))
        if not os.path.lexists(terminal):
            by_variant[variant]["open"] += 1
            pending = True
            continue
        row = read_sealed(terminal)
        if row["start_sha256"] != attempt["sha256"] or row["status"] not in fx.TERMINAL_STATES:
            raise ValueError("Cierre inesperado")
        seals.append(row["sha256"])
        durations.append(seconds(row["elapsed_seconds"]))
        by_variant[variant][row["status"]] += 1
    complete = directory / "completion.json"
    closed = os.path.lexists(complete)
    if closed:
        doc = read_sealed(complete)
        if (len(seals) != len(jobs) or doc["manifest_sha256"] != manifest["sha256"]
                or seals != doc["terminal_sha256"]):
            raise ValueError("Cierre divergente de la instantánea, repetir la lectura")
    samples = [b for b in blocks if all(i < len(seals) and durations[i] is not None for i in b)]
    remaining = Counter(job["variant"] for job in jobs[len(seals):])
    eta = None
    if not remaining:
        eta = 0
    elif samples:
        eta = sum(n*mean(durations[i] for b in samples for i in b if jobs[i]["variant"] == v)
                  for v, n in remaining.items())
    if read_sealed(directory / "manifest.json") != manifest:
        raise ValueError("El manifiesto ha cambiado")
    return dict(manifest_sha256=manifest["sha256"], planned=len(jobs), finished=len(seals),
                open=int(pending), closed=closed, by_variant=by_variant,
                timed_blocks=len(samples), remaining_service_seconds=eta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Copia del cierre, con operaciones y terminales")
    parser.add_argument("--progress", action="store_true", help="Solo contar intentos y estimar servicio restante")
    parser.add_argument("output", type=Path, nargs="?", help="JSON nuevo fuera del cierre")
    args = parser.parse_args()
    os.umask(0o077)
    if args.progress:
        if args.output:
            parser.error("El seguimiento solo escribe en pantalla")
        print(json.dumps(progress(args.directory), indent=2, allow_nan=False))
        sys.exit(0)
    if not args.output:
        parser.error("Indicar el destino del informe o --progress")
    if args.output.resolve().is_relative_to(args.directory.resolve()):
        parser.error("Guardar el análisis fuera del cierre")
    result = analyze(args.directory)
    with args.output.open("x", encoding="utf-8") as dest:
        json.dump(result, dest, ensure_ascii=False, allow_nan=False, indent=2)
        dest.write("\n")
