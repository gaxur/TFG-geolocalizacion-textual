#!/usr/bin/env python3
"""Contratos y generación offline para la auditoría CT2L-OSM/F3 posterior a exploratory-v5."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
from typing import Any, Mapping


class PostV5AuditError(ValueError):
    pass


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def content_id(prefix: str, document: Mapping[str, Any], excluded: tuple[str, ...]) -> str:
    payload = {key: value for key, value in document.items() if key not in excluded}
    return prefix + hashlib.sha256(canonical_bytes(payload)).hexdigest()


def validate_complementarity_audit(document: Mapping[str, Any]) -> None:
    if document.get("contract_version") != "ct2l-f3-complementarity-audit-v1":
        raise PostV5AuditError("contrato de complementariedad incompatible")
    if document.get("audit_id") != content_id("ct2l-f3-audit-sha256-", document, ("audit_id",)):
        raise PostV5AuditError("audit_id no corresponde al contenido")
    alignment = document.get("snapshot_alignment", {})
    if (
        alignment.get("same_source_bytes") is not False
        or alignment.get("causal_comparison_valid_now") is not False
    ):
        raise PostV5AuditError("la auditoría debe conservar el mismatch F3/F4")
    classes = {row.get("class") for row in document.get("information_classes", [])}
    if classes != {"A", "B", "C", "D", "E"}:
        raise PostV5AuditError("clasificación A-E incompleta")
    if (
        document.get("ground_truth_used") is not False
        or document.get("network_used") is not False
        or document.get("gpu_used") is not False
    ):
        raise PostV5AuditError("auditoría offline contaminada")


def validate_ablation_plan(document: Mapping[str, Any]) -> None:
    if document.get("contract_version") != "aligned-cartographic-ablation-plan-v1":
        raise PostV5AuditError("contrato de ablación incompatible")
    if document.get("plan_id") != content_id("aligned-ablation-plan-sha256-", document, ("plan_id",)):
        raise PostV5AuditError("plan_id no corresponde al contenido")
    variants = [row.get("id") for row in document.get("variants", [])]
    if variants != ["G", "GS", "GSN", "FULL"]:
        raise PostV5AuditError("variantes cartográficas no están fijadas")
    if document.get("status") != "blocked_pending_authorization":
        raise PostV5AuditError("la campaña no debe quedar habilitada")
    if document.get("execution", {}).get("performed") is not False:
        raise PostV5AuditError("el plan no puede declarar ejecución")
    if not all(
        document.get("controls", {}).get(key) is True
        for key in (
            "same_source_bytes",
            "same_candidates",
            "same_footprint",
            "same_renderer",
            "same_checkpoint",
        )
    ):
        raise PostV5AuditError("controles pareados incompletos")


def validate_independent_protocol(document: Mapping[str, Any]) -> None:
    if document.get("contract_version") != "independent-transfer-validation-protocol-v1":
        raise PostV5AuditError("contrato independiente incompatible")
    if document.get("protocol_id") != content_id(
        "independent-transfer-protocol-sha256-", document, ("protocol_id",)
    ):
        raise PostV5AuditError("protocol_id no corresponde al contenido")
    if document.get("status") != "blocked_no_eligible_local_observations":
        raise PostV5AuditError("el protocolo no debe declararse ejecutable")
    if document.get("current_inventory", {}).get("confirmed_eligible_observations") != 0:
        raise PostV5AuditError("se inventaron observaciones independientes")
    if (
        document.get("selection", {}).get("uses_rankings") is not False
        or document.get("selection", {}).get("uses_ground_truth_distance_to_candidates") is not False
    ):
        raise PostV5AuditError("selección independiente contaminada")
    if document.get("evaluation", {}).get("references_loaded_after_rankings_frozen") is not True:
        raise PostV5AuditError("falta separación de GT")
    if document.get("final_test", {}).get("opened") is not False:
        raise PostV5AuditError("el test sellado no puede abrirse")


def validate_alternative_matrix(document: Mapping[str, Any]) -> None:
    if document.get("contract_version") != "post-v5-alternative-matrix-v1":
        raise PostV5AuditError("matriz de alternativas incompatible")
    ids = [row.get("id") for row in document.get("alternatives", [])]
    if ids != ["A", "B", "C", "D", "E"]:
        raise PostV5AuditError("alternativas A-E incompletas")
    selected = [row["id"] for row in document["alternatives"] if row.get("selected")]
    if selected != ["B"]:
        raise PostV5AuditError("debe existir una única prioridad B")


ROOT = Path(__file__).resolve().parents[4]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, document):
    path.write_text(
        json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output-root", type=Path, required=True)
    a = p.parse_args()
    root = a.output_root
    root.mkdir(parents=True, exist_ok=True)
    f3 = (
        ROOT
        / "data/processed/osm/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141/f3-madrid-pilot-associations-sha256-5f4af89b9349de792d3a60752a15f227d49b96cdb688a671504e4cf30bf68453/provenance.json"
    )
    f4 = ROOT / "config/madrid_f4_osm_source_provenance.json"
    v5 = ROOT / "results/generated/mapillary/h26-h37-exploratory-v5/manifest.json"
    return generate(root, f3, f4, v5)


def generate(root, f3, f4, v5):
    audit = {
        "schema_version": "1.0",
        "contract_version": "ct2l-f3-complementarity-audit-v1",
        "audit_id": "",
        "ground_truth_used": False,
        "network_used": False,
        "gpu_used": False,
        "inputs": {
            "f3_provenance_sha256": digest(f3),
            "f4_source_provenance_sha256": digest(f4),
            "v5_manifest_sha256": digest(v5),
        },
        "ct2l_raster": {
            "source": "Geofabrik Madrid PBF",
            "source_sha256": "9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8",
            "data_timestamp_utc": "2026-10-14T20:21:12Z",
            "style": "OpenStreetMap Carto v5.9.0",
            "style_commit": "491bd4a4675a94f3950ff45843d0c4696d8ae420",
            "renderer": "Mapnik 3.1.0",
            "zoom": 18,
            "orientation": "north_up",
            "native_crop_px": 256,
            "published_px": 512,
            "model_input_px": 336,
            "projected_width_m": 152.87405657035252,
            "profile_status": "experimental_unconfirmed",
            "labels": "style_selected_and_collision_limited",
            "candidate_cell_drawn": False,
        },
        "f3": {
            "source": "Overpass OSM XML F2",
            "source_sha256": "f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141",
            "acquired_at_utc": "2026-10-06T08:52:43.930134Z",
            "crs": "EPSG:25830",
            "objects": 29777,
            "associations_50m": 23808,
            "relation_context": "one_hop_not_expanded",
            "association_predicate": "osm_geometry_intersects_candidate_cell",
            "distance": "candidate_center_to_full_osm_geometry",
            "serialized_complete_geometry": False,
        },
        "snapshot_alignment": {
            "same_source_bytes": False,
            "same_provider": False,
            "same_timestamp": False,
            "same_scope": False,
            "same_relation_closure": False,
            "causal_comparison_valid_now": False,
            "interpretation": "differences may reflect date, provider, closure and rendering policy in addition to representation",
        },
        "information_classes": [
            {
                "class": "A",
                "label": "raster_and_f3",
                "examples": [
                    "road_layout",
                    "building_footprints",
                    "selected_poi_categories",
                    "some_names",
                    "approximate_object_distribution",
                ],
                "causal_model_use_proven": False,
            },
            {
                "class": "B",
                "label": "f3_explicit_not_raster_explicit",
                "examples": [
                    "osm_identity",
                    "full_tags",
                    "exact_cell_predicates",
                    "center_distance_m",
                    "member_roles",
                    "object_frequency_across_cells",
                ],
            },
            {
                "class": "C",
                "label": "raster_hard_at_scale",
                "examples": [
                    "small_names",
                    "dense_poi_icons",
                    "minor_passages",
                    "entrances",
                    "edge_labels",
                    "collision_suppressed_names",
                ],
            },
            {
                "class": "D",
                "label": "street_visual_only",
                "examples": [
                    "facade_material",
                    "real_color",
                    "physical_signage",
                    "viewpoint",
                    "occlusion",
                    "temporary_objects",
                ],
            },
            {
                "class": "E",
                "label": "absent_or_not_determinable",
                "examples": [
                    "model_attention",
                    "exact_observer_orientation",
                    "visibility_without_photo",
                    "missing_osm_facts",
                    "continuous_observer_position",
                ],
            },
        ],
        "dominant_limitations": [
            "external_validity_after_repeated_h26_h37_use",
            "f3_f4_snapshot_mismatch",
            "uncertain_training_raster_profile",
            "visual_evidence_not_candidate_discriminative",
        ],
    }
    audit["audit_id"] = content_id("ct2l-f3-audit-sha256-", audit, ("audit_id",))
    validate_complementarity_audit(audit)
    ablation = {
        "schema_version": "1.0",
        "contract_version": "aligned-cartographic-ablation-plan-v1",
        "plan_id": "",
        "status": "blocked_pending_authorization",
        "priority": "secondary_mechanism_study",
        "hypothesis": "source_aligned_structured_and_raster_inputs_can_isolate_rank_sensitivity_to_geometry_symbols_and_names",
        "source_policy": {
            "preferred": "derive_local_buffered_canonical_source_from_existing_frozen_f4_pbf",
            "new_network_acquisition": False,
            "same_bytes_for_new_f3_and_all_rasters": True,
        },
        "scope": {
            "gallery": "madrid-50m",
            "candidates": 253,
            "variants": 4,
            "png_count": 1012,
            "queries": "future_independent_transfer_set_preferred; h26_h37_diagnostic_only",
        },
        "variants": [
            {"id": "G", "content": "geometry_only", "labels": False, "symbols": False},
            {"id": "GS", "content": "geometry_plus_symbols", "labels": False, "symbols": True},
            {"id": "GSN", "content": "geometry_symbols_names", "labels": True, "symbols": True},
            {"id": "FULL", "content": "complete_frozen_style", "labels": True, "symbols": True},
        ],
        "controls": {
            "same_source_bytes": True,
            "same_candidates": True,
            "same_footprint": True,
            "same_renderer": True,
            "same_checkpoint": True,
            "same_palette_between_nested_shared_layers": True,
            "placed_label_and_symbol_inventory_required": True,
        },
        "risks": [
            "all_variants_out_of_training_distribution",
            "label_collision_changes_are_nonlocal",
            "geometry_colors_already_encode_categories",
            "model_attention_not_identifiable",
            "frozen_pbf_must_be_located_and_integrity_verified_before_execution",
        ],
        "budget": {
            "estimated_png_bytes": 209000000,
            "estimated_render_minutes": 24,
            "embedding_matrices_bytes": 3108864,
            "estimated_gpu_embedding_seconds": 66,
            "temporary_postgresql_tmpfs_bytes": 12000000000,
            "pilot_first": "one_predeclared_candidate_per_spatial_stratum_before_full_gallery",
        },
        "success": {
            "mechanism": "paired_rank_changes_repeat_across_multiple independent queries and are attributable to logged placed layers",
            "geographic": "at_least_one_primary_georecall_gain_without_any_primary_georecall_loss_and_without_large_individual_degradation",
            "not_sufficient": "mean_distance_reduction_only",
        },
        "stop": [
            "source_alignment_cannot_be_guaranteed",
            "pilot_variants_change_shared_geometry_or_unlogged_layers",
            "no_material_rank_change",
            "effects_depend_on_one_query",
        ],
        "authorization_required": [
            "new_controlled_render_campaign",
            "new_embedding_computation_with_gpu",
            "temporary_disk_and_tmpfs_budget",
        ],
        "execution": {
            "performed": False,
            "renders": 0,
            "embeddings": 0,
            "gpu_seconds": 0,
            "network_calls": 0,
        },
    }
    ablation["plan_id"] = content_id("aligned-ablation-plan-sha256-", ablation, ("plan_id",))
    validate_ablation_plan(ablation)
    protocol = {
        "schema_version": "1.0",
        "contract_version": "independent-transfer-validation-protocol-v1",
        "protocol_id": "",
        "status": "blocked_no_eligible_local_observations",
        "priority": "primary",
        "objective": "one_shot_transfer_check_of_frozen_ct2l_atlas_and_post_v5_hypotheses_without_policy_tuning",
        "current_inventory": {
            "confirmed_eligible_observations": 0,
            "cached_pixels_not_sufficient": True,
            "reasons": [
                "no_new_human_descriptions",
                "no_approved_independent_gt",
                "heldout_exclusion_cannot_be_proven_without_safe_ledger",
                "all_h01_h37_queries_already_used",
            ],
        },
        "sample": {
            "proposed_queries": 20,
            "role": "independent_transfer_validation_not_tuning",
            "identifiers": "I01-I20",
            "spatial_blocks": "at_least_10",
            "maximum_per_block": 2,
            "minimum_reference_separation_m": 75,
            "target_environment_diversity": True,
        },
        "selection": {
            "metadata_only": True,
            "uses_rankings": False,
            "uses_ground_truth_distance_to_candidates": False,
            "uses_vlm_outputs": False,
            "uses_osm_match_strength": False,
            "uses_expected_policy_success": False,
            "requires_blind_exclusion_ledger": True,
            "ledger_output": "eligible_or_rejected_plus_nonrevealing_reason_and_hash_only",
        },
        "inclusion": [
            "new_image_and_sequence_identifiers",
            "camera_coordinate_with_uncertainty_recorded",
            "human_spanish_description_from_visible_reference_only",
            "inside_fixed_catalog_scope",
            "reference_verification_role_disjointness",
            "license_and_provenance_complete",
        ],
        "exclusion": [
            "exact_or_perceptual_duplicate",
            "same_sequence_as_known_or_reserved_reference",
            "human_scene_overlap",
            "description_after_viewing_rankings",
            "unknown_provenance",
            "reference_reused_for_candidate_verification",
        ],
        "annotation": {
            "minimum_reviewers": 2,
            "blind_to_rankings": True,
            "blind_to_model_outputs": True,
            "description_frozen_before_retrieval": True,
            "claims_optional_for_primary_ct2l_osm_transfer": True,
        },
        "freeze_order": [
            "freeze_selection_and_roles",
            "acquire_authorized_exact_ids",
            "hash_and_review_overlap",
            "freeze_human_descriptions",
            "freeze_policies_and_candidate_budget",
            "run_rankings_without_references",
            "freeze_rankings",
            "load_references_once",
            "evaluate",
        ],
        "policies": {
            "primary": ["ct2l", "atlas_v3"],
            "diagnostic_only": ["structured_osm_v4", "reliable_v5"],
            "no_recalibration_on_I01_I20": True,
        },
        "evaluation": {
            "references_loaded_after_rankings_frozen": True,
            "primary_metrics": [
                "georecall_1_5_10_50m",
                "georecall_1_5_10_100m",
                "mean_top1_distance_m",
                "median_top1_distance_m",
                "individual_degradations",
                "top100_coverage",
            ],
            "sensitivity_m": [25, 50, 75, 100],
            "report_per_query": True,
            "maximum_degradation_required": True,
            "no_composite_score": True,
        },
        "success": {
            "minimum": "gain_repeats_in_at_least_3_queries_and_is_not_driven_by_one_case",
            "safety": "no_loss_in_any_primary_georecall_metric_and_no_material_individual_regression",
            "interpretation": "exploratory_transfer_evidence_not_final_generalization",
        },
        "stop": [
            "fewer_than_12_eligible_queries_after_blind_exclusions",
            "gain_depends_on_one_query",
            "material_regression",
            "top100_coverage_is_dominant_failure",
            "reference_uncertainty_prevents_50m_interpretation",
        ],
        "final_test": {
            "name": "H38-H61",
            "opened": False,
            "used_for_design": False,
            "used_for_selection": False,
            "opening_not_authorized_by_this_protocol": True,
        },
        "authorization_required": [
            "new_data_acquisition_or_new_human_collection",
            "safe_exclusion_ledger_generation_by_trusted_boundary",
            "human_annotation_and_overlap_review",
            "later_gpu_ranking_execution_if_dataset_freezes",
        ],
    }
    protocol["protocol_id"] = content_id("independent-transfer-protocol-sha256-", protocol, ("protocol_id",))
    validate_independent_protocol(protocol)
    alternatives = {
        "schema_version": "1.0",
        "contract_version": "post-v5-alternative-matrix-v1",
        "dominant_uncertainty": "external_validity_then_mechanism_attribution",
        "alternatives": [
            {
                "id": "A",
                "name": "aligned_cartographic_ablation",
                "selected": False,
                "new_information": "representation_mechanism",
                "cost": "medium",
                "overfit_risk": "high_if_h26_h37_geographic",
                "gpu": True,
                "network": False,
                "reuse": "high",
                "stop": "no_material_paired_rank_change",
            },
            {
                "id": "B",
                "name": "new_independent_transfer_set",
                "selected": True,
                "new_information": "generalization_and_new_failure_cases",
                "cost": "medium",
                "overfit_risk": "lowest_if_one_shot",
                "gpu": "later_small",
                "network": "likely_for_acquisition",
                "reuse": "catalog_models_policies",
                "stop": "gain_not_repeated_or_material_regression",
            },
            {
                "id": "C",
                "name": "better_image_candidate_association",
                "selected": False,
                "new_information": "visibility_correspondence",
                "cost": "medium_high",
                "overfit_risk": "medium_high",
                "gpu": True,
                "network": "likely",
                "reuse": "medium",
                "stop": "association_improves_without_geographic_gain",
            },
            {
                "id": "D",
                "name": "hybrid_ct2l_osm_retrieval",
                "selected": False,
                "new_information": "candidate_union_complementarity",
                "cost": "high",
                "overfit_risk": "very_high_now",
                "gpu": "ct2l_only",
                "network": False,
                "reuse": "high",
                "stop": "no_equal_budget_coverage_gain",
            },
            {
                "id": "E",
                "name": "new_visual_evidence_strategy",
                "selected": False,
                "new_information": "new_pixels_and_visibility",
                "cost": "highest",
                "overfit_risk": "high",
                "gpu": True,
                "network": True,
                "reuse": "medium",
                "stop": "low_target_visibility_or_no_safe_promotions",
            },
        ],
        "selection_reason": "only_B_directly_resolves_external_validity; current_local_inventory_has_zero confirmed eligible observations so execution requires authorization",
    }
    validate_alternative_matrix(alternatives)
    for name, doc in (
        ("complementarity-audit.json", audit),
        ("aligned-ablation-plan.json", ablation),
        ("independent-transfer-protocol.json", protocol),
        ("alternative-matrix.json", alternatives),
    ):
        write(root / name, doc)
    names = (
        "complementarity-audit.json",
        "aligned-ablation-plan.json",
        "independent-transfer-protocol.json",
        "alternative-matrix.json",
    )
    manifest = {
        "schema_version": "1.0",
        "contract_version": "post-v5-complementarity-diagnostic-manifest-v1",
        "status": "completed_audit_experiments_blocked",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "artifacts": {
            name: {
                "logical_path": str(root / name),
                "sha256": digest(root / name),
                "size_bytes": (root / name).stat().st_size,
            }
            for name in names
        },
        "frozen_inputs": {
            "baseline_sha256": "f4afafec2e1820da0d6bb3ba4cb695de9be86802252eeeda4f2cf433f9f771c9",
            "atlas_policy_sha256": "0406c379d639529ffb10f7afc2ce42bb9861a1cc20a3f0248bd360725edc9d29",
            "v2_manifest_sha256": "792af3616b6ad91ec6455c888b8b3bddfa75d0dd4771c1960c9f699a878c06b1",
            "v3_manifest_sha256": "a0d912f20dcdbab8100c7e59fdafaf40cb056118d8791924e894644f1337d6f7",
            "v4_manifest_sha256": "bf92f07e42ffe8d96ad99f8a412224053c17922faed0aa3e66cbf8e217b75d0a",
            "v5_manifest_sha256": digest(v5),
            "modified": False,
        },
        "execution": {
            "gpu_used": False,
            "network_used": False,
            "downloads": 0,
            "renders": 0,
            "embeddings": 0,
            "new_inferences": 0,
            "heldout_opened": False,
        },
        "decision": {
            "priority": "B_new_independent_transfer_set",
            "currently_executable": False,
            "confirmed_eligible_local_observations": 0,
            "secondary": "A_aligned_cartographic_ablation",
            "keep_atlas_v3": True,
            "no_hybrid_retriever_now": True,
            "no_new_vlm_campaign_now": True,
        },
    }
    write(root / "manifest.json", manifest)
    print(
        json.dumps(
            {
                "status": manifest["status"],
                "priority": manifest["decision"]["priority"],
                "audit_id": audit["audit_id"],
                "protocol_id": protocol["protocol_id"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
