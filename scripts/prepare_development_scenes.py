#!/usr/bin/env python3
"""Materializa escenas de desarrollo, un caché depurado y los planes Qwen E0."""

import argparse
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import prepare_f53_selector_qualification as offline

BASE = offline.BASE
SOURCES = BASE / "cierre-tfg-20261130/fuentes-calibracion"
REGIONAL = ROOT / ".runtime/madrid-expansion-preparation.EaJ8Sk8i/photos"
CACHE = BASE / "expanded-interactive/photos"
HISTORY = BASE / "fase-05-cotejo-referencias-20261129/audit.json"
PROFILE = ROOT / "fases/03_catalogo/perfil-madrid-20261014.json"
RUNTIME = offline.RUNTIME
read, require, checksum, asset = offline.read, offline.require, offline.checksum, offline.binding


def gallery_geometry(receipt=None):
    """Usa el catálogo de fase en escenas nuevas y conserva el sello de las antiguas."""
    from src.tfg_phase0.expansion_profile import MADRID_PROFILE_SHA256

    path = PROFILE
    expected = MADRID_PROFILE_SHA256
    if receipt is not None and receipt.get("sha256") != expected:
        path = ROOT / ".runtime/madrid-expansion-final.QfBK57hW/activation-profile/profile.json"
        expected = "01cd5940f8674ecc13a593cca8f58ac94ab7cda539255eb00b9d50f689a51d6d"
    require(path.resolve(strict=True) == path and checksum(path) == expected
            and (receipt is None or receipt == {"path": str(path), "sha256": expected}),
            "Perfil de preparación divergente")
    entry = read(path)["files"]["cells-centro-retiro-50m.geojson"]
    geometry = (ROOT / entry["path"]).resolve(strict=True)
    require(geometry.is_relative_to(ROOT) and checksum(geometry) == entry["sha256"],
            "Geometrías activas divergentes")
    return geometry


def write(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, sort_keys=True, indent=2)
        file.write("\n")


def digest(raw):
    return sha256(raw).hexdigest()


def projected_image(raw):
    from PIL import Image, ImageOps

    target = BytesIO()
    with Image.open(BytesIO(raw)) as image:
        pixels = ImageOps.exif_transpose(image).convert("RGB")
        pixels.thumbnail((2048, 2048))
        pixels.save(target, "JPEG", quality=94)
    return target.getvalue()


