"""Tablas y figura agregadas de un cierre ya evaluado. No recibe GT ni ejecuta modelos."""
import argparse
import csv
from importlib import import_module
from itertools import combinations
import json
import os
from pathlib import Path
from statistics import mean
import sys
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

lt = import_module("fases.06_analisis_documentacion.latencia_factorial")
fx = lt.fx


def resources(path, operations):
    """Asocia telemetría por terminal. Un valor ausente no equivale a consumo cero."""
    if path is None:
        return {}
    doc = lt.read_sealed(path)
    if (doc["contract"] != "factorial-resources/v1"
            or doc["completion_sha256"] != operations["completion_sha256"]):
        raise ValueError("Recursos de otro cierre")
    allowed = {r["terminal_sha256"] for r in operations["rows"]}
    by_id = {}
    for item in doc["rows"]:
        key = item["terminal_sha256"]
        if (key not in allowed or key in by_id or set(item) != {"terminal_sha256", "peak_bytes", "cpu_seconds"}
                or type(item["peak_bytes"]) is not int or item["peak_bytes"] < 0
                or lt.seconds(item["cpu_seconds"]) is None):
            raise ValueError("Recursos duplicados o incompatibles")
        by_id[key] = item
    return by_id


def summarize(directory, evaluation, telemetry=None):
    report = lt.read_sealed(evaluation)
    operations, blocks, timings = lt.load_block(directory)
    manifest = lt.read_sealed(directory / "manifest.json")
    if (report["contract"] not in ("factorial-evaluation/v1", "factorial-evaluation/v2")
            or manifest["contract"] != "factorial-inference/v1"
            or report["completion_sha256"] != operations["completion_sha256"]
            or manifest["sha256"] != operations["manifest_sha256"]):
        raise ValueError("Cierres incompatibles")
    measures = resources(telemetry, operations)
    rows = report["rows"]
    for row, job, op in zip(rows, manifest["jobs"], operations["rows"], strict=True):
        if (any(row[k] != job[k] for k in ("variant", "region", "description_length", "location_id"))
                or any(row[k] != op[k] for k in ("status", "elapsed_seconds", "stages"))):
            raise ValueError("Fila geográfica desalineada")
    tags = {v: k for k, v in lt.LABELS.items()}
    tab, comparisons, effects = [], [], []
    strata = [("all", "all")] + [(k, v) for k in ("region", "description_length")
                                for v in sorted({row[k] for row in rows})]
    for axis, value in strata:
        subset = [b for b in blocks if axis == "all" or rows[b[0]][axis] == value]
        fields = dict(axis=axis, group=value)
        indexes = [{lt.LABELS[rows[i]["variant"]]: i for i in b} for b in subset]
        for label in tags:
            ids = [block[label] for block in indexes]
            stats = lt.summary([timings[i] for i in ids])
            peak = [measures.get(operations["rows"][i]["terminal_sha256"], {}) for i in ids]
            top = lt.stats(lt.seconds(rows[i]["minimum_error_m"]["1"]) for i in ids)
            tab.append(dict(**fields, variant=label, n=len(ids), top1_n=top["n"], top1_median_m=top["median"],
                            top1_mean_m=top["mean"], top1_p95_m=top["p95"],
                            failed=sum(rows[i]["status"] not in fx.VALID_STATES for i in ids),
                            fallback=stats["refinement_fallback"], recovered=stats["recovery"],
                            elapsed_n=stats["terminal_s"]["n"], elapsed_median_s=stats["terminal_s"]["median"],
                            reused=sum(timings[i]["reused"] for i in ids), resource_n=sum(map(bool, peak)),
                            peak_bytes=max((r["peak_bytes"] for r in peak if r), default=None),
                            cpu_seconds=sum(r["cpu_seconds"] for r in peak if r) if any(peak) else None))
        for k in map(str, fx.K_VALUES):
            for radius in (None, *report["thresholds_m"]):
                scores = [row["recall"][k] if radius is None else row["georecall"][k][str(radius)] for row in rows]
                if any(x is not None and type(x) is not bool for x in scores):
                    raise ValueError("Acierto no booleano")
                info = dict(**fields, k=int(k), metric="Recall" if radius is None else "GeoRecall", radius_m=radius)
                for label in tags:
                    rate = fx._rate(scores[b[label]] for b in indexes)
                    comparisons.append(dict(**info, variant=label, **rate))
                for factor, effect in fx._paired_effects(subset, scores).items():
                    effects.append(dict(**info, contrast=factor, **effect))
                for a, b in combinations(tags, 2):
                    diff = [scores[x[b]] - scores[x[a]] for x in indexes
                            if scores[x[b]] is not None and scores[x[a]] is not None]
                    effects.append(dict(**info, contrast=b+"-"+a, n=len(diff), effect=mean(diff) if diff else None))
    return fx.sealed(dict(contract="factorial-summary/v1", evaluation_sha256=report["sha256"],
                          operations_sha256=operations["sha256"], synthetic="fixture" in manifest["runtime"],
                          groups=tab, metrics=comparisons, effects=effects))


def figure(report):
    """Barras con la misma escala de proporción para las ocho variantes."""
    header = "Prueba sintética" if report["synthetic"] else "Evaluación factorial"
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="790" height="418" viewBox="0 0 790 418">',
             '<rect width="790" height="418" fill="white"/><g font-family="sans-serif" fill="#192c40">',
             f'<text x="24" y="35" font-size="21">{header} · Recall@1 por región</text>',
             '<text x="24" y="60">Centro en azul · Retiro en verde · Aciertos / casos evaluables</text>']
    for row in report["metrics"]:
        if row["axis"] != "region" or row["metric"] != "Recall" or row["k"] != 1:
            continue
        i = int(row["variant"][1:])-1
        centro = row["group"] == "centro"
        y = 78 + 41*i + (0 if centro else 16)
        if centro:
            parts.append(f'<text x="24" y="{y+19}">{row["variant"]}</text>')
        color = "#305b93" if centro else "#0a7868"
        width = 542*(row["rate"] or 0)
        label = f'{row["hits"]}/{row["n"]}' if row["n"] else "Sin datos"
        parts.append(f'<rect x="82" y="{y}" width="542" height="13" fill="#eef2f6"/>'
                     f'<rect x="82" y="{y}" width="{width:.2f}" height="13" fill="{color}"/>'
                     f'<text x="640" y="{y+12}" font-size="14">{label}</text>')
    return "".join(parts) + "</g></svg>\n"


def export(directory, evaluation, output, telemetry=None):
    if output.resolve().is_relative_to(directory.resolve()) or os.path.lexists(output):
        raise ValueError("Se necesita un destino nuevo fuera del cierre")
    result = summarize(directory, evaluation, telemetry)
    with TemporaryDirectory(dir=output.parent) as temp:
        dest = Path(temp) / "summary"
        dest.mkdir(mode=0o700)
        (dest / "resumen.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        (dest / "recall.svg").write_text(figure(result), encoding="utf-8")
        for field in ("groups", "metrics", "effects"):
            with (dest / (field+".csv")).open("x", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(result[field][0]))
                writer.writeheader()
                writer.writerows(result[field])
        dest.rename(output)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("evaluation", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--resources", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    print(export(args.directory, args.evaluation, args.output, args.resources)["sha256"])
