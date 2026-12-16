"""Adaptación offline de la reserva OSM al verificador visual existente."""
from collections import defaultdict
from collections.abc import Mapping
from copy import deepcopy
from hashlib import sha256
from math import isfinite
import re

from .dialogue_visual_candidate_policy import require_distinctive_support
from .mapillary_visual_pilot import reject_ground_truth
from .selector_e2e import build_physical_plan, project_results
from .visual_quality_gate import accepted_associations
from .visual_verifier import SUPPORTED_LOCAL_MODELS
from .structured_osm_reranking import normalize_text
from .visual_reranking import (
    VERDICTS, aggregate_candidate_evidence, canonical_bytes, grounded_verdict_prompt, plan_multiview_associations,
    parse_verdict_only, qualify_visual_verdict, visual_binding_facets, visual_binding_probe,
)

VISUAL_ARM = "dialogue-top50"
VISUAL_MODEL = "qwen3-vl-8b"


def _reviewed_claims(refinement, reviewed):
    observations = (refinement.original_description, *refinement.human_answers)
    claims = {}
    ids = set()
    for row in reviewed:
        claim, turn = row["claim"], row["source_turn"]
        if type(turn) is not int or not 0 <= turn < len(observations) or not row["review_ref"]:
            raise ValueError("La afirmación visual requiere procedencia y un turno humano")
        text = observations[turn]
        span = claim["evidence"]["span"]
        start, end = span["start"], span["end"]
        if (not 0 <= start < end <= len(text) or text[start:end] != claim["evidence"]["text"]
                or claim["source_text_sha256"] != sha256(text.encode()).hexdigest()
                or claim["claim_id"] in ids):
            raise ValueError("La afirmación visual no coincide con el literal revisado")
        ids.add(claim["claim_id"])
        key = canonical_bytes((claim["kind"], claim["value"], claim["requires_ocr"], claim["requires_orientation"]))
        if key not in claims or row.get("already_scored_by_osm", False):
            claims[key] = row
    return tuple(claims.values())


def qualified_views(query_id, associations, quality_result, overlap_result, *, overlap_asset_sha256):
    """Read the existing quality and overlap receipts without running their producers."""
    for document in (associations, quality_result, overlap_result):
        reject_ground_truth(document)
    if any(row.get("query_id") != query_id for row in associations):
        raise ValueError("Los recibos visuales deben corresponder al ámbito del plan")
    historical = overlap_result.get("contract_version") == "automated-conservative-overlap-gate-report-v1"
    if historical and overlap_result["policy"]["policy_id"] == "automated-conservative-overlap-gate-v1":
        rows, id_key = overlap_result["decisions"], "candidate_image_id"
        plan_ref = sha256(canonical_bytes(overlap_result)).hexdigest()
    elif overlap_result.get("overlap_gate", {}).get("kind") == "automated_conservative_overlap_gate_v1":
        rows, id_key = overlap_result["overlap_gate"]["decisions"], "image_id"
        plan_ref = overlap_result["plan_id"]
    else:
        raise ValueError("Recibo de solapamiento incompatible")
    overlap = defaultdict(list)
    for row in rows:
        if row["query_id"] == query_id:
            overlap[str(row[id_key])].append(row)
    qualified = defaultdict(list)
    for row in accepted_associations(quality_result, associations):
        decisions = overlap.get(str(row["image_id"]), ())
        # El informe histórico contiene una decisión por par, nunca basta un solo retain.
        if (not decisions or any(decision["decision"] != "retain" for decision in decisions)
                or overlap_asset_sha256.get(str(row["image_id"])) != row["image_sha256"]):
            continue
        qualified[row["candidate_id"]].append({**row, "image_id": str(row["image_id"]),
            "sha256": row["image_sha256"], "overlap_decision": "retain",
            "overlap_plan_id": plan_ref, "overlap_evidence": list(decisions)})
    return {cid: tuple(photos) for cid, photos in qualified.items()}


def visual_geometry_admissible(photo):
    return (photo["overlap_decision"] == "retain"
            and photo["classification"] in ("camera_inside_candidate", "camera_outside_view_compatible"))


