"""Proyección offline del cierre del MVP al contrato de entrada de OSM."""
from hashlib import sha256
import json

from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.dialogue_continuity import PARTIAL_STOP

from .dialogue_sessions import partial_dialogue_receipt, refinement_result
from .settings import DIALOGUE_RESERVE_SIZE


def project_expanded_refinement(session, stop_code, profile):
    """Proyecta los rankings conjuntos ya admitidos y fija su linaje por región."""
    checkpoints = session["rankings"]
    latest = checkpoints[-1]
    query = latest["query"]
    identity = profile.area["catalog_identity"]
    state = session["text_state"]
    round_index = session["round"]
    turns = [turn for turn in session["turns"] if turn["answer"] is not None]
    continuation = session.get("dialogue_continuation")
    if stop_code == PARTIAL_STOP and (continuation is None or continuation != partial_dialogue_receipt(session)):
        raise ValueError("El cierre parcial requiere los intentos agotados y el último ranking admitido")
    if (session["search_area"]["catalog_identity"] != identity
            or [entry["round"] for entry in checkpoints] != list(range(round_index + 1))
            or len(turns) != round_index or query["status"] != "READY_FOR_CT2L"
            or query["state_sha256"] != blocks.digest(state)
            or state["original"]["literal"] != session["description"]):
        raise ValueError("El cierre no corresponde a la sesión y al catálogo")
    rankings = []
    for entry in checkpoints:
        native = entry["ranking"]["native_ranking"]
        projected = [
            (row["candidate_id"], row["rank"], row["score"], row["lat"], row["lon"])
            for row in entry["ranking"]["results"]
        ]
        original = [
            (row["candidate_id"], row["rank"], row["cosine_similarity"], row["latitude"], row["longitude"])
            for row in native["ranking"]
        ]
        if (entry["catalog_identity"] != identity or native["catalog_identity"] != identity
                or native["profile_sha256"] != profile.seal or native["ground_truth_used"] is not False
                or native["query"]["text"] != entry["query"]["text"]
                or projected != original or {row[0] for row in original} != set(profile.ids)
                or len(original) != len(profile.ids)
                or native["reserve_top50"] != [row[0] for row in original[:DIALOGUE_RESERVE_SIZE]]):
            raise ValueError("El ranking nativo y el checkpoint de CT2L divergen")
        rankings.append({**{k: v for k, v in native.items() if k != "ranking"}, "results": native["ranking"]})
    description = session["description"]
    questions = [" ".join([turn["question"], *turn["clarifications"]]) for turn in turns]
    answers = [turn["answer"] for turn in turns]
    transcript = ["[DESCRIPCIÓN ORIGINAL]", description]
    for i, (question, answer) in enumerate(zip(questions, answers, strict=True), 1):
        transcript.extend([f"[TURNO {i} — PREGUNTA]", question, f"[TURNO {i} — RESPUESTA LITERAL]", answer])
    return {
        "refinement_result": {
            "contract_version": "refinement_result/v1",
            "original_description": description, "accumulated_description": "\n".join(transcript),
            "human_answers": answers, "human_questions": questions, "final_stage": f"E{round_index}",
            "last_valid_ranking": rankings[-1], "original_ct2l_ranking": rankings[0],
            "reserve_top_n": rankings[-1]["reserve_top50"],
            "cartographic_description": query["text"], "reviewed_text_blocks": state,
        },
        "provenance": {
            "session_id": session["id"], "source_session_sha256": blocks.digest(session), "stop_code": stop_code,
            "ground_truth_used": False, "dialogue_enabled": session["interactive_modules"]["dialogue"],
            "gallery_id": identity["gallery_id"], "catalog_identity": identity,
            "catalog_size": len(profile.ids), "reserve_size": DIALOGUE_RESERVE_SIZE,
            **({"dialogue_continuation": continuation} if stop_code == PARTIAL_STOP else {}),
        },
    }


def _manifest(blob, expected_sha256):
    if sha256(blob).hexdigest() != expected_sha256:
        raise ValueError("El manifiesto no coincide con el plan CT2L")
    return json.loads(blob)


def project_refinement(session, plan_files, *, catalog_bytes, embedding_bytes, visual_bytes):
    """Devuelve el cierre de DialogueVPR como refinement_result/v1."""
    result = refinement_result(session)
    if result is None or session["status"] != "completed":
        raise ValueError("Se requiere una sesión completada")
    return _project(session, result, plan_files, catalog_bytes, embedding_bytes, visual_bytes)


