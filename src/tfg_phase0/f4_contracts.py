"""Constantes y perfil experimental de los contratos visuales F4."""

from __future__ import annotations

from copy import deepcopy
from typing import Any


F4_VISUAL_CONTRACT_VERSION = "f4-visual-dataset-v2"
F4_VISUAL_GENERATOR_VERSION = "phase4-visual-dataset-v2"
F4_SOURCE_CONTRACT_VERSION = "f4-osm-source-v1"
F4_RENDERER_CONTRACT_VERSION = "f4-renderer-provenance-v1"
F4_SELECTION_VERSION = "f4-nine-candidates-v1"
F4_SELECTION_SHA256 = "40cd0cf8e684aea65f6c782971bae8b8152824587e8a009fbce072e4706ffa6e"
F4_FULL_SELECTION_VERSION = "f4-full-50m-gallery-v1"
F4_FULL_SELECTION_POLICY = "full_verified_catalog_order_v1"
F4_FULL_CANDIDATE_COUNT = 253
F4_FULL_SELECTION_SHA256 = "2758a291222646cc84ec1ee1bcbfd69759a066d968129d202f457754de712389"
F4_FULL_SELECTIONS = {
    F4_FULL_SELECTION_VERSION: {
        "spacing_m": 50,
        "cell_size_m": 50,
        "candidate_count": F4_FULL_CANDIDATE_COUNT,
        "selection_sha256": F4_FULL_SELECTION_SHA256,
    },
    "f4-full-25m-gallery-v1": {
        "spacing_m": 25,
        "cell_size_m": 25,
        "candidate_count": 1115,
        "selection_sha256": "e5f28809d3fb85277a4211c6871ce165aacc0a15a69e7393bbd6299672acb5f0",
    },
    "expansion-staging-centro-50m": {
        "spacing_m": 50,
        "cell_size_m": 50,
        "region_id": "madrid_expansion_centro",
        "candidate_count": 1120,
        "selection_sha256": "0f111cb7517303f80111a2e5bdce9716ca78a124b2e8a46c34a5901664dc6a1b",
    },
    "expansion-staging-retiro-50m": {
        "spacing_m": 50,
        "cell_size_m": 50,
        "region_id": "madrid_expansion_retiro",
        "candidate_count": 551,
        "selection_sha256": "68b6737c18210dd7e4375eace6514d9a342137af7934c5ee512d9a4733b77dcb",
    },
}
F4_EMBEDDING_CONTRACT_VERSION = "f4-image-embeddings-v2"
F4_EMBEDDING_GENERATOR_VERSION = "phase4-crosstext2loc-embeddings-v1"
F4_RETRIEVAL_CONTRACT_VERSION = "f4-exhaustive-retrieval-v2"

F4_EXPERIMENTAL_PROFILE_ID = "crosstext2loc-osm-z18-crop256-resize512-exp-v2"
F4_PROFILE_STATUS = "experimental_unconfirmed"
F4_EMBEDDING_DIMENSION = 768
F4_IMAGE_STATUSES = ("generated", "failed", "insufficient_source")
F4_ERROR_CODES = (
    "source_does_not_cover_output_bbox",
    "renderer_failed",
    "invalid_rendered_mosaic",
)

F4_SELECTED_CANDIDATES = (
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0001_C0001", "edge_southwest"),
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0004_C0008", "interior_south"),
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0004_C0016", "edge_east"),
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0008_C0001", "edge_west"),
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0008_C0004", "interior_west"),
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0008_C0008", "interior_center"),
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0008_C0012", "interior_east"),
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0008", "interior_north"),
    ("MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0016_C0008", "edge_north"),
)

_EXPERIMENTAL_VISUAL_PROFILE: dict[str, Any] = {
    "profile_id": F4_EXPERIMENTAL_PROFILE_ID,
    "compatibility_status": F4_PROFILE_STATUS,
    "modality": "osm_raster_map",
    "center_source": "f1_candidate_center_wgs84",
    "render_crs": "EPSG:3857",
    "orientation": "north_up",
    "zoom": 18,
    "tile_size_px": 256,
    "upstream_requested_half_extent_projected_m": 33.6256,
    "native_crop_width_px": 256,
    "native_crop_height_px": 256,
    "crop_anchor": "candidate_global_pixel_subpixel",
    "output_width_px": 512,
    "output_height_px": 512,
    "output_color_mode": "RGB",
    "output_format": "PNG",
    "resize_interpolation": "bicubic",
    "model_preprocessing": {
        "implementation": "openai_clip",
        "model": "ViT-L/14@336px",
        "input_width_px": 336,
        "input_height_px": 336,
        "policy": "official_clip_preprocess",
    },
    "evidence": {
        "upstream_repository_commit": "6910d2747a94fbe985309bde60cd4732bcbbf50f",
        "upstream_script": "external/CVG-Text/download_osm_street.py",
        "decision": "D007",
        "limitation": "upstream_script_saves_img_instead_of_computed_img_crop",
        "interpretation": "experimental_native_z18_crop_not_confirmed_training_profile",
    },
}


def experimental_visual_profile() -> dict[str, Any]:
    """Devuelve una copia del perfil D007 experimental, nunca una referencia mutable."""
    return deepcopy(_EXPERIMENTAL_VISUAL_PROFILE)