def materialize(path, selection, permission, cells):
    from PIL import Image
    from shapely.geometry import Point
    from shapely.ops import transform
    from src.tfg_phase0.crs import wgs84_to_epsg25830
    from src.tfg_phase0.factorial_observer import EGOCENTRIC, PRIVILEGED, query_id
    from src.tfg_phase0.private_photo_exclusion import photo_fingerprints

    rows = {r["proposed_calibration_id"]: r for r in read(SOURCES / "revision-de-fuentes.json")["records"]}
    old_cells = {c["candidate_id"] for r in read(HISTORY)["records"] for c in r["nominal_cells"]}
    old_photo_refs = read(ROOT / "results/generated/dialogue-development-h26-h37-v3/cohort.json")["queries"]
    old_hashes = {r["reference_image"]["sha256"] for r in old_photo_refs}
    old_hashes.add(read(BASE / "piloto-publico-plaza-20261130/expediente-publico.json")["testigo"]["sha256"])
    require({c["region"] for c in selection} == {"centro", "retiro"} and len(selection) == 2, "Se requieren dos zonas distintas")
    exclusions = {"contract": "atlas-global-photo-exclusion/v1", "asset_ids": [], "sequence_ids": [],
                  "source_urls": [], "sha256": [], "fingerprints": []}
    provenance, cases = [], []
    for case in selection:
        identifier = case["id"]
        query_id(identifier)
        source = rows[case["source_id"]]
        photo = SOURCES / source["preview"]["path"]
        raw = photo.read_bytes()
        source_hash = digest(raw)
        require(source_hash == source["preview"]["sha256"] and source_hash not in old_hashes
                and source["region"] == case["region"] and source["license"] in {"CC0 1.0", "CC BY-SA 4.0"},
                "Activos de desarrollo divergentes o ya usados")
        coord = source["camera_location_wgs84_as_reported"]
        nominal = Point(coord["lon"], coord["lat"])
        matches = [cid for cid, (region, geom) in cells.items() if region == case["region"] and geom.covers(nominal)]
        require(len(matches) == 1 and not old_cells.intersection(matches),
                "Posición publicada fuera de una celda activa nueva")

        def project(x, y, z=None):
            return wgs84_to_epsg25830(y, x)

        position = transform(project, nominal)
        novelty = min(position.distance(transform(project, cells[cid][1])) for cid in old_cells)
        image = projected_image(raw)
        with Image.open(BytesIO(image)) as clean:
            require(not clean.getexif() and "exif" not in clean.info and "xmp" not in clean.info, "Vista sin sanear")
        observer_file = path / "observer/views" / f"{identifier}.jpg"
        observer_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with observer_file.open("xb") as stream:
            stream.write(image)
        hashes = {source_hash, digest(image)}
        original = source["original_exif"]
        if checksum_original := source.get("independent_review_packet", {}).get("original_jpeg", {}).get("sha256"):
            hashes.add(checksum_original)
        fingerprints = photo_fingerprints(raw) | photo_fingerprints(image)
        provenance.extend([source["source_page"], original["source_original"]])
        exclusions["sha256"].extend(sorted(hashes))
        exclusions["fingerprints"].extend(sorted(fingerprints))

        description = case["description"]
        require(not PRIVILEGED.search(description) and all(f["literal"] in description for f in case["description_facts"]),
                "Descripción con campos privilegiados o citas divergentes")
        date.fromisoformat(source["capture_as_reported"][:10])
        statements = [{"id": f"s{index:02}", "literal": fact, "evidence_ids": ["view-1"], "verified_by": "revision-visual-desarrollo"}
                      for index, fact in enumerate(case["visible_details"], 1)]
        require(not any(PRIVILEGED.search(r["literal"]) or EGOCENTRIC.search(r["literal"]) for r in statements),
                "Los enunciados del observador requieren soporte y orientación acreditables")
        source_credit = {"author": source["author"], "license": source["license"], "source_page": source["source_page"],
                         "original_url": original["source_original"], "capture": source["capture_as_reported"],
                         "changes": "orientación EXIF aplicada y recodificación JPEG sin metadatos"}
        write(path / "observer/dossiers" / f"{identifier}.json", {
            "query_id": identifier, "description": description, "orientation_degrees": None,
            "evidence": [{"id": "view-1", "kind": "photo", "path": f"views/{identifier}.jpg",
                          "sha256": digest(image), "source": "fotografía real autorizada de desarrollo",
                          "date": source["capture_as_reported"][:10], "authorized_for_codex": True}],
            "statements": statements,
        })
        write(path / "custody/provenance" / f"{identifier}.json", {
            "query_id": identifier, "region": case["region"], "credit": source_credit, "reference_original": asset(photo),
            "sanitized_sha256": digest(image), "camera_as_reported": coord, "nominal_catalog_cell": matches[0],
            "distance_to_reviewed_historical_nominal_cells_m": round(novelty, 2),
            "camera_accuracy_verified": False, "scientific_ground_truth": False,
            "preparation_authorization_sha256": permission,
        })
        write(path / "evaluator/references" / f"{identifier}.json", {
            "query_id": identifier, "description_sha256": digest(description.encode()),
            "evidence_sha256": source_hash, "semantic_reference": case["description_facts"],
            "permitted_observer_evidence": statements, "unsupported_assertions": case["unsupported"],
            "independence": {"predeclared_before_outputs": True, "separate_reviewer_identity_verified": False},
            "read_after": "sealed_decision_receipt", "scientific_ground_truth": False,
        })
        write(path / "pipeline/input" / f"{identifier}.json", {"query_id": identifier, "description": description})
        cases.append({"query_id": identifier, "region": case["region"], "catalog_membership": True,
                      "distance_to_reviewed_historical_nominal_cells_m": round(novelty, 2),
                      "image_sha256_not_in_historical_development_references": True,
                      "roles": {name: checksum(path / folder / f"{identifier}.json") for name, folder in {
                          "input": "pipeline/input", "observer": "observer/dossiers",
                          "reference": "evaluator/references", "source": "custody/provenance"}.items()}})
    for key in ("sha256", "fingerprints"):
        exclusions[key] = sorted(set(exclusions[key]))
    write(path / "custody/exclusion-full.json", {**exclusions, "source_urls": sorted(set(provenance))})
    destination = path / "pipeline/exclusion.json"
    write(destination, exclusions)
    index = {x["query_id"]: x["roles"]["observer"] for x in cases}
    write(path / "observer/index.json", index)
    return cases, destination