def project_independent_e0(
    session, plan_files, *, validation_id, catalog_bytes, embedding_bytes, visual_bytes,
):
    """Reutiliza E0 persistido en un expediente con DialogueVPR desactivado."""
    if not validation_id or validation_id == session["id"]:
        raise ValueError("La validación independiente requiere un expediente propio")
    if (session.get("round") != 0 or session["turns"] or len(session["rankings"]) != 1
            or session["rankings"][0]["round"] != 0):
        raise ValueError("Se requiere un E0 persistido sin respuestas de diálogo")
    result = {**session["rankings"][0], "turns": [], "stop_code": None}
    query, ranking = result["query"], result["ranking"]
    if (query.get("status") != "READY_FOR_CT2L" or not query["text"].strip()
            or query.get("text_sha256") != blocks.text_digest(query["text"])
            or ranking.get("exhaustive") is not True
            or ranking.get("candidate_count") != len(ranking["results"])):
        raise ValueError("La interpretación y el ranking E0 deben estar admitidos")
    handoff = _project(session, result, plan_files, catalog_bytes, embedding_bytes, visual_bytes)
    source = handoff["provenance"]
    handoff["provenance"] = {
        key: value for key, value in source.items()
        if key not in {"session_id", "session_sha256", "events", "assisted_text_recoveries"}
    }
    handoff["provenance"].update(
        session_id=validation_id, source_session_id=source["session_id"],
        source_session_sha256=source["session_sha256"], dialogue_enabled=False,
        ground_truth_used=False,
    )
    return handoff


def _project(session, result, plan_files, catalog_bytes, embedding_bytes, visual_bytes):
    round_index = result["round"]
    checkpoints = session["rankings"]
    if [row["round"] for row in checkpoints] != list(range(round_index + 1)) or len(result["turns"]) != round_index:
        raise ValueError("El historial no coincide con la ronda final")
    catalog = _manifest(catalog_bytes, plan_files["catalog"])
    embedding = _manifest(embedding_bytes, plan_files["embedding"])
    visual = _manifest(visual_bytes, plan_files["visual"])
    by_id = {row["candidate_id"]: (row["latitude"], row["longitude"]) for row in catalog["candidates"]}
    if len(by_id) < DIALOGUE_RESERVE_SIZE or len(by_id) != len(catalog["candidates"]):
        raise ValueError("El catálogo debe contener al menos 50 candidatos únicos")
    gallery_id = checkpoints[0]["ranking"]["gallery_id"]

    def native_ranking(entry):
        ranking = entry["ranking"]
        native = ranking["native_ranking"]
        projected = [(row["candidate_id"], row["rank"], row["score"], row["lat"], row["lon"])
                     for row in ranking["results"]]
        original = [(row["candidate_id"], row["rank"], row["cosine_similarity"], row["latitude"], row["longitude"])
                    for row in native["results"]]
        if (native["gallery_id"] != ranking["gallery_id"] or native["gallery_id"] != gallery_id
                or native["embedding_dataset_id"] != embedding["embedding_dataset_id"]
                or native["visual_dataset_id"] != visual["visual_dataset_id"]
                or projected != original or len(original) != len(by_id)
                or [rank for _, rank, _, _, _ in original] != list(range(1, len(by_id) + 1))
                or {cid: (lat, lon) for cid, _, _, lat, lon in original} != by_id
                or entry["reserve"] != ranking["results"][:DIALOGUE_RESERVE_SIZE]):
            raise ValueError("Ranking, reserva o identidad cartográfica divergente")
        return native

    rankings = [native_ranking(entry) for entry in checkpoints]
    description = session["description"]
    questions = tuple(" ".join([t["question"], *t["clarifications"]]) for t in result["turns"])
    answers = tuple(t["answer"] for t in result["turns"])
    transcript = ["[DESCRIPCIÓN ORIGINAL]", description]
    for i, (question, answer) in enumerate(zip(questions, answers, strict=True), 1):
        transcript.extend([f"[TURNO {i} — PREGUNTA]", question, f"[TURNO {i} — RESPUESTA LITERAL]", answer])
    state = session["text_state"]
    query = result["query"]
    if (state["original"]["literal"] != description or query["state_sha256"] != blocks.digest(state)
            or query["query_id"] != session["id"] or query["round"] != round_index):
        raise ValueError("La consulta final no corresponde al historial textual")
    return {
        "refinement_result": {
            "contract_version": "refinement_result/v1",
            "original_description": description, "accumulated_description": "\n".join(transcript),
            "human_answers": answers, "human_questions": questions, "final_stage": f"E{round_index}",
            "last_valid_ranking": rankings[-1], "original_ct2l_ranking": rankings[0],
            "reserve_top_n": tuple(row["candidate_id"] for row in result["reserve"]),
            "cartographic_description": query["text"], "reviewed_text_blocks": state,
        },
        "provenance": {
            "session_id": session["id"], "session_sha256": blocks.digest(session),
            "stop_code": result["stop_code"], "events": session["events"],
            "assisted_text_recoveries": session.get("assisted_text_recoveries", []),
            "gallery_id": gallery_id, "catalog_size": len(by_id),
            "reserve_size": DIALOGUE_RESERVE_SIZE,
            "catalog_manifest_id": catalog["manifest_id"], "catalog_sha256": plan_files["catalog"],
            "visual_dataset_id": visual["visual_dataset_id"], "visual_sha256": plan_files["visual"],
            "embedding_dataset_id": embedding["embedding_dataset_id"], "embedding_sha256": plan_files["embedding"],
            "geometry_verification": "pending",
            **({"interactive_modules": dict(session["interactive_modules"]),
                "dialogue_enabled": session["interactive_modules"]["dialogue"]}
               if "interactive_modules" in session else {}),
        },
    }
