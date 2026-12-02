#!/usr/bin/env python3
"""Comprueba los dos bundles y ejecuta un ranking único sobre la matriz conjunta."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from time import perf_counter

from src.tfg_phase0.crosstext2loc_runtime import (
    EXPECTED_CHECKPOINT_NAME, GalleryConfig, ResidentGallery, exhaustive_rank,
)


ROOT = Path(__file__).resolve().parents[1]


def data(path):
    return json.loads(path.read_bytes())


def indexed_manifests(directory, lineage):
    result = {}
    for path in directory.glob("*/manifest.json"):
        key = data(path)[lineage]["manifest_sha256"]
        if key in result:
            raise ValueError(f"Dos bundles reclaman la misma identidad: {lineage}")
        result[key] = path
    return result


def load_joint_gallery(staging, raster, embedding, *, manifests=None, deep_validate=True):
    import numpy as np

    f1 = Path(staging) / "f1"
    logical = data(f1 / "combined-search-manifest.json")
    if manifests is None:
        visuals = indexed_manifests(Path(raster) / "raster", "catalog")
        embeddings = indexed_manifests(Path(embedding) / "embeddings", "visual_dataset")
    parts, lineage, cells, raster_hashes = [], [], {}, {}
    parameters = None
    for entry in logical["regions"]:
        region = entry["region"]
        manifest = f1 / entry["manifest"]
        path = manifests[region]["visual"] if manifests is not None else visuals[entry["manifest_sha256"]]
        visual_hash = sha256(path.read_bytes()).hexdigest()
        emb = manifests[region]["embedding"] if manifests is not None else embeddings[visual_hash]
        part = ResidentGallery.load(
            GalleryConfig(region, manifest, f1 / f"{region}-f4-full-selection.json", path.parent, emb.parent),
            region_config=f1 / entry["config"], deep_validate_visual_assets=deep_validate,
        )
        if part.catalog.sha256 != entry["manifest_sha256"] or len(part.candidate_ids) != entry["cells"]:
            raise ValueError("El bundle no corresponde al catálogo regional sellado")
        current = tuple(part.embedding_manifest[key] for key in ("model", "checkpoint", "preprocessing"))
        if parameters is not None and current != parameters:
            raise ValueError("Los bundles usan modelos o preprocesados distintos")
        parameters = current
        parts.append(part)
        raster_hashes.update({row["candidate_id"]: row["image_sha256"] for row in part.visual_manifest["images"]})
        for cell in part.catalog.candidates:
            if cell.candidate_id in cells:
                raise ValueError(f"ID repetido entre regiones: {cell.candidate_id}")
            cells[cell.candidate_id] = (cell, region)
        lineage.append({"region": region, "catalog_sha256": part.catalog.sha256,
                        "visual_sha256": visual_hash, "embedding_sha256": sha256(emb.read_bytes()).hexdigest(),
                        "visual_dataset_id": part.visual_manifest["visual_dataset_id"],
                        "embedding_dataset_id": part.embedding_manifest["embedding_dataset_id"]})
    ids = tuple(key for part in parts for key in part.candidate_ids)
    if list(ids) != logical["candidate_order"] or len(ids) != len(set(ids)) or len(ids) != 1671:
        raise ValueError("El orden de embeddings no coincide con las 1.671 celdas")
    matrix = np.ascontiguousarray(np.concatenate([part.matrix for part in parts]), dtype="<f4")
    norms = np.linalg.norm(matrix, axis=1)
    if matrix.shape != (1671, 768) or not np.isfinite(matrix).all() or not np.allclose(norms, 1, atol=1e-5, rtol=0):
        raise ValueError("Dimensiones, valores o normas L2 divergentes")
    vectors = {}
    for candidate_id, vector in zip(ids, matrix, strict=True):
        vectors.setdefault(sha256(vector.tobytes()).hexdigest(), []).append(candidate_id)
    duplicate_groups = [group for group in vectors.values() if len(group) > 1]
    if any(len({raster_hashes[key] for key in group}) != 1 for group in duplicate_groups):
        raise ValueError("Hay vectores idénticos para raster con contenido distinto")
    integrity = {"shape": list(matrix.shape), "dtype": str(matrix.dtype), "all_finite": True,
                 "l2_norm_min": float(norms.min()), "l2_norm_max": float(norms.max()),
                 "unique_candidate_ids": len(ids), "duplicate_vector_groups_with_identical_raster": duplicate_groups}
    return matrix, ids, cells, lineage, integrity


def load_pinned_runtime(path):
    spec = importlib.util.spec_from_file_location("src.tfg_phase0.expansion_ct2l_pinned_runtime", path)
    if spec is None or spec.loader is None:
        raise ValueError("No se puede importar el cargador CT2L fijado")
    runtime = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = runtime
    spec.loader.exec_module(runtime)
    return runtime


def rank_in_worker(staging, raster, image, utils_sha, embedding, text_runtime, *, output,
                   query="There is a tree-lined path next to a building with a stone facade.",
                   manifests=None, deep_validate=True, evidence=None):
    started = perf_counter()
    matrix, ids, cells, lineage, integrity = load_joint_gallery(
        staging, raster, embedding, manifests=manifests, deep_validate=deep_validate,
    )
    loaded = perf_counter()
    runtime = load_pinned_runtime(text_runtime)
    model = runtime.ModelConfig(ROOT / "checkpoints/CrossText2Loc" / EXPECTED_CHECKPOINT_NAME,
                                Path("/models/ViT-L-14-336px.pt"), ROOT / "external/CVG-Text", utils_sha,
                                loader="direct_mmap_text")
    encoder = runtime.OpenAIClipTextEncoder.load(model)
    model_time = perf_counter()
    try:
        vector = encoder.encode_text(query)
        text_time = perf_counter()
        ranking = exhaustive_rank(matrix, ids, vector, len(ids))
        finished_rank = perf_counter()
        resources = encoder.cuda_memory()
    finally:
        encoder.close()
    rows = []
    for index, (candidate_id, score) in enumerate(ranking, 1):
        cell, region = cells[candidate_id]
        rows.append({"candidate_id": candidate_id, "rank": index, "cosine_similarity": float(score),
                     "latitude": cell.latitude, "longitude": cell.longitude, "region": region})
    document = {"contract_version": "expanded-madrid-exhaustive-ct2l/v1", "gallery_id": "madrid-centro-retiro-50m",
                "candidate_count": len(rows), "region_manifests": lineage, "image": image,
                "query": {"purpose": "interactive_session" if evidence else "development_catalog_smoke",
                          "text": query, "language": "en"},
                "text_loader": {"id": model.loader, "sha256": sha256(Path(text_runtime).read_bytes()).hexdigest()},
                "ground_truth_used": False, "exhaustive": True, "ranking": rows, "embedding_integrity": integrity,
                "reserve_top50": [r["candidate_id"] for r in rows[:50]], "visible_top10": rows[:10],
                "cuda": resources,
                "durations_seconds": {"asset_verification": loaded - started, "model_load": model_time - loaded,
                                      "text_encoding": text_time - model_time, "ranking": finished_rank - text_time}}
    if evidence is not None:
        document.update(evidence)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(document, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")
