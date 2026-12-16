#!/usr/bin/env python3
"""Publica una decisión semántica autorizada sobre una pregunta liberada por Atlas."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.atlas_api.dialogue_sessions import QUESTION_REVIEW, atlas_release_verified, flexible_review_verdict
from src.tfg_phase0 import dq_iterative_context, dq_recovery_policy
from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock, finalize_json_atomic
from src.tfg_phase0.development_dialogue_profile import VERSION, verify_session
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, bounded_file, decode, digest, valid_sha


def publish(session_root, session_id, verdict_path=None, *, review_client=None,
            profile_sha256=None, authority_sha256=None):
    session_root = session_root.resolve(strict=True)
    if str(UUID(session_id)) != session_id:
        raise ValueError("Identidad de sesión no canónica")
    owner = os.geteuid()
    session_file = session_root / f"{session_id}.json"
    snapshot = bounded_file(session_file, owner, limit=16 * 1024**2)
    session = decode(snapshot)
    reviewed = session.get("question_policy") == VERSION
    if (session["id"] != session_id or session["status"] != "awaiting_question_review"
            or (not reviewed and session["question_policy"] not in dq_recovery_policy.FLEXIBLE_VERSIONS)):
        raise ValueError("La sesión carece de una revisión flexible pendiente")
    if reviewed and (review_client is None or session.get("mode") != "witness"
                     or session.get("source") != "supervised" or not valid_sha(profile_sha256)
                     or not valid_sha(authority_sha256)):
        raise ValueError("Falta el perfil o el canal de revisión de desarrollo")
    if reviewed:
        verify_session(session, seal=profile_sha256)
    record = session["workers"][-1]
    operation = record["operation"]
    operation_id = operation["operation_id"]
    if (str(UUID(operation_id)) != operation_id
            or (operation["session_id"], operation["stage"], operation["round"])
            != (session_id, "question", session["round"])
            or record["status"] != "SUCCEEDED" or not atlas_release_verified(record)):
        raise ValueError("Operación de pregunta protegida sin liberación acreditada")
    folder = session_root.parent / "operations" / operation_id
    ready = folder / "question-review.json"
    if (folder.resolve(strict=True) != folder
            or session["pending"] != {"ready_file": str(ready), "stage": "question"}):
        raise ValueError("Destino de revisión divergente")
    scope_path = folder / "question-review.request.json"
    scope_bytes = bounded_file(scope_path, owner)
    scope = decode(scope_bytes)
    terminal = record["terminal"]
    question = terminal["result"]
    projection = {key: question[key] for key in ("main_question", "clarifications", "panel_sha256")}
    projection["native_terminal_sha256"] = terminal["telemetry"]["supervisor_terminal"]["terminal_sha256"]
    panel, = (panel for panel in session["panels"] if panel["round"] == session["round"])
    images = [{"image_ref": f"I{row['rank']}", "logical_path": row["logical_path"], "sha256": row["sha256"]}
              for row in panel["images"]]
    context = dq_iterative_context.from_session(session["description"], session["turns"])
    if (scope["contract_version"] != QUESTION_REVIEW or scope["operation_id"] != operation_id
            or scope["admission_policy"] != session["question_policy"] or scope["projection"] != projection
            or scope["description_initial"] != context["original"] or scope["previous_turns"] != context["turns"]
            or scope["description_accumulated"] != session["queries"][session["round"]]["text"]
            or scope["images"] != images):
        raise ValueError("La solicitud de revisión diverge del estado protegido")
    if reviewed:
        from src.tfg_phase0.development_review_authority import fetch, review_request
        from src.tfg_phase0.pgx_reviewed_trajectory import review_decision

        request = review_request(record, scope, profile_sha256)
        if request["authority_sha256"] != authority_sha256:
            raise ValueError("La pregunta pertenece a otra autorización de Atlas")
        key = digest(request)
        try:
            status = review_client.call("status", session_id=session_id, operation_sha256=key)
        except Denied as exc:
            if str(exc) != "PGX_OPERATION_UNKNOWN" or verdict_path is not None or os.path.lexists(ready):
                raise
            return None
        if status == {"status": "PENDING", "operation_sha256": key}:
            if verdict_path is not None or os.path.lexists(ready):
                raise ValueError("Dictamen sin liberar")
            return None
        verdict = fetch(review_client, record, scope, profile_sha256)
        if (verdict["runtime"]["review"] != status
                or verdict_path is not None and digest(decode(bounded_file(verdict_path, owner))) != digest(verdict)):
            raise ValueError("El dictamen no coincide con los dos cierres")
        level, reasons = review_decision(verdict)
    else:
        if verdict_path is None or any(x is not None for x in (review_client, profile_sha256, authority_sha256)):
            raise ValueError("La revisión ordinaria requiere su dictamen específico")
        verdict = decode(bounded_file(verdict_path, owner))
        level, reasons = flexible_review_verdict(scope, verdict)
    with checkpoint_writer_lock(ready):
        if (bounded_file(session_file, owner, limit=16 * 1024**2) != snapshot
                or bounded_file(scope_path, owner) != scope_bytes):
            raise ValueError("La revisión quedó obsoleta al publicar")
        if os.path.lexists(ready) and digest(decode(bounded_file(ready, owner))) != digest(verdict):
            raise ValueError("Ya existe otro dictamen en la sesión")
        finalize_json_atomic(output_path=ready, document=verdict)
    return {"operation_id": operation_id, "scope_sha256": digest(scope),
            "receipt_sha256": sha256(bounded_file(ready, owner)).hexdigest(), "level": level, "reasons": reasons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", required=True, type=Path)
    parser.add_argument("--session", required=True)
    parser.add_argument("--verdict", required=True, type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    print(json.dumps(publish(args.sessions, args.session, args.verdict), ensure_ascii=False))


if __name__ == "__main__":
    main()