def prepare_visual_refinement(handoff, reviewed_claims, *, views_per_candidate=3,
                              ground_compound_claims=False):
    """Planifica tareas de una foto, sobre vistas que ya aprobaron los gates."""
    reject_ground_truth(reviewed_claims)
    reject_ground_truth(handoff.mapillary_evidence_by_candidate)
    model = SUPPORTED_LOCAL_MODELS[VISUAL_MODEL]
    order, _ = handoff.project_final_order()
    if len(order) != 50 or type(views_per_candidate) is not int or views_per_candidate not in (2, 3, 4):
        raise ValueError("El plan visual requiere Top-50 y un límite de dos a cuatro vistas")
    refinement = handoff.osm_verification.refinement_result
    candidates = {row["candidate_id"]: row for row in refinement.last_valid_ranking["results"]}
    if handoff.mapillary_evidence_by_candidate.keys() - set(order):
        raise ValueError("Fotografías ajenas a la reserva")
    reviewed = _reviewed_claims(refinement, reviewed_claims)
    scored_osm_ids = {
        item.claim_id for candidate in handoff.osm_candidate_scores
        if candidate.osm_adjustment and not handoff.osm_fallback_reason
        for item in candidate.contributions if item.normalized_value
    }
    scored_claims = {
        item.claim.claim_id: item.claim for candidate in handoff.osm_verification.candidates
        for item in candidate.evidence if item.claim.claim_id in scored_osm_ids
    }
    scored_literals = {normalize_text(claim.text) for claim in scored_claims.values()}
    observations = (refinement.original_description, *refinement.human_answers)
    claims, suppressed = [], []
    for row in reviewed:
        claim = row["claim"]
        turn = row["source_turn"]
        span = claim["evidence"]["span"]
        offset = sum(len(observation) + 1 for observation in observations[:turn])
        covered_presence = claim["kind"] == "object_presence" and any(
            osm.source_turn == turn and osm.source_span is not None
            and osm.source_span[0] <= offset + span["start"] < offset + span["end"] <= osm.source_span[1]
            for osm in scored_claims.values()
        )
        if (row.get("already_scored_by_osm", False) or covered_presence
                or normalize_text(claim["evidence"]["text"]) in scored_literals):
            suppressed.append(claim["claim_id"])
        else:
            claims.append(claim)
    query_id = (handoff.dialogue_provenance or {}).get("session_id")
    if not query_id:
        raise ValueError("Falta la identidad de la sesión para el plan visual")
    associations, assets = [], {}
    for candidate_id in order:
        photos, seen = {}, set()
        for row in handoff.mapillary_evidence_by_candidate.get(candidate_id, ()):
            if row["quality_decision"] != "ACCEPT" or not visual_geometry_admissible(row):
                continue
            image_id, digest = row["image_id"], row["sha256"]
            if image_id in photos or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("Identidad fotográfica inválida o duplicada")
            if image_id in assets and assets[image_id]["sha256"] != digest:
                raise ValueError("Una imagen tiene variantes de contenido incompatibles con este plan")
            if digest in seen:
                continue
            seen.add(digest)
            photos[image_id] = row
        selected = plan_multiview_associations(
            [candidates[candidate_id]], list(photos.values()), max_images_per_candidate=views_per_candidate,
        )
        for association in selected["associations"]:
            image_id = association["image_id"]
            photo = photos[image_id]
            assets[image_id] = dict(photo)
            associations.append({**association, "query_id": query_id,
                                 "orientation_comparable": photo.get("orientation_comparable") is True,
                                 "photo_provenance": dict(photo)})
    prompt_options = {"verification_prompt": grounded_verdict_prompt} if ground_compound_claims else {}
    physical = build_physical_plan({VISUAL_ARM: {"associations": associations}}, assets,
                                   {query_id: claims}, {VISUAL_MODEL: model}, **prompt_options)
    return {"contract_version": "dialogue_visual_plan/v1", "osm_order": order, "reviewed_claims": reviewed,
            "claims": claims, "osm_duplicate_claim_ids": suppressed, "associations": associations, "assets": assets, "physical": physical,
            "model": deepcopy(model), "session_id": query_id,
            "input_sha256": sha256(canonical_bytes(refinement.last_valid_ranking)).hexdigest()}


