#!/usr/bin/env python3
"""Publica un montaje Atlas a partir de una reserva y un descriptor custodiados."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0 import pgx_purpose as purpose
from scripts.pgx_mount_worker import validate
from src.tfg_phase0.pgx_derived_ledger import DerivedLedger
from src.tfg_phase0.pgx_trajectory_scope import CONTROL_CONTRACT, REFINEMENT_CONTRACT, REVIEWED_CONTRACT
from src.tfg_phase0.pgx_native_control_candidate import registered_packet
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_observer_dispatch import (
    authorize_question, fixed_file, observation_closure, observer_commitment, publish_observer_budget, verify_observation,
)
from src.tfg_phase0.pgx_operational_registry import (
    MOUNT_LIMIT, PendingEvidence, SessionIssuer, protected_directory, publish_reserved,
)
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, bounded_file, decode, digest, expiry, must, valid_session


def _ledger(config, custodian_uid, materialize=None):
    keys = {"document", "permission", "approved_manifest", "approved_permission", "custody_sha256",
            "state", "operations", "bindings", "packets", "packet_uid", "slot", "envelope"}
    must(isinstance(config, dict) and config.keys() == keys and os.geteuid() == custodian_uid
         and type(config["packet_uid"]) is int and config["packet_uid"] >= 0,
         "PGX_DERIVATION_AUTHORITY_DIVERGENT")
    document = decode(bounded_file(Path(config["document"]), custodian_uid))
    approval = decode(bounded_file(Path(config["permission"]), custodian_uid))
    return DerivedLedger(config["state"], document, approval,
                           approved_manifest=config["approved_manifest"], approved_permission=config["approved_permission"],
                           custody_sha256=config["custody_sha256"], materialize=materialize, verify_result=None)


def publish(config, *, custodian_uid):
    ledger = _ledger(config, custodian_uid)
    slot = config["slot"]
    must(any(stage["id"] == slot for stage in ledger.document["stage_order"]), "PGX_SLOT_OUT_OF_ORDER")
    issued_path, reserved_path, terminal_path = ledger._files(slot)
    issued, reservation = ledger._read(issued_path), ledger._read(reserved_path)
    must(issued is not None and reservation is not None and ledger._read(terminal_path) is None
         and reservation["issued_sha256"] == issued["sha256"] and issued["dispatch"] is not None,
         "PGX_DERIVATION_RESERVATION_DIVERGENT")
    record = issued["dispatch"]
    scope = record["scope"]
    key = digest(scope)
    folder, expected, _ = registered_packet(record, scope["session_id"], key,
                                            Path(config["packets"]), config["packet_uid"])
    native_approval = bounded_file(folder / "authorization.operator.json", config["packet_uid"])
    mount = bounded_file(folder / "mount.json", config["packet_uid"], limit=MOUNT_LIMIT)
    must(sha256(native_approval).hexdigest() == scope["native_approval_sha256"]
         and sha256(mount).hexdigest() == scope["mount_sha256"], "PGX_LAUNCH_MOUNT_DIVERGENT")
    validate(decode(mount))
    return publish_reserved(ledger, slot, config["envelope"], native_expected=expected,
                            operations=config["operations"], bindings=config["bindings"], permitted_mount=mount)


def advance(batch, *, custodian_uid, expected_sha256):
    """Consume exclusivamente material ya cotejado por el emisor, en orden de libro."""
    must(isinstance(batch, dict) and digest(batch) == expected_sha256
         and set(batch) == {"contract", "issuer_sha256", "config", "material"}
         and batch["contract"] == "atlas-custodian-reservation/v1",
         "PGX_DERIVATION_AUTHORITY_DIVERGENT")
    config, material = batch["config"], batch["material"]

    def build(stage, history, fixed):
        must(stage["id"] == config["slot"], "PGX_SLOT_OUT_OF_ORDER")
        return material

    ledger = _ledger(config, custodian_uid, build)
    issuer = SessionIssuer(ledger, config["operations"], permission_sha256=config["approved_permission"],
                           issuer_sha256=batch["issuer_sha256"])
    envelope = config["envelope"]
    must(envelope["session_id"] == ledger.document["session_id"]
         and envelope["input_sha256"] == material["input_sha256"], "PGX_OPERATION_DIVERGENT")
    ticket = {}

    def send(slot, issued, reservation):
        must(slot == config["slot"] and issued["material"] == material and issued["dispatch"] is not None,
             "PGX_DERIVATION_INPUT_DIVERGENT")
        ticket.update(publish(config, custodian_uid=custodian_uid))

    pending = issuer.advance(send)
    must(pending is not None, "PGX_SLOT_OUT_OF_ORDER")
    return ticket


def native_scope(document, issuer_sha256, configuration_sha256):
    """Alcance de delegación opcional del operador para una sola trayectoria del perfil instalado."""
    from src.tfg_phase0.pgx_supervisor_dispatch import valid_session, valid_sha

    must(document["contract"] in (REVIEWED_CONTRACT, CONTROL_CONTRACT)
         and all(document.get(k) == v and type(document.get(k)) is type(v) for k,v in purpose.FLAGS.items())
         and valid_session(document["session_id"])
         and valid_sha(issuer_sha256) and valid_sha(configuration_sha256),
         "PGX_DERIVATION_AUTHORITY_DIVERGENT")
    return dict(contract=purpose.NATIVE, session_id=document["session_id"],
                issuer_sha256=issuer_sha256, configuration_sha256=configuration_sha256,
                profile_sha256=document["fixed_inputs"]["dialogue_profile"],
                publisher_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                stages=["qwen-text", "ct2l-text"] + (["dq-question"] if document["contract"] == REVIEWED_CONTRACT else []),
                maximum_launches=1, retries=0)


def delegated_order(ledger, stage, history, checked, configuration_sha256):
    """Solo para una entrada cotejada por custodia y delegada en el permiso superior."""
    from src.tfg_phase0.pgx_supervisor_dispatch import valid_sha
    from src.tfg_phase0.pgx_trajectory_scope import child

    document, permission = ledger.document, ledger.approval
    fixed = document["fixed_inputs"]
    scope = native_scope(document, permission["authority_sha256"], configuration_sha256)
    profile, seconds, _ = ledger.profiles[stage["kind"]]
    pin = checked.get("native_operation_sha256")
    plan = checked.get("plan_sha256")
    must(fixed.get("native_scope") == digest(scope) and profile in scope["stages"]
         and checked.keys() == {"slot", "permission_sha256", "history_sha256", "profile", "envelope",
                                "configuration_sha256", "native_operation_sha256", "plan_sha256", "sha256"}
         and stage["id"] == checked["slot"] and checked["profile"] == profile
         and checked["permission_sha256"] == digest(permission) and checked["history_sha256"] == digest(history)
         and checked["configuration_sha256"] == configuration_sha256 and valid_sha(pin) and valid_sha(plan)
         and checked["sha256"] == digest({k:v for k,v in checked.items() if k != "sha256"}),
         "PGX_NATIVE_APPROVAL_DIVERGENT")
    now = datetime.now(timezone.utc)
    operation = child(document, permission, history, fixed, stage_id=stage["id"],
                      input_sha256=checked["envelope"]["input_sha256"], plan_sha256=plan, now=now)
    must(operation["session_id"] == checked["envelope"]["session_id"]
         and now + timedelta(seconds=seconds) <= expiry(permission["expires_at"]),
         "PGX_TRAJECTORY_WINDOW_EXPIRED")
    return grant_order(checked, permission, pin, plan)


def grant_order(checked, permission, pin, plan):
    # La caducidad procede del permiso. Una reapertura conserva exactamente los mismos bytes.
    grant = dict(contract_version="atlas-dq53-operator-approval-v1", mode="real",
                 operation_sha256=pin, plan_sha256=plan, maximum_launches=1,
                 approved=permission["approved"], expires_at=permission["expires_at"])
    body = {k:v for k,v in checked.items() if k not in ("sha256","native_operation_sha256","plan_sha256")}
    body["authorization"] = grant
    return {**body,"sha256":digest(body)}


def observation_matches(record, payload, question, issue_expected):
    """Cotejar el control anterior a la revisión, incluido su resultado favorable."""
    from dataclasses import asdict
    from src.tfg_phase0 import dq_iterative_context as context, dq_recovery_policy

    if (not hasattr(context, "ObservationLedger") or not record.get("observation_check")
            or not dq_recovery_policy.valid_rejected_question(question)):
        return False
    recovery = payload["question_recovery"]
    ledger = context.ObservationLedger(payload["original"], payload["history"],
        [*recovery.get("previous_rejections", ()), recovery.get("rejected_question", "")])
    observed, issue = ledger.generative_check(question, bounded_open=True, premise_control=True)
    target_record = None
    if not recovery.get("contingency"):
        target = context.selected_target({
            "iterative_context": {"original": payload["original"], "turns": payload["history"]},
            "images": [{"image_ref": f"I{item['rank']}", "sha256": item["sha256"]}
                       for item in payload["panel"]["images"]], "question_recovery": recovery})
        if target:
            reason = context.target_issue(ledger, target, question)
            target_record = {**asdict(target), "issue": reason}
            if reason and not issue:
                issue = "grounded_options_or_neutral"
    # Las tuplas del objetivo se serializan como listas en el registro persistido.
    if issue != issue_expected or digest(record.get("semantic_target")) != digest(target_record):
        return False
    check = {**ledger.evidence(observed), "relations": ledger.spatial_evidence(question),
             "issue": issue, "literal": question}
    return digest(record["observation_check"]) == digest(check)


def confirmed_repetition(record, payload, question, projection_sha256):
    """Reconstruir el primer antecedente con el mismo comparador que usa el controlador."""
    from backend.atlas_api.dialogue_sessions import reject_repeated_question, StageStopped

    recovery = payload["question_recovery"]
    prior = recovery.get("previous_rejections", ())
    retry = recovery.get("rejected_question")
    turns = payload["history"]
    proof = {}
    try:
        reject_repeated_question(proof, question, [
            dict(round=None, question=literal, clarifications=[]) for literal in prior
        ], round_sha256=projection_sha256, source="rejected_in_previous_round")
        reject_repeated_question(proof, question, turns, round_sha256=projection_sha256)
        if retry:
            reject_repeated_question(proof, question, [
                dict(round=len(turns)+1, question=retry, clarifications=[])
            ], round_sha256=projection_sha256, source="rejected_in_same_round")
    except StageStopped as error:
        return (error.code == "INVALID_QUESTION" and "question_review" in proof
                and all(record.get(k) == v for k, v in proof.items())
                and record.get("question_admission") == {"level": "C", "reasons": ["nonredundant"]})
    return False


def confirmed_structural_rejection(entry, payload, result, receipt):
    """Reproducir el filtro de la revisión dirigida a partir de la entrada y la proyección liberada."""
    from backend.atlas_api.dialogue_sessions import PANEL_REFERENCE
    from src.tfg_phase0 import dq_iterative_context, dq_recovery_policy
    from src.tfg_phase0.development_dialogue_profile import VERSION

    record = entry["attempt"]
    review = record.get("question_review", {})
    if (entry.get("category") != "semantic" or entry.get("code") != "INVALID_QUESTION"
            or payload.get("question_recovery", {}).get("version") != VERSION
            or review.get("source") not in ("question_structure", "question_repetition")):
        return False
    question = result["main_question"]
    valid = dq_recovery_policy.valid_rejected_question(question)
    if PANEL_REFERENCE.search(question) or not valid:
        issue = "internal_reference" if PANEL_REFERENCE.search(question) else "incomplete_question"
        expected = dict(status="REJECTED", review_issue=issue, source="question_structure")
        if valid:
            expected["rejected_literal"] = question
        return (question.count("?") == 1 and not result["clarifications"]
                and not {"observation_check", "question_repetition", "semantic_target"}.intersection(record)
                and review == expected and record.get("question_admission") == {"level": "C", "reasons": [issue]})
    if review["source"] == "question_structure" and "round_sha256" not in review:
        issue = review.get("review_issue")
        return (isinstance(issue, str) and bool(issue) and "question_repetition" not in record
                and observation_matches(record, payload, question, issue)
                and record.get("question_admission") == {"level": "C", "reasons": [issue]}
                and review == dict(status="REJECTED", review_issue=issue,
                                   rejected_literal=question, source="question_structure"))
    projection = dict(main_question=question, clarifications=result["clarifications"],
                      native_terminal_sha256=receipt["terminal_sha256"], panel_sha256=result["panel_sha256"])
    if review["source"] == "question_repetition":
        return (observation_matches(record, payload, question, None)
                and confirmed_repetition(record, payload, question, digest(projection)))
    if "question_repetition" in record or ("observation_check" in record
            and not observation_matches(record, payload, question, None)):
        return False
    turns = dq_iterative_context.from_session(payload["original"], payload["history"])["turns"]
    issue, _ = dq_iterative_context.grounded_question_findings(question, payload["original"], turns, directed=True)
    if not issue:
        return False
    return (record.get("question_admission") == {"level": "C", "reasons": [issue]}
            and review == dict(status="REJECTED", review_issue=issue, rejected_literal=question,
                               round_sha256=digest(projection), source="question_structure"))


def require_generated_question(payload, record):
    """La revisión puede estar pendiente. La atribución final todavía puede no existir."""
    from src.tfg_phase0.development_dialogue_profile import VERSION

    recovery = payload.get("question_recovery")
    must(isinstance(recovery, dict) and recovery.get("version") == VERSION
         and "contingency" not in recovery
         and ("question_origin" not in record or record["question_origin"] in ("dq_generated", "dq_generated_guided"))
         and "selection_candidates" not in record and not record.get("fallback")
         and not record.get("terminal", {}).get("telemetry", {}).get("literal_main_recovery"),
         "PGX_QUESTION_ORIGIN_DIVERGENT")


def verified_native_result(issued, reserved, delivery, *, checkpoint, captured, receipt, project, projection):
    """Reconstruye la salida científica con la entrada capturada y la proyección liberada."""
    from backend.atlas_api.dialogue_sessions import DialogueSessions
    from src.tfg_phase0 import dialogue_text_blocks as blocks
    from src.tfg_phase0.pgx_reviewed_trajectory import ADMIT, REJECT, VETO
    from src.tfg_phase0.pgx_supervisor_client import verify_terminal

    op, dispatch, envelope = issued["operation"], issued["dispatch"], delivery["envelope"]
    code = "PGX_DERIVATION_RELEASE_UNVERIFIED"
    key = digest(dispatch["scope"])
    verify_terminal(receipt, key)
    stage, index = envelope["stage"], envelope["round"]
    payload = captured["payload"]
    must(reserved["issued_sha256"] == issued["sha256"]
         and dispatch["approval"]["operation_sha256"] == key
         and dispatch["approval"]["authority_sha256"] == op["authorization_sha256"]
         and dispatch["scope"]["session_id"] == checkpoint["id"] == op["session_id"] == envelope["session_id"]
         and delivery["material"] == issued["material"] and delivery["slot"] == op["slot_id"]
         and captured.keys() == {"operation", "authority_sha256", "payload"}
         and captured["authority_sha256"] == delivery["permission_sha256"] == op["authorization_sha256"]
         and digest(captured["operation"]) == digest(envelope) and envelope["source"] == "supervised"
         and digest(payload) == envelope["input_sha256"] == op["input_sha256"]
         and type(index) is int and index == int(op["slot_id"][-1]) - int(stage == "question")
         and {"qwen-text":"text", "ct2l-text":"retrieval", "dq-question":"question"}.get(
             issued["material"]["profile"]) == stage, code)
    records = [row for row in checkpoint["workers"]
               if row["operation"]["operation_id"] == envelope["operation_id"]]
    archived = [(turn, number, item) for turn, attempts in checkpoint.get("question_recoveries", {}).items()
                for number, item in enumerate(attempts, 1)
                if item["attempt"]["operation"]["operation_id"] == envelope["operation_id"]]
    for turn, number, item in archived:
        must(stage == "question" and turn == str(index) and item["code"] == "INVALID_QUESTION"
             and op["slot_id"] == f"dq-a{number}-q{index+1}", code)
        records.append(item["attempt"])
    if stage == "question" and not archived:
        number = len(checkpoint.get("question_recoveries", {}).get(str(index), [])) + 1
        must(op["slot_id"] == f"dq-a{number}-q{index+1}", code)
    must(len(records) == 1 and digest(records[0]["operation"]) == digest(envelope), code)
    record = records[0]
    if "terminal" not in record:
        raise PendingEvidence
    terminal, status = record["terminal"], receipt["status"]
    telemetry = terminal["telemetry"]
    must(terminal["released"] is True and status == record["status"] == terminal["status"]
         and digest({k:terminal[k] for k in envelope}) == digest(envelope)
         and telemetry["pgx_authority_sha256"] == op["authorization_sha256"]
         and digest(telemetry["supervisor_terminal"]) == digest(receipt), code)
    verdict, output = VETO, dict(status=status, receipt_sha256=receipt["sha256"])
    if status == "SUCCEEDED":
        result = project(envelope, payload, projection)
        must(digest(result) == digest(terminal["result"]), code)
        if stage == "text":
            assessment = DialogueSessions.contextual_assessment(payload, result)
            if assessment["admitted_units"] is not None:
                proposal, review = DialogueSessions.contextual_proposal(payload, result, assessment)
                output = blocks.accept(payload["state"], proposal, review, arm=payload["request"]["arm"])
                if len(checkpoint["queries"]) <= index:
                    if checkpoint["status"] not in ("stopped", "cancelled"):
                        raise PendingEvidence
                else:
                    query = checkpoint["queries"][index]
                    must(digest(assessment) == digest(checkpoint["text_admissions"][str(index)])
                         and digest(output) == query["state_sha256"] == digest(checkpoint["text_state"])
                         and query["text"] == " ".join(blocks.active_units(output).values())
                         and checkpoint["text_proposals"][index] == dict(proposal=proposal, review=review), code)
                    if query["status"] == "READY_FOR_CT2L":
                        verdict = ADMIT
        elif stage == "retrieval":
            if len(checkpoint["rankings"]) <= index:
                if checkpoint["status"] not in ("stopped", "cancelled"):
                    raise PendingEvidence
            else:
                DialogueSessions.validate_ranking(result, checkpoint)
                must(checkpoint["search_area"]["catalog_identity"] == payload["catalog_identity"] == project.identity, code)
                output = dict(round=index, query=payload["query"], ranking=result, reserve=result["results"][:50],
                              catalog_identity=project.identity)
                must(payload["reserve_size"] == checkpoint["reserve_size"] == 50
                     and digest(output) == digest(checkpoint["rankings"][index]), code)
                verdict = ADMIT
        else:
            if purpose.CAMPAIGN:
                require_generated_question(payload, record)
            must(result["clarifications"] == [] and result["panel_sha256"] == digest(payload["panel"])
                 and projection["request_sha256"] == delivery["dq_request_sha256"], code)
            output = dict(round=index+1, question=result["main_question"], clarifications=[])
            # La última negativa solo admite el cierre parcial verificado
            # en campaña. Ningún rechazo permite consultar al observador.
            if (archived and (archived[0][1] < checkpoint["question_maximum_attempts"]
                              or purpose.CAMPAIGN and archived[0][1] == checkpoint["question_maximum_attempts"] == 3)
                    and checkpoint["status"] not in ("stopped", "cancelled")
                    and confirmed_structural_rejection(archived[0][2], payload, result, receipt)):
                verdict = REJECT
            elif not archived and checkpoint["status"] not in ("stopped", "cancelled"):
                if checkpoint["status"] != "awaiting_question_review":
                    raise PendingEvidence
                verdict = ADMIT
    elif stage == "question" and status == "INVALID_QUESTION":
        must(telemetry["question_issue"] == receipt["question_issue"], code)
        verdict = REJECT
    # En el controlador exterior v11 una parada de memoria detiene la sesión.
    decision = dict(status=verdict, output_sha256=digest(output), native_terminal_sha256=receipt["terminal_sha256"],
                    release_sha256=receipt["release_sha256"])
    seal = digest(dict(issued=issued["sha256"], reservation=reserved["sha256"], receipt=receipt["sha256"],
                       operation=digest(envelope), decision=decision))
    return {**decision, "validated_decision_sha256":seal}, receipt


def private_record(base, name, owner, limit):
    import stat

    path = Path(base)
    try:
        info = path.lstat()
        must(path.is_absolute() and path.resolve(strict=True) == path and stat.S_ISDIR(info.st_mode)
             and info.st_uid == owner and not info.st_mode & 0o077, "PGX_UNTRUSTED_STATE")
        return decode(bounded_file(path/name, owner, limit=limit))
    except FileNotFoundError:
        raise PendingEvidence from None


def initial_delivery(deliver, stage, ledger, inbox, bindings):
    """Avisar a ambos lectores si el emisor rechaza E0 antes de crear la primera operación."""
    try:
        deliver(stage, ())
    except Denied as exc:
        slot = stage["id"]
        if (str(exc) == "PGX_DERIVATION_INPUT_DIVERGENT" and slot == "qwen-e0"
                and not any(os.path.lexists(p) for p in ledger._files(slot))):
            # Los avisos interrumpen la espera. No crean una reserva ni un terminal de modelo.
            publish_veto(inbox, ledger.document, ledger.approval, slot)
            publish_veto(bindings, ledger.document, ledger.approval, slot, by_session=True)
        raise


def derive_packet(stage, ledger, runner, supervisor, identity, mounts, inbox, history):
    """Publica solo el plan reconstruido por custodia. El operador materializa su propia copia."""
    from scripts.prepare_pgx_text_scope import build_retrieval_packet, build_text_packet, text_asset_identity
    from src.tfg_phase0.pgx_supervisor_dispatch import valid_session, valid_sha

    sid, slot, kind = ledger.document["session_id"], stage["id"], stage["kind"]
    fixed, uid = ledger.document["fixed_inputs"], runner["runner_uid"]
    permission = digest(ledger.approval)
    code = "PGX_DERIVATION_INPUT_DIVERGENT"
    must(valid_session(sid) and kind in ("qwen","ct2l") and digest(runner["assets"]) == fixed["native_assets"]
         and fixed["native_scope"] == digest(native_scope(ledger.document, ledger.approval["authority_sha256"],
                                                           mounts.configuration_sha256)), code)
    state = private_record(runner["sessions"], sid+".json", uid, 32*1024**2)
    if state["status"] != "awaiting_authorization" or not state["workers"]:
        raise PendingEvidence
    request = state["workers"][-1]["approval_scope"]
    operation = request["operation"]
    local = operation["operation_id"]
    must(valid_session(local) and valid_sha(operation["input_sha256"]) and operation["session_id"] == sid
         and request["authority_sha256"] == permission and operation["round"] == int(slot[-1])
         and operation["stage"] == ("text" if kind == "qwen" else "retrieval"), code)
    captured = private_record(runner["requests"], local+".json", uid, 4*1024**2)
    must(captured.keys() == {"operation","authority_sha256","payload"} and captured["authority_sha256"] == permission
         and digest(operation) == digest(captured["operation"]) and operation["input_sha256"] == digest(captured["payload"]),
         code)
    assets = runner["assets"]
    if kind == "qwen":
        packet = build_text_packet(state, request, ledger=ledger)
        must(assets["qwen"] == text_asset_identity(packet["expected"], packet["plan"]["files"]), code)
    else:
        previous = ledger._read(next(ledger._files(f"qwen-e{slot[-1]}")))
        key = previous["dispatch"]["approval"]["operation_sha256"]
        must(valid_sha(key) and previous["operation"] == history[-1]["operation"], code)
        receipt = private_record(supervisor["state"], key+".terminal.json", supervisor["supervisor_uid"], 65536)
        must(receipt["operation_sha256"] == key, code)
        packet = build_retrieval_packet(state, request, ledger=ledger, assets=assets["ct2l"],
                                        identity=identity, qwen_receipt=receipt)
    body = dict(slot=slot, permission_sha256=permission, history_sha256=digest(history), envelope=operation,
                profile=ledger.profiles[kind][0], configuration_sha256=mounts.configuration_sha256,
                native_operation_sha256=digest(packet["expected"]), plan_sha256=digest(packet["plan"]))
    # Publicar el plan antes de su referencia. Una caída no autoriza a sustituir ninguno de los dos.
    fixed_file(inbox / f"{slot}.packet.json", canonical_bytes(packet)+b"\n", limit=1024**2)
    fixed_file(inbox / f"{slot}.native.json", canonical_bytes({**body,"sha256":digest(body)})+b"\n")
    try:
        pending = bounded_file(mounts.packets/body["native_operation_sha256"]/"pending.json",
                               mounts.packet_uid, limit=1024**2)
    except FileNotFoundError:
        raise PendingEvidence from None
    must(pending == canonical_bytes(packet)+b"\n", code)


def approved_visual_order(stage, ledger, mounts, inbox):
    """Solo un permiso de refinamiento independiente puede liberar el plan visual ya fijado."""
    from src.tfg_phase0.pgx_trajectory_scope import refinement_scope
    from src.tfg_phase0.pgx_supervisor_dispatch import valid_session

    code = "PGX_REFINEMENT_INPUT_DIVERGENT"
    doc, permission = ledger.document, ledger.approval
    slot = stage["id"]
    must(doc["contract"] == REFINEMENT_CONTRACT and doc["stage_order"] == [stage]
         and stage["kind"] == "vlm" and slot in ({"vlm-e0", "vlm-e1", "vlm-e2", "vlm-e3"}
                                                  if purpose.CAMPAIGN else {"vlm-e0", "vlm-e3"})
         and permission["approved"] is True and permission["session_id"] == doc["session_id"]
         and permission["manifest_sha256"] == digest(doc) and valid_session(doc["session_id"]), code)
    scope = decode(bounded_file(inbox / f"{slot}.request.json", os.geteuid()))
    raw = bounded_file(inbox / f"{slot}.packet.json", os.geteuid(), limit=1024**2)
    pending = decode(raw)
    expected, plan = pending["expected"], pending["plan"]
    key = digest(expected)
    must(raw == canonical_bytes(pending)+b"\n" and expected["ground_truth_used"] is False
         and expected["input"].get("explicit_cuda_close") is True
         and digest(refinement_scope(scope, pending, custody_receipt_sha256=ledger.custody_sha256)) == digest(doc),
         code)
    request = dict(slot=slot, permission_sha256=digest(permission), history_sha256=digest([]),
                   profile="vlm-batch", envelope=scope["operation"], configuration_sha256=mounts.configuration_sha256,
                   native_operation_sha256=key, plan_sha256=digest(plan))
    fixed_file(inbox / f"{slot}.native.json", canonical_bytes({**request,"sha256":digest(request)})+b"\n")
    folder = mounts.packets / key
    try:
        must(bounded_file(folder / "pending.json", mounts.packet_uid, limit=1024**2) == raw, code)
    except FileNotFoundError:
        raise PendingEvidence from None
    return grant_order(request, permission, key, digest(plan))


def verify_visual_order(issued, reserved, delivery, inbox, supervisor):
    """Concilia una reserva VLM sin solicitar ni repetir el despacho."""
    from scripts.pgx_session_supply import visual_release
    from src.tfg_phase0.pgx_reviewed_trajectory import ADMIT, VETO

    operation, dispatch, material = issued["operation"], issued["dispatch"], issued["material"]
    key = digest(dispatch["scope"])
    slot = operation["slot_id"]
    request = delivery["envelope"]
    raw = bounded_file(inbox / f"{slot}.packet.json", os.geteuid(), limit=1024**2)
    pending = decode(raw)
    must(reserved["issued_sha256"] == issued["sha256"] and material["profile"] == "vlm-batch"
         and dispatch["approval"]["operation_sha256"] == key
         and dispatch["approval"]["authority_sha256"] == operation["authorization_sha256"]
         and dispatch["scope"]["session_id"] == operation["session_id"] == request["session_id"]
         and delivery["material"] == material and delivery["slot"] == slot
         and delivery["permission_sha256"] == operation["authorization_sha256"]
         and delivery["history_sha256"] == digest([]) and request["input_sha256"] == operation["input_sha256"]
         and material["native_operation_sha256"] == digest(pending["expected"])
         and material["plan_sha256"] == digest(pending["plan"]), "PGX_DERIVATION_RELEASE_UNVERIFIED")
    receipt, projected = visual_release(supervisor, request, pending["expected"], key)
    decision = dict(status=ADMIT if projected is not None else VETO, output_sha256=digest(projected),
                    native_terminal_sha256=receipt["terminal_sha256"], release_sha256=receipt["release_sha256"])
    seal = digest(dict(issued=issued["sha256"], reservation=reserved["sha256"], receipt=receipt["sha256"],
                       operation=digest(request), decision=decision))
    return {**decision, "validated_decision_sha256":seal}, receipt


def check_question_packet(state, capture, envelope, expected, history, *, slot, permission, profile, fixed=None):
    """Coteja la pregunta preparada con la reserva, los turnos y los píxeles de la ronda."""
    from backend.atlas_api.dialogue_sessions import DialogueSessions
    from research.dq_pilot_real_adapters_v1 import native_dialogue_history
    from src.tfg_phase0 import dq_iterative_context
    from src.tfg_phase0.development_dialogue_profile import VERSION, verify_session
    from src.tfg_phase0.pgx_supervisor_client import verify_terminal

    code = "PGX_QUESTION_SCOPE_DIVERGENT"
    index, sid = envelope["round"], envelope["session_id"]
    payload, native = capture["payload"], expected["input"]
    verify_session(state, seal=profile)
    if purpose.CAMPAIGN:
        require_generated_question(payload, state["workers"][-1])
    requires = {entry["operation"]["slot_id"]:entry["terminal"] for entry in history}
    must(type(index) is int and 0 <= index < 3 and state["id"] == sid == native["pgx_session_id"]
         and slot == f"dq-a{1+len(state.get('question_recoveries',{}).get(str(index),[]))}-q{index+1}"
         and capture["authority_sha256"] == permission and digest(envelope) == digest(capture["operation"])
         and state["status"] == "awaiting_authorization" and state["round"] == index
         and state["workers"][-1]["operation"] == envelope and digest(payload) == envelope["input_sha256"]
         and payload["original"] == state["description"] and sha256(payload["original"].encode()).hexdigest()
         == native["description_sha256"] == purpose.description_seal(fixed)
         and digest(payload["history"]) == digest(state["turns"]) and len(payload["history"]) == index
         and all(digest(turn) == requires[f"observer-q{i}"]["output_sha256"]
                 for i,turn in enumerate(payload["history"], 1)), code)
    parent = requires[f"ct2l-e{index}"]
    previous = state["rankings"][index]
    ranking, panel = payload["ranking"], payload["panel"]
    must(parent["status"] == "ADMITTED_AND_RELEASED" and parent["output_sha256"] == digest(previous)
         and digest(ranking) == digest(previous["ranking"]) == panel["ranking_sha256"]
         and payload["accumulated_description"] == previous["query"]["text"]
         and sha256(payload["accumulated_description"].encode()).hexdigest() == native["accumulated_description_sha256"]
         and digest(panel) == requires[f"panel-q{index+1}"]["output_sha256"]
         and digest(state["panels"][index]) == digest(dict(panel, round=index)), code)
    retrieval, = [r["terminal"]["telemetry"]["supervisor_terminal"] for r in state["workers"]
                  if r["operation"]["stage"] == "retrieval" and r["operation"]["round"] == index]
    verify_terminal(retrieval, retrieval["operation_sha256"])
    must(retrieval["terminal_sha256"] == parent["native_terminal_sha256"]
         and retrieval["release_sha256"] == parent["release_sha256"] and retrieval["status"] == "SUCCEEDED"
         and digest(retrieval) == payload["ct2l_terminal_sha256"] == native["ct2l_terminal_sha256"], code)
    DialogueSessions.validate_panel(panel, ranking["results"][:10], "supervised", profile="B_adaptive", minimum=0)
    request = native["request"]
    prior = [dict(index=t["round"], question_original=" ".join([t["question"], *t["clarifications"]]),
                  answer_literal=t["answer"]) for t in payload["history"]]
    transcript = native_dialogue_history(payload["original"], prior)
    images = [dict(candidate_ref=f"C{r['rank']}", image_ref=f"I{r['rank']}", logical_path="media/"+r["logical_path"],
                   sha256=r["sha256"], size_bytes=r["size_bytes"]) for r in panel["images"]]
    must(request["images"] == images and request["round_index"] == index
         and request["history"] == dict(native_text=transcript, sha256=sha256(transcript.encode()).hexdigest(),
                                        turn_count=index, prior_questions=[row["question_original"] for row in prior])
         and request["query_id"] == f"{sid}-E{index}"
         and request["accumulated_description"] == payload["accumulated_description"]
         and request["observer_context_version"] == payload["question_prompt_version"]
         == dq_iterative_context.UNNUMBERED_OBSERVER_VERSION
         and request["question_recovery"] == payload["question_recovery"]
         and request["question_recovery"]["version"] == VERSION
         and (not index or request["iterative_context"] == dq_iterative_context.from_session(
              payload["original"], payload["history"])), code)


def read_native_result(issued, reserved, delivery, *, runner, supervisor, profile_sha256, project):
    """Custodia lee los dos registros privados. El ejecutor no puede sustituir el terminal."""
    from types import SimpleNamespace
    from src.tfg_phase0.development_dialogue_profile import verify_session
    from src.tfg_phase0.pgx_supervisor_client import SupervisorClient, verify_terminal
    from src.tfg_phase0.pgx_supervisor_dispatch import valid_session, valid_sha

    uid, operator = runner["runner_uid"], supervisor["supervisor_uid"]
    key = issued["dispatch"]["approval"]["operation_sha256"]
    session = issued["operation"]["session_id"]
    local = delivery["envelope"]["operation_id"]
    must(valid_sha(key) and valid_session(session) and valid_session(local), "PGX_OPERATION_DIVERGENT")

    receipt = private_record(supervisor["state"], key+".terminal.json", operator, 65536)
    verify_terminal(receipt, key)
    captured = private_record(runner["requests"], local+".json", uid, 4*1024**2)
    checkpoint = private_record(runner["sessions"], session+".json", uid, 32*1024**2)
    verify_session(checkpoint, seal=profile_sha256)
    projection = None
    if receipt["status"] == "SUCCEEDED":
        reader = SimpleNamespace(outbox=Path(supervisor["outbox"]), supervisor_uid=operator)
        projection = SupervisorClient.read_released(reader, receipt, session_id=session, operation_sha256=key)
    return verified_native_result(issued, reserved, delivery, checkpoint=checkpoint, captured=captured,
                                  receipt=receipt, project=project, projection=projection)


def supply(spec, *, custodian_uid, expected_sha256, revoke_sha256=None, check_campaign=None):
    """Consume entregas de confianza sin delegar al runner la elección de archivos o límites."""
    reviewed = spec["contract"] == purpose.DIALOGUE_SUPPLY
    control = spec["contract"] == purpose.TEXT_SUPPLY
    fields = {"contract", "issuer_sha256", "config", "inputs", "observer"}
    runner = spec.get("runner_evidence")
    visual = spec["contract"] == "atlas-custodian-session/v1" and "review_client" in spec
    if visual:
        must(custodian_uid == 0 and spec["observer"] is None and runner is None and "native_mounts" in spec
             and spec["review_client"].keys() == {"state","outbox","supervisor_uid"}
             and spec["review_client"]["supervisor_uid"] == 1000, "PGX_INVALID_PEER")
        fields.add("review_client")
    continuous = runner is not None and ("operator_work" in spec or control)
    if purpose.CAMPAIGN:
        must(custodian_uid == 0 and "prior_request_sha256" not in spec
             and (visual or (continuous and (reviewed or control)))
             and (callable(check_campaign) or revoke_sha256 is not None), "PGX_PROFILE_DISABLED")
    if "prior_request_sha256" in spec:
        from src.tfg_phase0.pgx_supervisor_dispatch import valid_sha
        must(reviewed and continuous and valid_sha(spec["prior_request_sha256"])
             and {"release_cache", "answer_receipts"} <= spec["observer"].keys(),
             "PGX_OBSERVER_RECEIPT_DIVERGENT")
        fields.add("prior_request_sha256")
    if continuous:
        from scripts import pgx_session_supply as flow
        if not control:
            fields.add("operator_work")
    if runner is not None:
        required = {"runner_uid", "requests", "sessions", "assets"}
        if purpose.CAMPAIGN:
            required.update({"campaign_channels", "campaign_manifest"})
        must((reviewed or control) and "native_mounts" in spec and runner.keys() == required
             and runner["runner_uid"] == 994 and spec["review_client"]["supervisor_uid"] == 1000
             and custodian_uid == 0, "PGX_INVALID_PEER")
        fields.add("runner_evidence")
    if "native_mounts" in spec:
        fields.add("native_mounts")
    must(set(spec) == (fields | {"review_client"} if reviewed or control else fields)
         and (reviewed or control or spec["contract"] == "atlas-custodian-session/v1") and digest(spec) == expected_sha256,
         "PGX_DERIVATION_AUTHORITY_DIVERGENT")
    if control:
        must(continuous and spec["observer"] is None and runner["assets"].keys() == {"qwen", "ct2l"}
             and spec["review_client"].keys() == {"state", "outbox", "supervisor_uid"}, "PGX_PROFILE_DISABLED")
    config = spec["config"]
    must("slot" not in config and "envelope" not in config, "PGX_SLOT_OUT_OF_ORDER")
    receipt_paths = {"release_cache", "answer_receipts"}
    must(isinstance(spec["observer"], dict) or (not reviewed and spec["observer"] is None),
         "PGX_OBSERVER_RECEIPT_DIVERGENT")
    paired = reviewed and receipt_paths <= spec["observer"].keys()
    must(paired or not receipt_paths.intersection(spec["observer"] or {}), "PGX_OBSERVER_RECEIPT_DIVERGENT")
    inbox = protected_directory(spec["inputs"], custodian_uid)

    def trusted(slot, suffix):
        protected_directory(inbox, custodian_uid)
        path = inbox / f"{slot}.{suffix}.json"
        try:
            record = decode(bounded_file(path, custodian_uid))
        except FileNotFoundError:
            raise PendingEvidence from None
        must(record["permission_sha256"] == config["approved_permission"] and record["slot"] == slot
             and digest({k: v for k, v in record.items() if k != "sha256"}) == record["sha256"],
             "PGX_DERIVATION_INPUT_DIVERGENT")
        return record

    def prepare_budget(start):
        observer = spec["observer"]
        end = min(expiry(ledger.approval["expires_at"]),
                  start + timedelta(seconds=ledger.document["limits"]["schedule_stop_after_s"]))
        return end, publish_observer_budget(
            inbox, observer["grants"], fixed=ledger.document["fixed_inputs"],
            observer_sha256=observer["sha256"], deadline=end,
            timeout=ledger.document["operation_types"]["observer"]["timeout_s"])

    def native_delivery(stage, history):
        from scripts.pgx_materialize_operation_mount import checked_native_order
        from src.tfg_phase0.pgx_operational_registry import _permit_live

        slot = stage["id"]
        permission = config["approved_permission"]
        _permit_live(issuer.root, permission)
        if runner is not None and stage["kind"] in ("qwen", "ct2l"):
            derive_packet(stage, ledger, runner, spec["review_client"], project.identity, mounts, inbox, history)
        if continuous and stage["kind"] == "dq_pilot":
            flow.stage_proposal(stage, history, ledger, runner, inbox, mounts, Path(spec["operator_work"]))
        if visual and stage["kind"] == "vlm":
            must(not history, "PGX_MISSING_PARENTS")
            order = approved_visual_order(stage, ledger, mounts, inbox)
        else:
            order = trusted(slot, "native")
            if "authorization" not in order:
                order = delegated_order(ledger, stage, history, order, mounts.configuration_sha256)
        folder, approval, args = checked_native_order(
            order, stage, session=ledger.document["session_id"], permission=permission,
            deadline=expiry(ledger.approval["expires_at"]), history_sha256=digest(history), mounts=mounts)
        if runner is not None and stage["kind"] == "dq_pilot":
            local = order["envelope"]["operation_id"]
            sid = ledger.document["session_id"]
            state = private_record(runner["sessions"], sid+".json", runner["runner_uid"], 32*1024**2)
            capture = private_record(runner["requests"], local+".json", runner["runner_uid"], 4*1024**2)
            check_question_packet(state, capture, order["envelope"], args["expected"], history, slot=slot,
                                  permission=permission, profile=ledger.document["fixed_inputs"]["dialogue_profile"],
                                  fixed=ledger.document["fixed_inputs"])
        # La orden de montaje nace solo en la ranura que el libro puede derivar.
        material = dict(profile=args["profile"], input_sha256=order["envelope"]["input_sha256"],
                        plan_sha256=digest(args["plan"]), native_operation_sha256=digest(args["expected"]),
                        native_approval_sha256=args["native_approval_sha256"])
        if ledger.document["contract"] == REFINEMENT_CONTRACT:
            must(args["expected"]["input"]["handoff_sha256"] == ledger.document["fixed_inputs"]["handoff"],
                 "PGX_REFINEMENT_INPUT_DIVERGENT")
        ledger._child(slot, history, material, datetime.now(timezone.utc))
        fixed_file(inbox / f"{slot}.mount.json", canonical_bytes(order) + b"\n")
        try:
            mounted = bounded_file(folder / "mount.json", config["packet_uid"], limit=MOUNT_LIMIT)
        except FileNotFoundError:
            raise PendingEvidence from None
        _, expected_view = mounts.build(**args)
        must(mounted == expected_view and approval == bounded_file(
            folder / "authorization.operator.json", config["packet_uid"]), "PGX_LAUNCH_MOUNT_DIVERGENT")
        material["mount_sha256"] = sha256(mounted).hexdigest()
        body = dict(permission_sha256=permission, slot=slot, history_sha256=digest(history),
                    envelope=order["envelope"], material=material)
        if runner is not None and stage["kind"] == "dq_pilot":
            native = args["expected"]["input"]
            must(args["plan"]["request_sha256"] == native["request_sha256"]
                 and native["request"]["source_panel_sha256"] == args["plan"]["panel_sha256"]
                 and native["request"]["source_ranking_sha256"] == args["plan"]["ranking_sha256"],
                 "PGX_QUESTION_SCOPE_DIVERGENT")
            body["dq_request_sha256"] = native["request_sha256"]
        fixed_file(inbox / f"{slot}.input.json", canonical_bytes({**body, "sha256":digest(body)}) + b"\n")

    def materialize(stage, history, fixed):
        if purpose.CAMPAIGN:
            check_campaign(stage["id"])
        if reviewed and stage["id"] == "qwen-e0":
            # El libro ya validó el permiso. El runner necesita el recibo
            # para su preflight antes de suministrar el primer paquete.
            prepare_budget(datetime.now(timezone.utc))
        if mounts is not None and ledger.profiles[stage["kind"]][2] is not None:
            if continuous and stage["id"] == "qwen-e0" and not history:
                initial_delivery(native_delivery, stage, ledger, inbox, Path(config["bindings"]))
            else:
                native_delivery(stage, history)
        if continuous and stage["kind"] in ("panel", "handoff", "review"):
            if stage["kind"] == "review":
                item = flow.review_delivery(stage, history, ledger, runner, inbox)
            else:
                item, _ = flow.cpu_entry(stage, history, ledger, runner, inbox)
            flow.put(inbox / f"{stage['id']}.input.json", item)
        if reviewed and stage["kind"] == "observer":
            slot = stage["id"]
            _, reserved, _ = ledger._files(ledger.document["stage_order"][0]["id"])
            _, manifest = prepare_budget(expiry(ledger._read(reserved)["reserved_at"]))
            request = released_question(history, manifest, slot)
            path = inbox / f"{slot}.input.json"
            if not os.path.lexists(path):
                # La sesión y el expediente ya están autorizados. No aceptar una
                # segunda fuente para el literal, el historial o el destinatario.
                plan = dict(observer_sha256=manifest["sha256"], slot=slot,
                            review_sha256=digest(history[-1]["terminal"]),
                            request_sha256=digest(request), budget=ledger.document["operation_types"]["observer"])
                body = dict(permission_sha256=config["approved_permission"], slot=slot,
                            history_sha256=digest(history), request=request, material=dict(
                                profile="observer-session", input_sha256=digest(request), plan_sha256=digest(plan)))
                fixed_file(path, canonical_bytes({**body, "sha256":digest(body)}) + b"\n")
        delivery = trusted(stage["id"], "input")
        must(delivery["history_sha256"] == digest(history), "PGX_MISSING_PARENTS")
        if reviewed and stage["kind"] == "observer":
            must(delivery["request"] == request and delivery["material"]["input_sha256"] == digest(request),
                 "PGX_QUESTION_SCOPE_DIVERGENT")
        if stage["kind"] == "review":
            review_input(delivery, history, fixed)
            review_approval(delivery, expiry(ledger.approval["expires_at"]))
        return delivery["material"]

    def closures(request):
        key = digest(request)
        path = protected_directory(config["operations"], custodian_uid) / f"{key}.review.json"
        descriptor = decode(bounded_file(path, custodian_uid))
        return ReviewClosures(**spec["review_client"], descriptor=descriptor, key=key,
                              session_id=ledger.document["session_id"], authority=config["approved_permission"],
                              custody=ledger.custody_sha256)

    def released_question(history, manifest, slot):
        from src.tfg_phase0.factorial_observer import validate_request

        review = history[-1]
        prior = trusted(review["operation"]["slot_id"], "input")
        fixed = ledger.document["fixed_inputs"]
        previous = review_input(prior, history[:-1], fixed)
        _, reserved, _ = ledger._files(prior["slot"])
        evidence = reviewed_evidence(closures(previous), prior, history[:-1], fixed,
                                     reservation_sha256=ledger._read(reserved)["sha256"])
        scope = prior["scope"]
        must(evidence["status"] == "ADMITTED_AND_RELEASED"
             and all(review["terminal"][k] == v for k,v in evidence.items())
             and prior["history_sha256"] == digest(history[:-1])
             and prior["material"]["input_sha256"] == review["operation"]["input_sha256"]
             and prior["material"]["plan_sha256"] == review["operation"]["native_plan_sha256"]
             and prior["slot"].endswith("-" + slot.split("-")[-1]),
             "PGX_REVIEW_DIVERGENT")
        identifier = purpose.query_for(manifest, fixed)
        request = dict(query_id=identifier, description=scope["description_initial"],
                       prior_turns=scope["previous_turns"], question=dict(
                           round=int(slot[-1]), question=scope["projection"]["main_question"], clarifications=[]))
        must(manifest["document_bindings"][identifier] == sha256(request["description"].encode()).hexdigest()
             and digest(request["question"]) == history[-2]["terminal"]["output_sha256"],
             "PGX_QUESTION_SCOPE_DIVERGENT")
        validate_request(request)
        if slot == "observer-q1" and "prior_request_sha256" in spec:
            must(digest(request) == spec["prior_request_sha256"], "PGX_QUESTION_SCOPE_DIVERGENT")
        return request

    def verify(issued, reserved):
        if visual:
            delivery = trusted(issued["operation"]["slot_id"], "input")
            return verify_visual_order(issued, reserved, delivery, inbox, spec["review_client"])
        if runner is not None and issued["dispatch"] is not None:
            slot = issued["operation"]["slot_id"]
            delivery = trusted(slot, "input")
            must(digest(ledger._history(slot)) == delivery["history_sha256"], "PGX_MISSING_PARENTS")
            result = read_native_result(issued, reserved, delivery, runner=runner, supervisor=spec["review_client"],
                                        profile_sha256=ledger.document["fixed_inputs"]["dialogue_profile"],
                                        project=project)
            if os.path.lexists(inbox / f"{slot}.verified.json"):
                signed = trusted(slot, "verified")
                must(signed["issued_sha256"] == issued["sha256"] and signed["reservation_sha256"] == reserved["sha256"]
                     and (signed["evidence"], signed["dispatch_receipt"]) == result,
                     "PGX_DERIVATION_RELEASE_UNVERIFIED")
            return result
        slot = issued["operation"]["slot_id"]
        result = None
        if continuous and issued["material"]["profile"] in ("panel-cpu", "handoff-cpu"):
            stage, = [s for s in ledger.document["stage_order"] if s["id"] == slot]
            return flow.finish_cpu(issued, reserved, trusted(slot, "input"), stage,
                                   ledger._history(slot), ledger, runner, inbox)
        if issued["material"]["profile"] == "independent-review":
            delivery = trusted(slot, "input")
            history = ledger._history(slot)
            must(delivery["material"] == issued["material"] and digest(history) == delivery["history_sha256"],
                 "PGX_DERIVATION_INPUT_DIVERGENT")
            request = review_input(delivery, history, ledger.document["fixed_inputs"])
            try:
                ready = decode(bounded_file(inbox / f"{slot}.ready.json", custodian_uid))
            except FileNotFoundError:
                # Si se interrumpió la publicación, supply reconstruirá el mismo aviso.
                raise PendingEvidence from None
            must(ready == dict(reservation_sha256=reserved["sha256"], issued_sha256=issued["sha256"],
                               request=request, budget=issued["operation"]["budget"]), "PGX_REVIEW_DIVERGENT")
            result = reviewed_evidence(closures(request), delivery, history, ledger.document["fixed_inputs"],
                                       reservation_sha256=reserved["sha256"])
            # El doble cierre acreditado basta. Una certificación adicional ya presente
            # debe coincidir y no puede sustituir la lectura del supervisor.
            if not os.path.lexists(inbox / f"{slot}.verified.json"):
                return result, None
        observing = reviewed and issued["material"]["profile"] == "observer-session"
        paired_result = None
        if observing:
            delivery = trusted(slot, "input")
            history = ledger._history(slot)
            must(delivery["material"] == issued["material"] and digest(history) == delivery["history_sha256"],
                 "PGX_DERIVATION_INPUT_DIVERGENT")
            must(digest(delivery["request"]) == issued["operation"]["input_sha256"],
                 "PGX_QUESTION_SCOPE_DIVERGENT")
            if paired:
                paired_result = observation_closure(inbox, spec["observer"], issued["operation"],
                                                    history, delivery["request"], trajectory=ledger.document)
                if not os.path.lexists(inbox / f"{slot}.verified.json"):
                    verify_observation(inbox, issued["operation"], history, delivery["request"], paired_result,
                                       observer_sha256=ledger.document["fixed_inputs"]["observer_manifest"])
                    return paired_result["evidence"], None
        receipt = trusted(slot, "verified")
        must(receipt["reservation_sha256"] == reserved["sha256"]
             and receipt["issued_sha256"] == issued["sha256"], "PGX_DERIVATION_RELEASE_UNVERIFIED")
        if result is not None:
            must(receipt["dispatch_receipt"] is None and result == receipt["evidence"], "PGX_REVIEW_DIVERGENT")
        if observing:
            must(paired_result is None or all(receipt.get(k) == v for k,v in paired_result.items()),
                 "PGX_OBSERVER_RECEIPT_DIVERGENT")
            verify_observation(inbox, issued["operation"], history, delivery["request"], receipt,
                               observer_sha256=ledger.document["fixed_inputs"]["observer_manifest"])
        return receipt["evidence"], receipt["dispatch_receipt"]

    ledger = _ledger({**config, "slot": None, "envelope": None}, custodian_uid, materialize)
    if reviewed:
        from src.tfg_phase0.pgx_reviewed_trajectory import (
            register_review, review_approval, review_input, reviewed_evidence,
        )
        from src.tfg_phase0.pgx_supervisor_client import ReviewClosures

        must(ledger.document["contract"] == REVIEWED_CONTRACT
             and spec["review_client"].keys() == {"state", "outbox", "supervisor_uid"}, "PGX_PROFILE_DISABLED")
    elif control:
        must(ledger.document["contract"] == CONTROL_CONTRACT, "PGX_PROFILE_DISABLED")
    elif visual:
        must(ledger.document["contract"] == REFINEMENT_CONTRACT
             and ledger.document["stage_order"][0]["kind"] == "vlm", "PGX_PROFILE_DISABLED")
    else:
        must(ledger.document["contract"] in {"atlas-development-trajectory-scope-candidate/v2", REFINEMENT_CONTRACT},
             "PGX_PROFILE_DISABLED")
    ledger.verify_result = verify
    issuer = SessionIssuer(ledger, config["operations"], permission_sha256=config["approved_permission"],
                           issuer_sha256=spec["issuer_sha256"])

    if revoke_sha256 is not None:
        issuer.revoke(revoke_sha256, grants=spec["observer"]["grants"]
                      if ledger.document["contract"] not in (REFINEMENT_CONTRACT, CONTROL_CONTRACT) else None)
        return {"status": "REVOKED", "permission_sha256": issuer.permission}

    mounts = None
    if "native_mounts" in spec:
        from scripts.pgx_materialize_operation_mount import OperationMounts

        binding = spec["native_mounts"]
        must(binding.keys() == {"path", "sha256"} and config["packet_uid"] != custodian_uid
             and ledger.document["contract"] in (REVIEWED_CONTRACT, REFINEMENT_CONTRACT, CONTROL_CONTRACT),
             "PGX_MOUNT_CONFIGURATION_DIVERGENT")
        mounts = OperationMounts(Path(binding["path"]), binding["sha256"],
                                 publisher_uid=custodian_uid, packet_uid=config["packet_uid"])
        must(mounts.packets == Path(config["packets"]), "PGX_MOUNT_CONFIGURATION_DIVERGENT")

    if runner is not None:
        from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection
        from src.tfg_phase0.expansion_profile import ExpansionProfile, MADRID_PROFILE_SHA256

        from src.tfg_phase0.development_dialogue_profile import ENVIRONMENT, read_profile

        base = Path(__file__).resolve().parents[1]
        seal = ledger.document["fixed_inputs"]["dialogue_profile"]
        if purpose.CAMPAIGN:
            from src.tfg_phase0.pgx_campaign import read_campaign_profile
            read_campaign_profile(base, expected=seal, environment=ENVIRONMENT)
        else:
            must(read_profile(base, expected=seal, environment=ENVIRONMENT).get("pgx_scope") == "development_only",
                 "PGX_PROFILE_DISABLED")
        must(config["packet_uid"] == 1000 and (paired or control), "PGX_PROFILE_DISABLED")
        profile = ExpansionProfile(base, base/"fases/03_catalogo/perfil-madrid-20261014.json", MADRID_PROFILE_SHA256)
        project = ReleasedProjection(profile, require_cpu=True)
        if continuous:
            fixed = ledger.document["fixed_inputs"]
            must(digest(runner["assets"]) == fixed["native_assets"]
                 and (control or digest(runner["assets"]["dq_runtime"]) == fixed["dq_runtime"]
                      and digest(spec["operator_work"]) == fixed["operator_work"])
                 and fixed["native_scope"] == digest(native_scope(ledger.document, spec["issuer_sha256"],
                                                                  mounts.configuration_sha256)),
                 "PGX_DERIVATION_AUTHORITY_DIVERGENT")

    def send(slot, issued, reserved):
        if purpose.CAMPAIGN:
            check_campaign(slot)
        delivery = trusted(slot, "input")
        history = ledger._history(slot)
        must(delivery["material"] == issued["material"] and digest(history) == delivery["history_sha256"],
             "PGX_DERIVATION_INPUT_DIVERGENT")
        observing = issued["material"]["profile"] == "observer-session"
        if observing or (reviewed and slot == "qwen-e0"):
            observer = spec["observer"]
            outbox = protected_directory(observer["envelopes"], custodian_uid)
            initial = ledger.document["stage_order"][0]["id"]
            _, initial_file, _ = ledger._files(initial)
            start = expiry(ledger._read(initial_file)["reserved_at"])
            if reviewed:
                stop, manifest = prepare_budget(start)
            else:
                stop = min(expiry(ledger.approval["expires_at"]),
                           start + timedelta(seconds=ledger.document["limits"]["schedule_stop_after_s"]))
        if issued["dispatch"] is not None:
            publish({**config, "slot": slot, "envelope": delivery["envelope"]}, custodian_uid=custodian_uid)
        elif issued["material"]["profile"] == "independent-review":
            request = review_input(delivery, history, ledger.document["fixed_inputs"])
            payload = review_approval(delivery, expiry(ledger.approval["expires_at"]))
            if payload is not None:
                must(datetime.now(timezone.utc) < expiry(delivery["review_approval"]["expires_at"]),
                     "PGX_TRAJECTORY_WINDOW_EXPIRED")
            generation = delivery["record"]["terminal"]["telemetry"]["supervisor_terminal"]
            register_review(issuer.root, issued, reserved, request, generation, ledger.custody_sha256)
            fixed_file(inbox / f"{slot}.ready.json", canonical_bytes({
                "reservation_sha256": reserved["sha256"], "issued_sha256": issued["sha256"],
                "request": request, "budget": issued["operation"]["budget"]}))
        elif observing:
            operation = issued["operation"]
            if reviewed:
                # Volver a cotejar el dictamen incluso si se reinició entre revisión y publicación.
                must(delivery["request"] == released_question(history, manifest, slot),
                     "PGX_QUESTION_SCOPE_DIVERGENT")
            question = history[-2 if reviewed else -1]["terminal"]
            envelope = authorize_question(observer["grants"], operation, question,
                                          approval=ledger.approval, request=delivery["request"],
                                          observer_sha256=observer["sha256"], expires_at=stop.isoformat())
            fixed_file(outbox / f"{operation['session_id']}-{slot}.json", canonical_bytes(envelope))
        else:
            must(issued["material"]["profile"] in {"panel-cpu", "handoff-cpu"}, "PGX_PROFILE_DISABLED")
            fixed_file(inbox / f"{slot}.ready.json", canonical_bytes({
                "reservation_sha256": reserved["sha256"], "issued_sha256": issued["sha256"]}))

    if purpose.CAMPAIGN:
        from time import sleep

        def wait(seconds):
            check_campaign(None)
            sleep(seconds)

        result = issuer.supply(send, wait=wait)
    else:
        result = issuer.supply(send)
    if paired and result["status"] == "SETTLED":
        # Solo el emisor conserva el compromiso. El informe del proceso sigue siendo agregado.
        seal = observer_commitment(ledger, inbox, spec["observer"])
        ledger._write(ledger.state / "observer.commitment.json",
                      dict(permission_sha256=issuer.permission, expected_sha256=seal))
    if continuous and result["status"] == "SETTLED" and ledger.document.get("variant", "V05") not in ("V01","V05"):
        # La propuesta necesita un permiso de una sola etapa emitido por separado.
        proposal = flow.next_refinement(ledger, runner, supervisor=spec["review_client"],
                                        bindings=Path(config["bindings"]), inbox=inbox)
        target = ledger.state / "refinement.proposal.json"
        if proposal is not None:
            flow.put(target, proposal)
        else:
            must(not os.path.lexists(target), "PGX_HANDOFF_DIVERGENT")
    # Agotar los intentos también termina la rama. El resultado del emisor
    # conserva el motivo exacto. Los otros dos roles solo necesitan el aviso de cierre.
    exhausted = reviewed and result["status"] in {
        "PGX_MEMORY_RECOVERY_EXHAUSTED", "PGX_QUESTION_ATTEMPTS_EXHAUSTED",
    }
    if exhausted or (result["status"] == "TERMINAL_VETO" and (reviewed or control)):
        # Ambos lectores esperan trabajo del mismo emisor. El ejecutor solo
        # tiene acceso a los permisos, nunca al buzón privado del productor.
        publish_veto(inbox, ledger.document, ledger.approval, result["slot"])
        if continuous:
            publish_veto(Path(config["bindings"]), ledger.document, ledger.approval, result["slot"], by_session=True)
    return result


def publish_veto(inbox, document, permission, slot, *, by_session=False):
    must(valid_session(document["session_id"]) and slot in {row["id"] for row in document["stage_order"]}
         and permission["manifest_sha256"] == digest(document)
         and document["session_id"] == permission["session_id"]
         and permission["approved"] is True, "PGX_DERIVATION_AUTHORITY_DIVERGENT")
    stop = dict(status="TERMINAL_VETO", slot=slot, session_id=document["session_id"],
                permission_sha256=digest(permission))
    # Solo el directorio de permisos puede compartirse entre distintas sesiones.
    name = f"{document['session_id']}.terminal-veto.json" if by_session else "terminal-veto.json"
    fixed_file(inbox / name, canonical_bytes({**stop, "sha256":digest(stop)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--derive-sha256", help="Sello canónico externo del lote revisado del custodio")
    mode.add_argument("--session-sha256", help="Sello externo de la ventana privada del custodio")
    parser.add_argument("--revoke-sha256", help="Huella del acta de revocación de la sesión")
    args = parser.parse_args()
    if args.revoke_sha256 is not None and not args.session_sha256:
        parser.error("--revoke-sha256 requiere --session-sha256")
    must(os.getuid() == os.geteuid() == 0, "PGX_CUSTODIAN_REQUIRED")
    os.umask(0o027)
    config = decode(bounded_file(args.config, 0))
    if args.session_sha256 is not None:
        if config["contract"] == purpose.DIALOGUE_SUPPLY:
            must(config["review_client"]["supervisor_uid"] == 1000, "PGX_INVALID_PEER")
        print(json.dumps(supply(config, custodian_uid=0, expected_sha256=args.session_sha256,
                                revoke_sha256=args.revoke_sha256)))
        return
    if args.derive_sha256 is not None:
        ticket = advance(config, custodian_uid=0, expected_sha256=args.derive_sha256)
    else:
        ticket = publish(config, custodian_uid=0)
    print(json.dumps({"operation_sha256": ticket["operation_sha256"], "published": True}))


if __name__ == "__main__":
    main()