def prepare_pool(directory, exclusion_path):
    from src.tfg_phase0.dialogue_text_blocks import digest as doc_digest
    from src.tfg_phase0.interactive_mapillary import InteractiveMapillary, VARIANT, image_quality
    from src.tfg_phase0.interactive_photo_cache import InteractivePhotoCache
    from src.tfg_phase0.private_photo_exclusion import PhotoExclusion, excludes_photo

    policy = PhotoExclusion.load(exclusion_path, doc_digest(read(exclusion_path)))
    idx = CACHE / "interactive-index.json"
    candidates = []
    for record in read(idx)["aliases"].values():
        if record["variant"] != VARIANT:
            continue
        path = CACHE / "blobs" / record["sha256"]
        require(path.is_file() and checksum(path) == record["sha256"], "Blob Mapillary archivado divergente")
        candidates.append((record["image_id"], record["metadata"], path))
    samples = {str(r["image_id"]): r for r in read(REGIONAL / "audit.json")["sample"]}
    for region in ("centro", "retiro"):
        for row in read(REGIONAL / f"{region}-metadata.json"):
            image_id = str(row["image_id"])
            path = REGIONAL / f"{image_id}.jpg"
            if path.is_file() and image_id in samples:
                sample = samples[image_id]
                require(checksum(path) == sample["sha256"], "Muestra regional divergente")
                candidates.append((image_id, {**row, "author": sample["creator"], "license": sample["license"].replace("CC-BY-SA-", "CC BY-SA ")}, path))
    safe_fields = ("image_id", "latitude", "longitude", "coordinate_source", "captured_at_epoch_ms",
                   "orientation_degrees", "orientation_source", "sequence_id", "camera_type",
                   "width_px", "height_px", "quality_score", "author", "license")
    # El caché se llena solo con los JPEG locales verificados, sin URLs de referencia privada ni credenciales.
    cache = InteractivePhotoCache(directory / "pipeline/photos")
    retained, seen, quarantine = {}, set(), []
    for image_id, metadata, path in sorted(candidates, key=lambda x: (x[0], str(x[2]))):
        require(metadata.get("source", "mapillary") == "mapillary", "Origen ajeno a la reserva Mapillary")
        raw = path.read_bytes()
        metadata = {k: metadata[k] for k in safe_fields if k in metadata}
        metadata.update(image_id=image_id, source="mapillary")
        sha = digest(raw)
        if excludes_photo(policy, metadata, image_id=image_id, sequence_id=metadata.get("sequence_id"), content=raw):
            quarantine.append({"sha256": sha, "reason": "selected_reference_or_near_duplicate"})
            continue
        try:
            quality = image_quality(raw)
        except (ValueError, OSError):
            quarantine.append({"sha256": sha, "reason": "quality_or_format"})
            continue
        if not metadata.get("author") or metadata.get("license") != "CC BY-SA 4.0":
            quarantine.append({"sha256": sha, "reason": "attribution_or_license_unverified"})
            continue
        metadata.update(quality, original=f"https://www.mapillary.com/app/?pKey={image_id}")
        if image_id in retained or sha in seen:
            continue
        record = cache.store(image_id, VARIANT, raw, metadata, reference="sealed-local-development-pool")
        retained[image_id] = record
        seen.add(sha)
    require(retained and not (seen & policy.hashes), "Depuración fotográfica incompleta")
    require(all(not excludes_photo(policy, row["metadata"], image_id=row["image_id"],
                                   sequence_id=row["metadata"].get("sequence_id"),
                                   content=(cache.root / "blobs" / row["sha256"]).read_bytes())
                for row in retained.values()), "Referencia privada en el pool del pipeline")
    # Ambos componentes deben instanciar el mismo filtro; una consulta sin red no puede materializar otro activo.
    acquisition = InteractiveMapillary(None, cache, {}, {}, exclusions=policy)
    require(acquisition.client is None and len(cache.inventory(VARIANT)) == len(retained), "Caché cerrado no reproducible")
    write(directory / "pipeline/photo-pool.json", {"contract": "development-local-photo-pool/v1",
          "photos": list(retained.values()), "network": False,
          "exclusion_sha256": policy.seal, "exact_and_perceptual_recheck_passed": True})
    return {"source_bindings": [asset(idx), *(asset(REGIONAL / f"{r}-metadata.json") for r in ("centro", "retiro"))],
            "audited": len(candidates), "usable_unique_jpegs": len(retained), "quarantine": quarantine,
            "panel_and_vlm_source": "same_offline_cache_and_exclusion",
            "future_definitive_panel_requires_ranking": True, "exclusion_canonical_sha256": policy.seal}