def visual_pilot_budget(plan):
    tasks = plan["physical"]["tasks"]
    assets = plan["assets"]
    sizes = [row.get("size_bytes") for row in assets.values()]
    return {
        "candidate_count": len(plan["osm_order"]),
        "views": len(plan["associations"]),
        "unique_photos": len(assets),
        "known_photo_bytes": sum(size for size in sizes if type(size) is int and size >= 0),
        "photos_without_size": sum(type(size) is not int or size < 0 for size in sizes),
        "logical_jobs": len(plan["physical"]["projections"]),
        "physical_tasks": len(tasks),
        "maximum_new_inferences": sum(not row["policy_unverifiable"] for row in tasks),
    }


def resolve_visual_task_asset(plan, task, resolver, *, maximum_bytes):
    """Entrega a un worker futuro únicamente los bytes identificados por el plan."""
    photo = plan["assets"][task["image_id"]]
    asset = resolver.resolve(photo, mode="offline", maximum_bytes=maximum_bytes)
    if asset is None or asset.image_id != task["image_id"] or asset.image_sha256 != task["image_sha256"]:
        raise ValueError("La fotografía verificada no coincide con la tarea física")
    return asset


def visual_task_batches(plan, *, batch_size=1):
    if type(batch_size) is not int or not 1 <= batch_size <= 4:
        raise ValueError("Tamaño de lote visual fuera de rango")
    tasks = plan["physical"]["tasks"]
    for start in range(0, len(tasks), batch_size):
        yield tuple(tasks[start:start + batch_size])


def _qualify_automatic_binding(task, result, probe):
    claim = task["claim"]
    if not visual_binding_facets(claim):
        return dict(result)
    if probe is not None:
        expected = visual_binding_probe(claim)
        if (probe["claim_id"] != expected["claim_id"] or probe["image_sha256"] != task["image_sha256"]
                or any(result.get(key) != probe.get(key) for key in ("candidate_id", "sequence_id"))
                or probe["status"] != "valid" or parse_verdict_only(probe["raw_output"]) != probe["verdict"]):
            raise ValueError("El cotejo automático pertenece a otra afirmación o vista")
        result = {**result, "binding_probe": probe}
    if result["verdict"] == "unverifiable":
        return dict(result)
    if result["status"] == "valid" and probe is not None and probe["verdict"] == result["verdict"]:
        return result
    return {**result, "native_verdict": result["verdict"], "verdict": "unverifiable",
            "qualification_reason": "binding_probe_missing" if probe is None else "binding_probe_disagreement"}


