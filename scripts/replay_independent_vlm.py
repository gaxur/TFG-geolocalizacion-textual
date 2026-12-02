#!/usr/bin/env python3
"""Reproduce solo tareas Qwen3-VL compatibles con un expediente E0 derivado."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from time import monotonic

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tfg_phase0.refinement_pipeline import OptionalStage, RefinementModules, run_refinements
from src.tfg_phase0.selector_e2e import physical_task_id, project_results
from src.tfg_phase0.symmetric_visual_reranking import apply_symmetric_reranking, freeze_symmetric_policy
from src.tfg_phase0.visual_reranking import aggregate_candidate_evidence, parse_verdict_only
from src.tfg_phase0.visual_verifier import SUPPORTED_LOCAL_MODELS

MODEL = "qwen3-vl-8b"
ARM = "calibration_top50"


def replay(handoff, *, archive, source_root, query_id):
    start = monotonic()
    hashes = {}

    def read(name):
        raw = (archive / name).read_bytes()
        hashes[name] = sha256(raw).hexdigest()
        return json.loads(raw)

    policy = read("selected-policy.frozen.json")
    source = read("visual-plan-top50.filtered.json")
    physical = read("8b-physical-plan.json")
    inference = read("qwen3-vl-8b-claims-results.json")
    gate = read("automated-overlap-gate-v1.json")
    if (physical["source_plan_sha256"] != hashes["visual-plan-top50.filtered.json"]
            or physical["source_plan_id"] != source["plan_id"]
            or policy["inputs"]["physical_results_sha256"] != hashes["qwen3-vl-8b-claims-results.json"]
            or policy["inputs"]["overlap_gate_sha256"] != hashes["automated-overlap-gate-v1.json"]
            or gate["policy"]["policy_id"] != policy["overlap_gate"]["policy_id"]
            or inference["task_plan_id"] != physical["physical_plan"]["task_plan_id"]
            or inference["model"] != SUPPORTED_LOCAL_MODELS[MODEL]
            or source["protocol"]["ground_truth_used"] is not False
            or source["protocol"]["reference_coordinates_used"] is not False):
        raise ValueError("El archivo visual diverge del plan y la política conservadora sellados")

    description = handoff["refinement_result"]["original_description"]
    query = next(item for item in source["queries"] if item["query_id"] == query_id)
    text_hash = sha256(description.encode()).hexdigest()
    if query["text"] != description or query["text_sha256"] != text_hash:
        raise ValueError("La consulta archivada pertenece a otra descripción")
    claims = {row["claim_id"]: row for row in query["claims"]}
    # La anotación histórica admite paráfrasis. Reutilizamos solo literales inequívocos.
    literal_claims = {key: claim for key, claim in claims.items()
                      if claim["source_text_sha256"] == text_hash and claim["evidence"]["text"]
                      and description.count(claim["evidence"]["text"]) == 1}
    reserve = set(handoff["refinement_result"]["reserve_top_n"])
    assets = {str(row["image_id"]): row for row in physical["assets"]}
    decisions = defaultdict(list)
    for row in gate["decisions"]:
        if row["query_id"] == query_id:
            decisions[str(row["candidate_image_id"])].append(row["decision"])

    associations, photo_checks = {}, {}
    for association in source["associations"]:
        if association["query_id"] != query_id or association["candidate_id"] not in reserve:
            continue
        image_id = str(association["image_id"])
        if (association["classification"] not in {"camera_inside_candidate", "camera_outside_view_compatible"}
                or not decisions[image_id] or set(decisions[image_id]) != {"retain"}):
            continue
        asset = assets[image_id]
        if image_id not in photo_checks:
            path = (source_root / asset["logical_path"]).resolve()
            if not path.is_relative_to(source_root.resolve()) or not asset["attribution"]:
                raise ValueError("Fotografía sin procedencia verificable")
            try:
                raw = path.read_bytes()
            except FileNotFoundError:
                continue
            if len(raw) != asset["size_bytes"] or sha256(raw).hexdigest() != asset["sha256"]:
                raise ValueError("La fotografía local diverge de su hash archivado")
            with Image.open(BytesIO(raw)) as image:
                image.load()
                if image.format != "JPEG" or list(image.size) != asset["downloaded_resolution"]:
                    raise ValueError("Formato o dimensiones JPEG divergentes")
            photo_checks[image_id] = {
                **asset, "jpeg_decoded": True, "overlap": "retain",
            }
        associations[(association["candidate_id"], image_id)] = association

    records = {row["physical_task_id"]: row for row in inference["records"]}
    archived = physical["physical_plan"]
    tasks = {row["task_id"]: row for row in archived["tasks"]}
    projections, checked = [], {}
    for row in archived["projections"]:
        claim = literal_claims.get(row["claim_id"])
        if (row["query_id"] != query_id or row["arm"] != ARM or row["model_key"] != MODEL
                or (row["candidate_id"], str(row["image_id"])) not in associations or claim is None):
            continue
        task_id = row["physical_task_id"]
        task, record = tasks[task_id], records[task_id]
        image_hash = photo_checks[str(row["image_id"])]["sha256"]
        if (image_hash != task["image_sha256"] or image_hash != record["image_id"] or claim != task["claim"]
                or task_id != physical_task_id(inference["model"], image_hash, claim,
                                               policy_unverifiable=task["policy_unverifiable"])
                or record["atomic_claim_id"] != claim["claim_id"]):
            raise ValueError("El veredicto no corresponde a la identidad física archivada")
        if record["status"] == "valid" and parse_verdict_only(record["raw_output"]) != record["verdict"]:
            raise ValueError("El veredicto archivado difiere de la salida literal del modelo")
        projections.append(row)
        checked[task_id] = record

    verdicts = project_results({"projections": projections}, checked, arm=ARM, model_key=MODEL)
    baseline = handoff["refinement_result"]["last_valid_ranking"]["results"][:50]
    ids = tuple(row["candidate_id"] for row in baseline)
    # Conserva el denominador histórico del conjunto de claims. Los excluidos quedan neutrales.
    aggregate = aggregate_candidate_evidence(list(claims.values()), list(associations.values()), verdicts,
                                             candidate_ids=ids)
    scoring = freeze_symmetric_policy(positive_weight=0.1)
    if (policy["reranking"]["positive_weight"] != scoring["positive_weight"]
            or policy["reranking"]["negative_weight"] != scoring["negative_weight"]
            or policy["reranking"]["normalization"] != scoring["baseline_score_scope"]):
        raise ValueError("La política de replay diverge de original_beta_0.1")
    ranked = apply_symmetric_reranking(baseline, aggregate, scoring)
    ranked_fallback = apply_symmetric_reranking(baseline, {"candidates": []}, scoring)
    if ranked_fallback["full_experimental_order"] != list(ids) or ranked_fallback["baseline_results"] != baseline:
        raise ValueError("La política visual no conserva exactamente el baseline sin evidencia")
    scores = {row["candidate_id"]: row for row in ranked["candidate_decisions"]}
    fallback = None if any(row["visual_modifier"] for row in scores.values()) else "no_effective_visual_signal"
    evidence = {
        "source_artifacts": hashes, "model": inference["model"], "policy": "original_beta_0.1",
        "reuse": "compatible_archived_task_subset", "photographs": photo_checks,
        "associations": list(associations.values()), "physical_verdicts": checked, "aggregate": aggregate,
        "claims": len(claims), "unique_literal_claims": len(literal_claims),
        "verdicts": dict(Counter(row["verdict"] for row in verdicts if row["status"] == "valid")),
        "ocr_claims_replayed": len({row["claim_id"] for row in verdicts
                                    if literal_claims[row["claim_id"]]["requires_ocr"]}),
        "visual_quality_model_run": False, "new_model_inferences": 0,
        "replay_seconds": monotonic() - start,
        "historical_task_seconds": sum(row.get("inference_seconds") or 0 for row in checked.values()),
        "historical_resources": inference["resources"],
        "archived_stage_release_verified": False,
    }
    module = OptionalStage(tuple(ranked["full_experimental_order"]) if fallback is None else ids,
                           scores, evidence, fallback)
    return run_refinements(handoff, RefinementModules(vlm=True), vlm=lambda _handoff, _osm: module)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("handoff", "archive", "source-root", "output"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    parser.add_argument("--query-id", required=True)
    args = parser.parse_args()
    handoff = json.loads(args.handoff.read_bytes())
    result = replay(handoff, archive=args.archive, source_root=args.source_root, query_id=args.query_id)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, default=asdict, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