def tokenize_e0(inp):
    runtime = read(RUNTIME)
    child = subprocess.run([runtime["python"], "-IB", str(Path(__file__)), "--token-probe"],
                           input=json.dumps(inp), capture_output=True, text=True, timeout=60, check=True)
    return json.loads(child.stdout)


def token_probe():
    checkpoint = offline.paths()
    from transformers import AutoTokenizer
    import torch
    from scripts.qwen_gb10_ats_text import arguments, f53_tokenization
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize

    expected = json.load(sys.stdin)
    config, _ = arguments(expected)
    tok = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    tokens, count = tokenize(tok, {"prompt": expected["input"]["prompt"], "generation": config})
    require(not torch.cuda.is_available() and not torch.cuda.is_initialized(), "CUDA debe quedar oculta")
    print(json.dumps({"input_tokens": count, "max_new_tokens": config["max_new_tokens"], "context_tokens": config["context_tokens"],
                      "input_ids_sha256": f53_tokenization(tokens, count), "interpreter": sys.executable}))


def prepare_qwen(directory, cases):
    from scripts import qwen_gb10_supervised_text as cuda

    sys.path.insert(0, str(ROOT))
    from backend.atlas_api.dialogue_workers import operation_for
    from backend.atlas_api.dialogue_native import NativeWorkers, blocks
    from scripts.prepare_dq_pilot52_visual import digest as doc_digest

    os.environ.update(ATLAS_QWEN_TEXT_PROFILE="gb10_ats", ATLAS_QWEN_TEXT_RUNTIME=str(RUNTIME),
                      ATLAS_QWEN_TEXT_RUNTIME_SHA256=checksum(RUNTIME),
                      ATLAS_DQ_COMPACT_HISTORY="false", ATLAS_DQ_PILOT_PROFILE="cpu")
    os.environ.pop("ATLAS_DQ_INDEPENDENT_RUNTIME", None)
    os.environ.pop("ATLAS_DQ_INDEPENDENT_RUNTIME_SHA256", None)
    workers = NativeWorkers(directory / "pipeline/mount/history", external_acquisition=True)
    report = []
    for case in cases:
        query_id = case["query_id"]
        literal = read(directory / "pipeline/input" / f"{query_id}.json")["description"]
        session = str(uuid4())
        state = blocks.begin_cartographic(session, literal)
        payload = {"state": state, "turns": [], "request": blocks.cartographic_request(state, [], arm="common")}
        op = operation_for(session, "text", 0, "supervised", payload)
        packet = workers.root / op["operation_id"]
        packet.mkdir(mode=0o700, parents=True)
        stage, port = workers.text(op, payload, packet, Event())
        cancelled = Event()
        other = directory / "pipeline/parity" / op["operation_id"]
        other.mkdir(mode=0o700, parents=True)
        second, _ = workers.text(op, payload, other, cancelled)
        port.verify_packet()
        plan = stage.plan
        require(plan == second.plan and stage.expected == second.expected and plan["maximum_launches"] == 1
                and plan["retries"] == 0 and not port.output.exists(), "El plan E0 debe ser transportable y único")
        probe = tokenize_e0(stage.expected)
        require(probe["input_tokens"] + probe["max_new_tokens"] <= probe["context_tokens"], "Presupuesto insuficiente")
        output = directory / "pipeline" / f"{query_id}-qwen-e0.scope.json"
        write(output, {"contract": "development-qwen-e0-prepared/v1", "status": "SEALED_NATIVE_PLAN_PENDING_CUSTODY_AND_LIVE_PREFLIGHT",
                      "query_id": query_id, "input": asset(directory / "pipeline/input" / f"{query_id}.json"),
                      "envelope": op, "packet": asset(packet / "pending.json"),
                      "native_plan_sha256": doc_digest(plan), "operation_sha256": doc_digest(stage.expected),
                      "model": stage.expected["model"], "configuration_sha256": stage.expected["configuration_sha256"],
                      "execution": {"profile": cuda.PROFILE, "device": "NVIDIA GB10", "dtype": "BF16", "attention": "SDPA",
                                    "watchdog_seconds": plan["timeout_seconds"], "memory_max_bytes": plan["cgroup_memory_max"],
                                    "stagelease": True, "dq56": True, "memoryguard": True},
                      "budget": probe, "maximum_launches": 1, "retries": 0, "downloads": 0,
                      "preflight": "verify_custody_and_scope_then_native_live_DQ56",
                      "postflight": "same_natively_sealed_cgroup_removed_and_release_receipt",
                      "acceptance": "valid_terminal, blind_decision_receipt_before_reference, no_next_stage_on_unadmitted_text",
                      "reference_files_in_worker_input": False, "byte_equal_rebuild_same_native_port": True,
                      "authorization": "required_on_scope_sha256_after_custody_readback"})
        report.append({"query_id": query_id, "scope": asset(output), "native_plan_sha256": doc_digest(plan)})
    return report