def combine_visual_refinement(handoff, plan, physical_results, *, beta_visual, minimum_valid_verdicts=1,
                              require_distinctive_evidence=False, grounding_reviews=None, binding_results=None):
    """Agrega veredictos comprobados y conserva cuatro rankings y puntuaciones separadas."""
    if (type(beta_visual) not in (float, int) or not isfinite(beta_visual) or not 0 <= beta_visual <= 1
            or type(minimum_valid_verdicts) is not int or minimum_valid_verdicts < 1):
        raise ValueError("Configuración visual fuera de rango")
    order, _ = handoff.project_final_order()
    refinement = handoff.osm_verification.refinement_result
    if (plan["model"] != SUPPORTED_LOCAL_MODELS[VISUAL_MODEL]
            or tuple(plan["osm_order"]) != order or plan["session_id"] != handoff.dialogue_provenance["session_id"]
            or plan["input_sha256"] != sha256(canonical_bytes(refinement.last_valid_ranking)).hexdigest()):
        raise ValueError("El plan visual pertenece a otro handoff")
    tasks = {row["task_id"]: row for row in plan["physical"]["tasks"]}
    if len(order) != 50 or set(physical_results) != tasks.keys():
        raise ValueError("El resultado visual debe cubrir el expediente físico del Top-50")
    grounding_reviews = grounding_reviews or {}
    if (grounding_reviews.keys() - tasks.keys() or binding_results is not None
            and (grounding_reviews or binding_results.keys() - tasks.keys())):
        raise ValueError("El cotejo visual pertenece a otra tarea")
    qualified_results = {}
    for task_id, result in physical_results.items():
        task = tasks[task_id]
        if (result["physical_task_id"] != task_id or result["image_id"] != task["image_sha256"]
                or result["atomic_claim_id"] != task["claim"]["claim_id"] or result["verdict"] not in VERDICTS
                or (task["policy_unverifiable"]
                    and (result["verdict"] != "unverifiable" or result["status"] == "valid"))):
            raise ValueError("Veredicto visual fuera de contrato")
        if binding_results is not None:
            qualified_results[task_id] = _qualify_automatic_binding(task, result, binding_results.get(task_id))
            continue
        # Un dictamen ligado puede confirmar el signo o retirar el apoyo del worker.
        review = grounding_reviews.get(task_id)
        if (not isinstance(review, Mapping) or not str(review.get("observation") or "").strip() or
                review.get("verdict") not in VERDICTS or review.get("claim_id") != result["atomic_claim_id"] or
                review.get("image_sha256") != result["image_id"] or
                review.get("result_sha256") != sha256(canonical_bytes(result)).hexdigest()):
            review = None
        if review and result["verdict"] != "unverifiable" and review["verdict"] != result["verdict"]:
            qualified_results[task_id] = {**result, "native_verdict": result["verdict"], "verdict": "unverifiable",
                                          "qualification_reason": "independent_visual_disagreement"}
        else:
            qualified_results[task_id] = qualify_visual_verdict(task["claim"], result, grounding_review=review)
    physical_results = qualified_results
    projected = project_results(plan["physical"], physical_results, arm=VISUAL_ARM, model_key=VISUAL_MODEL)
    aggregate = aggregate_candidate_evidence(plan["claims"], plan["associations"], projected, candidate_ids=order,
                                             corroborate_bindings=binding_results is not None)
    if require_distinctive_evidence:
        scoring_evidence, generic_support_suppressed = require_distinctive_support(aggregate, plan["claims"])
    else:
        scoring_evidence, generic_support_suppressed = aggregate, []
    baseline = {row.candidate_id: row for row in handoff.osm_candidate_scores}
    if baseline.keys() != set(order):
        raise ValueError("Puntuaciones OSM incompletas")
    scores = {}
    for row in scoring_evidence["candidates"]:
        candidate_id = row["candidate_id"]
        osm = baseline[candidate_id]
        base = osm.ct2l_normalized if handoff.osm_fallback_reason else osm.combined_score
        if base is None or not isfinite(base):
            raise ValueError("Falta una puntuación de entrada verificable")
        adjustment = beta_visual * row["positive_evidence"] if row["valid_verdicts"] >= minimum_valid_verdicts else 0.0
        scores[candidate_id] = {"cosine_similarity": osm.dialogue_score, "osm_score": osm.osm_score,
                                "osm_input_score": base, "visual_score": row["positive_evidence"],
                                "visual_coverage": row["coverage_status"], "visual_adjustment": adjustment,
                                "combined_score": base + adjustment}
    fallback = len({row["visual_adjustment"] for row in scores.values()}) == 1
    candidate_order = None if fallback else tuple(sorted(order, key=lambda cid: -scores[cid]["combined_score"]))
    final, visible = handoff.project_final_order(candidate_order)
    return {"contract_version": "dialogue_visual_refinement/v1",
            "ct2l_ranking": refinement.original_ct2l_ranking, "dialogue_ranking": refinement.last_valid_ranking,
            "osm_order": order, "vlm_order": final, "visible": visible, "scores": scores,
            "aggregate": aggregate, "visual_results": projected, "physical_results": physical_results,
            **({"generic_support_suppressed": generic_support_suppressed} if require_distinctive_evidence else {}),
            "visual_plan": plan, "dialogue_provenance": handoff.dialogue_provenance,
            "cartographic_provenance": handoff.cartographic_provenance,
            "fallback": "no_discriminating_visual_adjustment" if fallback else None}
