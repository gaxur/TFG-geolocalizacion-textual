"""Preparación runtime V8 por ronda, sin activar modelos ni modificar rankings."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Mapping, Sequence

from research.dialoguevpr_visual_contract_v6 import schema_v6
from research.dialoguevpr_visual_grounding_v8 import POLICY_ID, POLICY_VERSION, PROMPT_VERSION, build_prompt_v8
from src.tfg_phase0.question_policy import canonical


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def atomic_json(path: Path, document: Mapping[str, Any]) -> None:
    payload = canonical(document) + b"\n"
    if path.exists():
        if path.read_bytes() != payload:
            raise ValueError(f"artefacto visual existente divergente: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temporary.open("xb") as stream:
        stream.write(payload); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)


def validate_ranking(ranking: Mapping[str, Any]) -> None:
    rows = ranking.get("results", [])
    if len(rows) != 253 or [row.get("rank") for row in rows] != list(range(1, 254)) or len({row.get("candidate_id") for row in rows}) != 253:
        raise ValueError("ranking visual V8 no exhaustivo")
    if any(not isinstance(row.get("cosine_similarity"), (int, float)) for row in rows):
        raise ValueError("scores CT2L ausentes")


class VisualContextBuilderV8:
    def __init__(self, *, evidence_catalogue: Mapping[str, Any], cache_root: Path, f3_features: Mapping[str, Sequence[Mapping[str, Any]]], maximum_candidates: int = 4):
        if evidence_catalogue.get("contract_version") != "dq-dev629-visual-evidence-catalogue-v1" or evidence_catalogue.get("ground_truth_used") is not False:
            raise ValueError("catálogo visual V8 incompatible")
        self.catalogue = evidence_catalogue
        self.cache_root = cache_root
        self.f3_features = f3_features
        self.maximum_candidates = maximum_candidates
        self.by_candidate = {row["candidate_id"]: row for row in evidence_catalogue["records"]}

    def __call__(self, *, original_description: str, literal_history: Sequence[Mapping[str, Any]], ranking: Mapping[str, Any], stage: str, remaining_questions: int) -> Mapping[str, Any]:
        validate_ranking(ranking)
        if stage not in {"E0", "E1", "E2"} or remaining_questions not in {1, 2, 3}:
            raise ValueError("ronda/presupuesto visual V8 incompatible")
        ranking_sha = hashlib.sha256(canonical(ranking)).hexdigest()
        considered, selected, used_images, used_sequences = [], [], set(), set()
        for ranked in ranking["results"]:
            candidate_id = ranked["candidate_id"]
            record = self.by_candidate.get(candidate_id)
            reasons = []
            if record is None:
                reasons.append("no_visual_catalogue_entry")
            else:
                image_path = self.cache_root / record["logical_path"]
                if not image_path.is_file() or image_path.is_symlink() or sha(image_path) != record["image_sha256"]:
                    reasons.append("cache_integrity_failure")
                if record["image_sha256"] in used_images:
                    reasons.append("duplicate_image_bytes")
                if record.get("sequence_id") and record["sequence_id"] in used_sequences:
                    reasons.append("duplicate_sequence")
                if record.get("geometry_status") not in {"camera_inside_candidate", "camera_outside_view_compatible"}:
                    reasons.append("geometry_not_eligible")
            audit = {"rank": ranked["rank"], "candidate_id": candidate_id, "cosine_similarity": ranked["cosine_similarity"], "visual_coverage": record is not None, "selected": False, "reason_codes": reasons or (["panel_capacity_reached"] if len(selected) >= self.maximum_candidates else [])}
            if not reasons and len(selected) < self.maximum_candidates:
                audit["selected"] = True; audit["reason_codes"] = []
                selected.append((ranked, record)); used_images.add(record["image_sha256"])
                if record.get("sequence_id"): used_sequences.add(record["sequence_id"])
            considered.append(audit)
        candidate_map, image_map, candidate_images, osm_map, osm_descriptions = {}, {}, {}, {}, {}
        candidates, images, cache_assets = [], [], {}
        for index, (ranked, record) in enumerate(selected, 1):
            candidate_alias, image_alias = f"C{index}", f"I{index}"
            candidate_map[candidate_alias] = ranked["candidate_id"]; image_map[image_alias] = record["image_id"]; candidate_images[candidate_alias] = [image_alias]
            families = []
            for feature in self.f3_features.get(ranked["candidate_id"], []):
                if feature.get("ambiguous"): continue
                families.append(feature["feature"])
                for source_ref in feature.get("source_refs", []):
                    existing = next((key for key, value in osm_map.items() if value == source_ref), None)
                    if existing is None:
                        existing = f"O{len(osm_map) + 1}"; osm_map[existing] = source_ref; osm_descriptions[existing] = {"feature": feature["feature"], "candidate_alias": candidate_alias, "visibility_claimed": False}
            candidates.append({"candidate_alias": candidate_alias, "candidate_id": ranked["candidate_id"], "ranking_position": ranked["rank"], "image_aliases": [image_alias], "osm_feature_families": sorted(set(families))})
            images.append({"image_alias": image_alias, "image_id": record["image_id"], "sha256": record["image_sha256"], "size_bytes": record["size_bytes"], "sequence_id": record.get("sequence_id"), "association": {"classification": record["geometry_status"], "ambiguity_status": record.get("ambiguity_status", "spatially_unique"), "limitations": ["geometric_compatibility_not_visibility", "proxy_perspective_not_user_perspective"]}, "license": record.get("license"), "attribution": record.get("attribution")})
            cache_assets[image_alias] = {"image_id": record["image_id"], "logical_path": record["logical_path"], "sha256": record["image_sha256"], "size_bytes": record["size_bytes"]}
        aliases = {"candidates": candidate_map, "images": image_map, "candidate_images": candidate_images, "osm": osm_map, "osm_descriptions": osm_descriptions}
        history = [{"index": row["index"], "question": row["question"]["literal"], "question_sha256": row["question"]["sha256"], "answer_literal": row["answer"]["literal"], "answer_sha256": row["answer"]["sha256"]} for row in literal_history]
        coverage = {"ranking_candidates": 253, "catalogue_covered_in_ranking": sum(row["visual_coverage"] for row in considered), "selected": len(selected), "missing_visual_coverage": sum(not row["visual_coverage"] for row in considered), "selected_candidate_ids": [row[0]["candidate_id"] for row in selected]}
        context = {"schema_version": "1.0", "contract_version": "dialoguevpr-visual-question-context-v8", "context_id": "", "policy_id": POLICY_ID, "query_id": ranking.get("query_id", "freetext-runtime"), "stage": stage, "round_index": int(stage[1:]), "description_original": original_description, "description_effective": original_description + " " + " ".join(row["answer_literal"] for row in history), "history": history, "question_budget": {"maximum": 3, "used": 3 - remaining_questions, "remaining": remaining_questions}, "ranking": {"ranking_sha256": ranking_sha, "candidate_count": 253, "gallery_id": ranking.get("gallery_id"), "ground_truth_used": False, "full_ranking_stored_separately": True, "ranking_modified": False}, "candidates": candidates, "images": images, "image_by_alias": {row["image_alias"]: row for row in images}, "osm_evidence": osm_descriptions, "selection": {"contract_version": "freetext-v1-visual-panel-selection-v8", "policy": "current_ranking_order_first_distinct_covered_candidates_v1", "maximum_candidates": self.maximum_candidates, "pixels_used_for_selection": False, "ground_truth_used": False, "ranking_scores_used_for_order_only": True, "ranking_modified": False, "panel_rebuilt_for_stage": stage, "considered": considered, "coverage": coverage}, "provenance": {"evidence_catalogue_sha256": self.catalogue["catalogue_sha256"], "reference_images_used": False, "h38_h61_opened": False, "vlm_outputs_used_for_selection": False}}
        context["context_id"] = "dialoguevpr-visual-context-v8-sha256-" + hashlib.sha256(canonical({key: value for key, value in context.items() if key != "context_id"})).hexdigest()
        schema = schema_v6(aliases); prompt = build_prompt_v8(context, aliases)
        return {"context": context, "aliases": aliases, "schema": schema, "prompt": prompt, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "cache_manifest": {"contract_version": "freetext-v1-visual-cache-manifest-v8", "assets": cache_assets}, "selection_audit": {"stage": stage, "ranking_sha256": ranking_sha, "coverage": coverage, "considered": considered}}


class WorkerV10Invoker:
    def __init__(self, *, runtime_profile: Mapping[str, Any], worker: Path, authorized_images: Path, model_root: Path, package_root: Path):
        self.profile = runtime_profile; self.worker = worker; self.authorized_images = authorized_images; self.model_root = model_root; self.package_root = package_root
        if runtime_profile.get("contract_version") != "freetext-v1-visual-v8-runtime-profile-v1" or runtime_profile.get("enabled_by_default") is not False:
            raise ValueError("perfil runtime V8 incompatible")

    def materialize(self, request: Mapping[str, Any]) -> Path:
        bundle = request["visual_context"]; stage = request["stage"]; root = self.package_root / stage
        if root.exists(): raise ValueError("paquete visual de ronda ya existe")
        root.mkdir(parents=True)
        for name, document in (("context.json", bundle["context"]), ("aliases.json", bundle["aliases"]), ("decision-schema.json", bundle["schema"]), ("cache-manifest.json", bundle["cache_manifest"]), ("selection-audit.json", bundle["selection_audit"])): atomic_json(root / name, document)
        worker_request = {"schema_version": "1.0", "contract_version": "dialoguevpr-qwen3-vl-question-request-v8", "request_id": "", "policy_id": POLICY_ID, "policy_version": POLICY_VERSION, "context_id": bundle["context"]["context_id"], "ranking_sha256": bundle["context"]["ranking"]["ranking_sha256"], "prompt_version": PROMPT_VERSION, "prompt": bundle["prompt"], "prompt_sha256": bundle["prompt_sha256"], "schema": bundle["schema"], "generation": self.profile["generation"], "model": self.profile["model"], "images": [{"image_alias": row["image_alias"], "sha256": row["sha256"], "size_bytes": row["size_bytes"]} for row in bundle["context"]["images"]], "protocol": {"ground_truth_used": False, "references_used": False, "h38_h61_opened": False, "network_used": False, "ct2l_ranking_modified": False, "history_literal": True}}
        worker_request["request_id"] = "freetext-v1-visual-v8-request-sha256-" + hashlib.sha256(canonical({key: value for key, value in worker_request.items() if key != "request_id"})).hexdigest(); atomic_json(root / "request.json", worker_request)
        profile = {**self.profile["worker_profile_template"], "profile_id": f"freetext-v1-visual-v8-{stage}", "request_sha256": sha(root / "request.json"), "context_sha256": sha(root / "context.json"), "aliases_sha256": sha(root / "aliases.json"), "schema_sha256": sha(root / "decision-schema.json"), "cache_manifest_sha256": sha(root / "cache-manifest.json")}; atomic_json(root / "profile.json", profile)
        authorization = {"schema_version": "1.0", "contract_version": "dq-dev629-v8-round-authorization-request-v1", "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False, "profile_sha256": sha(root / "profile.json"), "request_sha256": sha(root / "request.json"), "maximum_calls": 0, "maximum_model_loads": 0, "automatic_retries": 0, "fallback_permitted": False}; atomic_json(root / "authorization.request.json", authorization)
        return root

    def command(self, package: Path, *, execute: bool = False) -> list[str]:
        if execute:
            raise PermissionError("DQ-DEV.6.29 no autoriza execute")
        return [str(self.profile["python_executable"]), str(self.worker), "--profile", str(package / "profile.json"), "--authorization", str(package / "authorization.request.json"), "--root", str(package), "--authorized-images", str(self.authorized_images), "--model-root", str(self.model_root), "--output-root", str(package / "worker-output-must-not-exist"), "--validate-only"]

    def __call__(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        package = self.materialize(request); command = self.command(package)
        process = subprocess.run(command, capture_output=True, text=True, timeout=60)
        if process.returncode != 0 or "VALIDATION_PASS" not in process.stdout or (package / "worker-output-must-not-exist").exists():
            return {"action": "ERROR", "question_origin": "technical_failure", "error": {"error_kind": "infrastructure", "returncode": process.returncode, "stderr": process.stderr[-4096:]}, "telemetry": {"validate_only": True, "model_loads": 0, "physical_inferences": 0}, "lineage": {"package_root": str(package), "command": command}}
        return {"action": "ABSTAIN", "reason": "VALIDATE_ONLY_NO_MODEL_DECISION", "question_origin": "vlm_model_abstention", "raw": None, "telemetry": {"validate_only": True, "model_loads": 0, "physical_inferences": 0, "stdout": process.stdout[-4096:]}, "lineage": {"package_root": str(package), "profile_sha256": sha(package / "profile.json"), "request_sha256": sha(package / "request.json"), "selection_audit_sha256": sha(package / "selection-audit.json")}}