def readiness(directory, cases):
    from backend.atlas_api.dialogue_refinement import visual_claims
    from backend.atlas_api.dialogue_refinement_conditioned import prepare_conditioned_extraction
    from src.tfg_phase0 import dialogue_scene_propositions as propositions

    result = []
    for row in cases:
        identifier = row["query_id"]
        text = read(directory / "pipeline/input" / f"{identifier}.json")["description"]
        source = offline.transcript_control(text)
        semantics, gaps = propositions.parse([text], "es", 0)
        f53 = prepare_conditioned_extraction(source, identifier)
        result.append({"query_id": identifier, "qwen_source_propositions": len(semantics),
                       "qwen_source_uncovered_spans_count": len(gaps),
                       "qwen_nominal_route_if_unchanged": "uncovered_literal" if gaps else "awaiting_blind_proposal",
                       "f53_e0_route": f53["route"], "f53_e0_uncovered_count": len(f53["coverage"]["pending"]),
                       "visual_e0_provisional_claims": len(visual_claims(source)),
                       "vlm_post_dialogue_eligible": False})
    return result


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-probe", action="store_true")
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--authorization", type=Path)
    args = parser.parse_args()
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "" and os.environ.get("HF_HUB_OFFLINE") == "1"
            and os.environ.get("TRANSFORMERS_OFFLINE") == "1", "Preparación offline obligatoria")
    if args.token_probe:
        return token_probe()
    offline.paths()
    support = Path(read(RUNTIME)["python"]).parent.parent / "lib/python3.12/site-packages"
    sys.path.append(str(support))
    from shapely.geometry import shape

    case_geometry = gallery_geometry()
    cells = {f["properties"]["candidate_id"]: (f["properties"]["region"], shape(f["geometry"]))
             for f in read(case_geometry)["features"]}
    require(len(cells) == 1671, "Catálogo distinto de 1.671 candidatos")
    output = args.directory.resolve()
    output.mkdir(mode=0o700)
    cases, exclusions = materialize(output, read(args.selection)["cases"], checksum(args.authorization), cells)
    pool = prepare_pool(output, exclusions)
    # El backend común se carga antes de los módulos del supervisor, que fijan el árbol histórico DQ56.
    report = readiness(output, cases)
    qwen = prepare_qwen(output, cases)
    write(output / "preparation.json", {"contract": "two-development-scenes-preparation/v1",
          "scope": "functional_development_only", "authorization": asset(args.authorization), "catalog": asset(PROFILE),
          "cases": cases, "photo_pool": pool, "preexisting_photo_use_only": True, "readiness": report, "qwen_e0": qwen,
          "model_loads": 0, "inferences": 0, "downloads": 0, "reserved_sets_opened": False, "host_isolation_certified": False})
    print(json.dumps({"cases": len(cases), "qwen": qwen, "pool_jpegs": pool["usable_unique_jpegs"], "readiness": report},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
