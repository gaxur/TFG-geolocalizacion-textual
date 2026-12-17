#!/usr/bin/env python3
"""Prepara en custodia el borrador del inventario de exclusión del piloto Q1."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory


EXECUTOR_UID = 1000
PILOT_REFERENCE = "H33"
COHORT = Path("results/generated/dialogue-development-h26-h37-v3/cohort.json")
WITNESS = Path(".runtime/dq-flex-batch-development/e0.selection.json")
DEV_ARCHIVE = Path("results/generated/mapillary/h26-h37-calibration-v1")
DEV_AUDIT = Path(".runtime/mvp-general-development/fase-05-cotejo-referencias-20261129/audit.json")
CANDIDATES = Path(".runtime/madrid-expansion-preparation.EaJ8Sk8i/photos")


def source_file(root, relative):
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Una fuente queda fuera del archivo autorizado")
    return path


def read(root, relative, *, expected_sha256=None):
    blob = source_file(root, relative).read_bytes()
    if expected_sha256 is not None and sha256(blob).hexdigest() != expected_sha256:
        raise ValueError("Una fuente diverge del recibo histórico")
    return json.loads(blob)


def single_h33(rows):
    matches = [row for row in rows if row["query_id"] == PILOT_REFERENCE]
    if len(matches) != 1:
        raise ValueError("El registro de desarrollo del testigo es ambiguo")
    return matches[0]


def write_private(path, data):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
        stream.write(data)


def prepare(archive_root, custody_dir):
    uid = os.geteuid()
    if uid in (0, EXECUTOR_UID):
        raise ValueError("Usar la identidad de custodia autorizada, separada del ejecutor de la PGX")
    custody = custody_dir.resolve(strict=True)
    mode = custody.stat()
    if not custody.is_dir() or mode.st_uid != uid or mode.st_mode & 0o077:
        raise ValueError("El destino debe ser un directorio privado de la cuenta de custodia")
    target = custody / "inventario-q1"
    if target.exists() or target.is_symlink():
        raise ValueError("Ya existe un borrador de Q1 en ese directorio")

    root = archive_root.resolve(strict=True)
    witness = read(root, WITNESS)
    audit = read(root, DEV_AUDIT)
    cohort = read(root, COHORT, expected_sha256=witness["cohort_sha256"])
    if (witness["query_id"] != PILOT_REFERENCE or audit["partition"] != "development"
            or cohort["partition"] != "development" or witness["ground_truth_used"] is not False):
        raise ValueError("Las referencias no corresponden al piloto de desarrollo")
    asset_manifest = DEV_ARCHIVE / "assets-hashed.json"
    annotation = DEV_ARCHIVE / "remote-campaign-annotations.frozen.json"
    record = single_h33(read(root, annotation, expected_sha256=audit["inputs"][annotation.name])["observations"])
    reference = record["reference_asset"]
    image = single_h33(cohort["queries"])["reference_image"]
    reviewed = single_h33(audit["records"])
    if (record["partition"] != "development" or record["lifecycle_status"] != "frozen"
            or reference["role"] != "reference_only_not_vlm_input"
            or reference["source"]["provider"] != "Mapillary"
            or reference["image_id"] != image["image_id"]
            or reference["download"]["sha256"] != image["sha256"]
            or reviewed["reference_sha256"] != image["sha256"]
            or witness["testigo"] != {"path": image["logical_path"], "sha256": image["sha256"]}):
        raise ValueError("La identidad del testigo y su foto de referencia divergen")
    assets = read(root, asset_manifest, expected_sha256=audit["inputs"][asset_manifest.name])["assets"]
    asset = single_h33([row for row in assets if row["role"] == "reference_annotation_only"])
    original = source_file(root, image["logical_path"])
    if (source_file(root, DEV_ARCHIVE / asset["logical_path"]) != original
            or asset["image_id"] != image["image_id"]
            or asset["sha256"] != image["sha256"] or asset["status"] != "downloaded"):
        raise ValueError("La copia archivada no corresponde al registro congelado")
    content = original.read_bytes()
    if (original.suffix.lower() not in (".jpg", ".jpeg") or len(content) != asset["size_bytes"]
            or sha256(content).hexdigest() != image["sha256"]):
        raise ValueError("La fotografía archivada no coincide con su recibo")

    image_id = image["image_id"]
    sequence = reference["sequence_id"]
    url = asset["source_page_url"]
    if not sequence or not url or url != image["source_page_url"]:
        raise ValueError("Falta acreditar la secuencia o la URL del original")
    identities = {image_id: (sequence, url)}
    verifications = {row["image_id"]: row for row in record["verification_assets"]}
    for alias in assets:
        alias_id = alias["image_id"]
        if (alias["query_id"] != PILOT_REFERENCE or alias_id == image_id
                or alias["sha256"] != image["sha256"]):
            continue
        verified = verifications.get(alias_id)
        if (not verified or verified["download"]["sha256"] != image["sha256"]
                or alias["status"] != "downloaded" or verified["source"]["provider"] != "Mapillary"
                or not verified["sequence_id"] or not alias["source_page_url"]
                or sha256(source_file(root, DEV_ARCHIVE / alias["logical_path"]).read_bytes()).hexdigest()
                != image["sha256"]):
            raise ValueError("Una coincidencia exacta carece de un origen completo")
        identities[alias_id] = (verified["sequence_id"], alias["source_page_url"])
    candidate_matches = set()
    for region in ("centro", "retiro"):
        for row in read(root, CANDIDATES / f"{region}-metadata.json"):
            key = str(row["image_id"])
            if key in identities and row.get("sequence_id"):
                if row["sequence_id"] != identities[key][0]:
                    raise ValueError("La secuencia del registro congelado diverge del inventario candidato")
                candidate_matches.add(key)

    original_name = "original" + original.suffix.lower()
    draft = {
        "photos": [original_name],
        "asset_ids": [["mapillary", key] for key in sorted(identities)],
        "sequence_ids": [["mapillary", value] for value in sorted({item[0] for item in identities.values()})],
        "source_urls": sorted({item[1] for item in identities.values()}),
    }
    independence = read(root, DEV_ARCHIVE / "pixel-independence.json")
    if independence["contract_version"] != "h26-h37-pixel-independence-v1":
        raise ValueError("Recibo histórico de solapamiento incompatible")
    historical_near = sum(row["query_id"] == PILOT_REFERENCE
                          for row in independence["near_duplicate_review_queue"])
    historical_exact = sum(image_id in pair for pair in independence["exact_duplicates"])
    review = {
        "status": "borrador_pendiente_de_confirmacion",
        "alcance": "piloto funcional de desarrollo desde Q1",
        "originales_confirmados": 1,
        "derivados_distintos_acreditados_por_el_registro_del_testigo": 0,
        "activos": len(draft["asset_ids"]), "secuencias": len(draft["sequence_ids"]),
        "urls": len(draft["source_urls"]),
        "secuencias_cotejadas_en_inventario_candidato": len(candidate_matches),
        "identidades_con_bytes_iguales_verificadas": len(identities) - 1,
        "coincidencias_exactas_en_recibo_historico": historical_exact,
        "coincidencias_perceptuales_en_recibo_historico": historical_near,
        "procedencia": "referencia de desarrollo Mapillary congelada y copia del testigo con el mismo SHA-256",
        "pendiente": [
            "Confirmar si la descripción inicial se redactó a partir de imágenes adicionales.",
            "Resolver coincidencias del recibo histórico y confirmar derivados o vistas adicionales.",
            "Confirmar qué otras referencias históricas reservadas cubre este piloto.",
        ],
    }
    with TemporaryDirectory(dir=custody) as temporary:
        stage = Path(temporary) / "inventory"
        stage.mkdir(mode=0o700)
        write_private(stage / original_name, content)
        for name, data in (("inventario-revisado.borrador.json", draft), ("revision-inventario-q1.json", review)):
            write_private(stage / name, json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")
        stage.rename(target)
    return review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path, required=True, help="Raíz del archivo autorizado en custodia")
    parser.add_argument("--custody-dir", type=Path, required=True, help="Directorio privado propio del custodio")
    args = parser.parse_args()
    try:
        review = prepare(args.archive_root, args.custody_dir)
    except (OSError, KeyError, TypeError, ValueError) as error:
        detail = str(error) if type(error) is ValueError else type(error).__name__
        parser.exit(1, f"Preparación de Q1 detenida. {detail}\n")
    print(json.dumps(review, ensure_ascii=False))


if __name__ == "__main__":
    main()
