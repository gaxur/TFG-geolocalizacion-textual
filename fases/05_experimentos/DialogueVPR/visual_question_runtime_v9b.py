"""Builder V9b por ranking: selección adaptativa, sin inferencia ni ranking mutation."""
from __future__ import annotations

from importlib import import_module
import hashlib
from pathlib import Path
from typing import Any, Mapping, Sequence

from research.dialoguevpr_visual_v9b import POLICY_ID, build_prompt_v9b, schema_v9b
from src.tfg_phase0.question_policy import canonical

select_adaptive_v9a = import_module("fases.05_experimentos.DialogueVPR.visual_evidence_v9a").select_adaptive_v9a
from src.tfg_phase0.visual_question_runtime_v8 import sha, validate_ranking


class VisualContextBuilderV9b:
    def __init__(self, *, accepted_by_candidate: Mapping[str, Mapping[str, Any]], cache_root: Path, f3_features: Mapping[str, Sequence[Mapping[str, Any]]], preferred_candidates: int = 4, minimum_candidates: int = 2):
        self.accepted = accepted_by_candidate; self.cache_root = cache_root; self.f3_features = f3_features; self.preferred = preferred_candidates; self.minimum = minimum_candidates

    def __call__(self, *, original_description: str, literal_history: Sequence[Mapping[str, Any]], ranking: Mapping[str, Any], stage: str, remaining_questions: int) -> Mapping[str, Any]:
        validate_ranking(ranking)
        if stage not in {"E0", "E1", "E2"} or remaining_questions not in {1, 2, 3}: raise ValueError("ronda/presupuesto V9b incompatible")
        selection = select_adaptive_v9a(ranking=ranking, accepted_by_candidate=self.accepted, cache_root=self.cache_root, preferred=self.preferred, minimum=self.minimum)
        selected = selection["selected"]
        candidate_map, image_map, candidate_images, osm_map, osm_descriptions, candidates, images, cache_assets = {}, {}, {}, {}, {}, [], [], {}
        for index, row in enumerate(selected, 1):
            candidate_alias, image_alias = f"C{index}", f"I{index}"; candidate_map[candidate_alias] = row["candidate_id"]; image_map[image_alias] = row["image_id"]; candidate_images[candidate_alias] = [image_alias]
            families = []
            for feature in self.f3_features.get(row["candidate_id"], ()):
                if feature.get("ambiguous"): continue
                families.append(feature["feature"])
                for source_ref in feature.get("source_refs", ()):
                    alias = next((key for key, value in osm_map.items() if value == source_ref), None) or f"O{len(osm_map)+1}"
                    if alias not in osm_map: osm_map[alias] = source_ref; osm_descriptions[alias] = {"feature": feature["feature"], "candidate_alias": candidate_alias, "visibility_claimed": False}
            candidates.append({"candidate_alias": candidate_alias, "candidate_id": row["candidate_id"], "ranking_position": row["rank"], "image_aliases": [image_alias], "osm_feature_families": sorted(set(families))})
            images.append({"image_alias": image_alias, "image_id": row["image_id"], "sha256": row["image_sha256"], "size_bytes": row["size_bytes"], "sequence_id": row.get("sequence_id"), "geometry_compatibility": row.get("geometry_compatibility"), "evidence_role": row.get("evidence_role"), "limitations": ["proxy_perspective_not_user_perspective", "absence_is_not_evidence_of_absence"]})
            cache_assets[image_alias] = {"image_id": row["image_id"], "logical_path": row["logical_path"], "sha256": row["image_sha256"], "size_bytes": row["size_bytes"]}
        aliases = {"candidates": candidate_map, "images": image_map, "candidate_images": candidate_images, "osm": osm_map, "osm_descriptions": osm_descriptions}
        history = [{"index": row["index"], "question": row["question"]["literal"], "question_sha256": row["question"]["sha256"], "answer_literal": row["answer"]["literal"], "answer_sha256": row["answer"]["sha256"]} for row in literal_history]
        ranking_sha = hashlib.sha256(canonical(ranking)).hexdigest()
        context = {"schema_version": "1.0", "contract_version": "dialoguevpr-visual-question-context-v9b", "context_id": "", "policy_id": POLICY_ID, "query_id": ranking.get("query_id", "freetext-runtime"), "stage": stage, "round_index": int(stage[1:]), "description_original": original_description, "history": history, "question_budget": {"maximum": 3, "used": 3-remaining_questions, "remaining": remaining_questions}, "ranking": {"ranking_sha256": ranking_sha, "candidate_count": 253, "gallery_id": ranking.get("gallery_id"), "ground_truth_used": False, "ranking_modified": False, "full_ranking_stored_separately": True}, "candidates": candidates, "images": images, "selection": {"contract_version": "freetext-v1-visual-panel-selection-v9b", "policy": "adaptive_top10_20_50_one_image_per_candidate_v1", "selected_window": selection["selected_window"], "minimum_met": selection["minimum_met"], "preferred_met": selection["preferred_met"], "ranking_modified": False, "pixels_used_for_selection": False, "additional_images_selected_after_generation": False, "trace": selection["trace"]}, "constraints": {"hard_candidate_exclusion": False, "absence_is_not_evidence_of_absence": True, "proxy_perspective_equals_user_perspective": False, "ground_truth_used": False, "h38_h61_opened": False}}
        context["context_id"] = "dialoguevpr-visual-context-v9b-sha256-" + hashlib.sha256(canonical({key:value for key,value in context.items() if key!="context_id"})).hexdigest()
        if selection["status"] == "INSUFFICIENT_VISUAL_COVERAGE":
            return {"context": context, "aliases": aliases, "schema": schema_v9b(aliases), "prompt": "", "prompt_sha256": hashlib.sha256(b"").hexdigest(), "cache_manifest": {"contract_version": "freetext-v1-visual-cache-manifest-v9b", "assets": cache_assets}, "selection_audit": selection, "pre_model_decision": {"action": "ABSTAIN", "reason": "GROUNDING_UNVERIFIABLE"}}
        prompt = build_prompt_v9b(context, aliases)
        return {"context": context, "aliases": aliases, "schema": schema_v9b(aliases), "prompt": prompt, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "cache_manifest": {"contract_version": "freetext-v1-visual-cache-manifest-v9b", "assets": cache_assets}, "selection_audit": selection, "pre_model_decision": None}


def package_identity(bundle: Mapping[str, Any]) -> dict[str, str]:
    return {name: hashlib.sha256(canonical(document)).hexdigest() for name, document in (("context", bundle["context"]), ("aliases", bundle["aliases"]), ("schema", bundle["schema"]), ("cache_manifest", bundle["cache_manifest"]), ("selection_audit", bundle["selection_audit"]))}
