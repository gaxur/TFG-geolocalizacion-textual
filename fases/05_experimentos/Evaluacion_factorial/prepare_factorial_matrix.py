#!/usr/bin/env python3
"""Genera el CSV sintético o coteja en lectura la proyección de inferencia. Sin despacho."""

import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from src.tfg_phase0.refinement_pipeline import (
    FACTORIAL_PROVISIONAL_STRATA,
    FACTORIAL_REGIONS,
    PGX_DEVELOPMENT_TEXT_SHA256,
    plan_factorial_runs,
)

WORDS = {"short": (25, 45), "medium": (55, 85), "long": (100, 140)}


def clip_positions(text):
    """Cuenta inicio y fin con el tokenizador de CT2L, sin cargar los pesos."""
    import clip
    from clip.clip import _tokenizer

    content = _tokenizer.encode(text)
    if len(content) + 2 > 300:
        raise ValueError("El literal supera las 300 posiciones de CT2L")
    expected = [_tokenizer.encoder["<|startoftext|>"], *content, _tokenizer.encoder["<|endoftext|>"]]
    ids = clip.tokenize(text, context_length=300, truncate=False)[0].tolist()
    if ids != expected + [0] * (300 - len(expected)):
        raise ValueError("El tokenizador de CT2L no reproduce el literal")
    return len(expected)


def check_cohort(cohort, *, positions=clip_positions, observer=None, manifest=None):
    """Solo acepta las cuatro columnas públicas. Devuelve agregados sin textos, rutas ni GT."""
    from src.tfg_phase0.factorial_observer import public_text, query_id, validate_public

    if not isinstance(cohort, list) or len(cohort) != 50:
        raise ValueError("Se requieren 50 ubicaciones")
    locations, counts, seals = [], [], {}
    for row in cohort:
        if not isinstance(row, dict) or set(row) != {"location_id", "region", "description_length", "description"}:
            raise ValueError("Solo se admite la proyección de inferencia")
        key = row["location_id"]
        query_id(key)
        text = public_text(row["description"])
        if row["description_length"] not in WORDS:
            raise ValueError("Estrato desconocido")
        low, high = WORDS[row["description_length"]]
        if not low <= len(text.split()) <= high:
            raise ValueError("Banda y número de palabras incompatibles")
        seal = sha256(text.encode()).hexdigest()
        if seal in seals.values() or sha256(text.strip().encode()).hexdigest() == PGX_DEVELOPMENT_TEXT_SHA256:
            raise ValueError("Literal duplicado o de desarrollo")
        seals[key] = seal
        locations.append({k: v for k, v in row.items() if k != "description"})
    planned = plan_factorial_runs(locations)
    for row in cohort:
        used = positions(row["description"])
        if type(used) is not int or not 2 <= used <= 300:
            raise ValueError("Recuento CLIP incompatible")
        counts.append(used)
    dialogues = sum(r["modules"].dialogue for r in planned)
    if (observer is None) != (manifest is None):
        raise ValueError("Se necesitan ambos manifiestos para cotejar la matriz preparada")
    if manifest is not None:
        from scripts.run_factorial_runtime import VARIANT_LABELS, session_namespace, valid_sha
        from src.tfg_phase0.factorial_execution import PROTOCOL, _factorial_blocks

        validate_public(observer, cohort)
        runtime = manifest["runtime"]
        session_namespace(manifest)  # Verifica también el sello y el ámbito de los canales.
        if (manifest["contract"] != "factorial-inference/v1" or manifest["protocol"] != PROTOCOL
                or manifest["catalog_count"] != 1671 or "pgx_batch_config_sha256" not in runtime
                or runtime["variant_labels"] != VARIANT_LABELS or "prefix_reuse" in runtime
                or runtime["observer_sha256"] != observer["sha256"]
                or observer["budget_mode"] != "included_only" or observer["custody_only"] is not False
                or not valid_sha(observer["projection_sha256"]) or not valid_sha(observer["session_binding_sha256"])
                or type(observer["max_calls"]) is not int or observer["max_calls"] != dialogues * 3):
            raise ValueError("Manifiestos incompatibles con la ejecución independiente")
        _factorial_blocks(manifest["jobs"])
        for job, plan in zip(manifest["jobs"], planned, strict=True):
            if (any(job[k] != plan[k] for k in ("location_id", "region", "description_length", "variant"))
                    or job["description_sha256"] != seals[job["location_id"]]):
                raise ValueError("La matriz no reproduce la cohorte en el orden del ejecutor")
    return dict(descripciones=len(counts), maximo_posiciones=max(counts), filas_previstas=len(planned),
                con_dialogo=dialogues, maximo_respuestas_independientes=dialogues * 3,
                manifiestos_cotejados=manifest is not None, acredita_referencias=False, autoriza_ejecucion=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path, help="Crear únicamente el CSV sintético")
    mode.add_argument("--cohorte", type=Path, help="Comprobar el JSON de inferencia sin materializar filas")
    parser.add_argument("--observador", type=Path)
    parser.add_argument("--manifiesto", type=Path)
    args = parser.parse_args()
    if (args.manifiesto is None) != (args.observador is None) or (args.output and args.manifiesto):
        parser.error("--manifiesto y --observador se usan juntos con --cohorte")
    if args.cohorte:
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
        from src.tfg_phase0.factorial_observer import read_observer_json

        try:
            def read(path):
                return read_observer_json(path.read_bytes()) if path else None
            print(json.dumps(check_cohort(read(args.cohorte), observer=read(args.observador),
                                         manifest=read(args.manifiesto))))
        except (ValueError, KeyError, TypeError, OSError):
            sys.exit("Revisar la proyección, bandas, posiciones de CLIP y manifiestos en custodia.")
        return
    locations = [
        {"location_id": f"synthetic-{region}-{length}-{index:02}",
         "region": region, "description_length": length}
        for region in FACTORIAL_REGIONS
        for length, count in FACTORIAL_PROVISIONAL_STRATA.items()
        for index in range(1, count + 1)
    ]
    rows = plan_factorial_runs(locations)
    with args.output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("location_id", "region", "description_length", "variant", "qwen", "ct2l",
                         "dialogue", "osm", "vlm", "status"))
        for row in rows:
            modules = row["modules"]
            writer.writerow((row["location_id"], row["region"], row["description_length"], row["variant"],
                             1, 1, int(modules.dialogue), int(modules.osm), int(modules.vlm), "synthetic"))


if __name__ == "__main__":
    main()
