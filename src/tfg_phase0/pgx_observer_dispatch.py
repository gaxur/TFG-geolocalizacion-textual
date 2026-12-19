"""Publicación de permisos del observador desde una pregunta admitida."""

import os
from pathlib import Path
import stat
import tempfile

from . import pgx_purpose as purpose
from .append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
from .factorial_observer import ACCOUNT_QUOTA_CHECK_SECONDS, PROTOCOL, observer_work_timeout, read_observer_json
from .pgx_observer_session import included_budget_sha256, operation_sha256
from .pgx_supervisor_dispatch import Denied, bounded_file, digest, expiry, must, valid_session, valid_sha


def publish_development_budget(inbox, grants, *, fixed, observer_sha256, deadline, timeout):
    """Entrada histórica, reservada al contrato de desarrollo."""
    must(not purpose.CAMPAIGN, "PGX_PROFILE_DISABLED")
    return publish_observer_budget(inbox, grants, fixed=fixed, observer_sha256=observer_sha256,
                                   deadline=deadline, timeout=timeout)


def publish_observer_budget(inbox, grants, *, fixed, observer_sha256, deadline, timeout):
    """El mismo permiso de cuenta cubre varias sesiones. Cada pregunta exige su concesión."""
    from .pgx_operational_registry import protected_directory

    uid = os.geteuid()
    inbox, grants = protected_directory(inbox, uid), protected_directory(grants, uid)
    try:
        manifest = read_observer_json(bounded_file(inbox / "observer.manifest.json", uid))
        receipt = read_observer_json(bounded_file(inbox / "observer.budget.json", uid))
        parent = manifest["parent_sha256"]
        calls = manifest["max_calls"]
        expected = included_budget_sha256(receipt, parent_sha256=parent, max_calls=calls)
        if purpose.CAMPAIGN:
            from .pgx_campaign import check_observer
            check_observer(manifest)
            purpose.query_for(manifest, fixed)
        valid = (
            valid_sha(parent) and manifest["protocol"] == PROTOCOL and manifest["custody_only"] is False
            and manifest["partition"] == purpose.PARTITION and type(manifest["documents"]) is int
            and manifest["documents"] == len(manifest["document_bindings"]) == (50 if purpose.CAMPAIGN else 1)
            and type(manifest["grant_publisher_uid"]) is int and manifest["grant_publisher_uid"] == uid
            and manifest["runner_uid"] == 994 and manifest["observer_uid"] == 995
            and type(calls) is int and (calls == 600 if purpose.CAMPAIGN else 3 <= calls <= 6)
            and manifest["quota_check_timeout_seconds"] == ACCOUNT_QUOTA_CHECK_SECONDS
            and observer_work_timeout(manifest) <= timeout
            and digest({k: v for k, v in manifest.items() if k != "sha256"})
            == manifest["sha256"] == observer_sha256 == fixed["observer_manifest"]
            and expected == fixed["observer_budget"] and expiry(receipt["expires_at"]) >= deadline
        )
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        raise Denied("PGX_OBSERVER_BUDGET_UNVERIFIED") from error
    must(valid, "PGX_OBSERVER_BUDGET_UNVERIFIED")
    fixed_file(grants / (parent + ".budget.json"), canonical_bytes(receipt) + b"\n")
    return manifest


def question_envelope(operation, question_receipt, request):
    return {"session_id": operation["session_id"], "authorization_sha256": operation["authorization_sha256"],
            "question_terminal_sha256": question_receipt["native_terminal_sha256"], "request": request}


def _role_receipt(folder, name, uid):
    """Leer una salida de un rol sin resolver enlaces ni abrir el resto del expediente."""
    from .pgx_operational_registry import PendingEvidence

    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    must(folder.is_absolute() and ".." not in folder.parts and Path(name).name == name,
         "PGX_UNTRUSTED_ARTIFACT")
    fd = os.open("/", flags)
    try:
        for part in folder.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        directory = os.fstat(fd)
        must(directory.st_uid == uid and not directory.st_mode & 0o022, "PGX_UNTRUSTED_ARTIFACT")
        with os.fdopen(os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb") as stream:
            info = os.fstat(stream.fileno())
            must(stat.S_ISREG(info.st_mode) and info.st_uid == uid and info.st_nlink == 1
                 and not info.st_mode & 0o077 and info.st_size <= 64 * 1024, "PGX_UNTRUSTED_ARTIFACT")
            raw = stream.read(64 * 1024 + 1)
            must(len(raw) == info.st_size, "PGX_UNTRUSTED_ARTIFACT")
    except FileNotFoundError:
        raise PendingEvidence from None
    finally:
        os.close(fd)
    return read_observer_json(raw)


def _checked_observation(inbox, observer, operation, history, request, trajectory):
    from .factorial_observer_receipts import verify_persisted
    from .observer_custody_review import _verify_grant_projection
    from .pgx_operational_registry import protected_directory
    from .pgx_trajectory_scope import DIALOGUE_MODULES, reviewed_variant

    # Solo la trayectoria autorizada puede determinar el brazo, nunca el recibo del runner.
    modules = DIALOGUE_MODULES[reviewed_variant(trajectory)]
    origin = f"D1-O{int(modules['osm'])}-V{int(modules['vlm'])}"
    must(operation["trajectory_sha256"] == digest(trajectory)
         and trajectory["session_id"] == operation["session_id"], "PGX_OBSERVER_RECEIPT_DIVERGENT")
    manifest = read_observer_json(bounded_file(inbox / "observer.manifest.json", os.geteuid()))
    must(manifest["sha256"] == observer["sha256"] and manifest["runner_uid"] == 994
         and manifest["observer_uid"] == 995 and manifest["grant_publisher_uid"] == os.geteuid()
         and manifest["partition"] == purpose.PARTITION and valid_sha(manifest["parent_sha256"])
         and valid_session(operation["session_id"]) and operation["slot_id"] in
         {"observer-q1", "observer-q2", "observer-q3"}, "PGX_OBSERVER_RECEIPT_DIVERGENT")
    if purpose.CAMPAIGN:
        from .pgx_campaign import check_observer
        check_observer(manifest)
        must(request["query_id"] == purpose.query_for(manifest, trajectory["fixed_inputs"]),
             "PGX_OBSERVER_RECEIPT_DIVERGENT")
    envelope = question_envelope(operation, history[-2]["terminal"], request)
    key = operation_sha256(envelope)
    grants = protected_directory(observer["grants"], os.geteuid())
    grant = read_observer_json(bounded_file(grants / (key + ".json"), os.geteuid()))
    _verify_grant_projection(grant, key, manifest)
    slot = grants / f"{operation['session_id']}-{operation['slot_id']}.json"
    must(read_observer_json(bounded_file(slot, os.geteuid())) == {
        "child_sha256": digest(operation), "grant_sha256": grant["sha256"],
    }, "PGX_OBSERVER_RECEIPT_DIVERGENT")
    folder = Path(observer["answer_receipts"]) / operation["session_id"]
    receipt = _role_receipt(folder, "Q" + operation["slot_id"][-1] + ".json", manifest["runner_uid"])
    cache = Path(observer["release_cache"]) / manifest["parent_sha256"]
    release = _role_receipt(cache, key + ".released.json", manifest["observer_uid"])
    try:
        result = receipt["result"]
        verify_persisted(receipt, envelope, manifest, origin_variant=origin, answer=result["answer"])
        expected = dict(operation_sha256=key, observer_sha256=manifest["sha256"],
                        response_sha256=digest({k:v for k,v in result.items() if k != "cached"}))
        must(release == {**expected, "sha256":digest(expected)}, "PGX_OBSERVER_RECEIPT_DIVERGENT")
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise Denied("PGX_OBSERVER_RECEIPT_DIVERGENT") from error
    evidence = dict(status="ADMITTED_AND_RELEASED",
                    output_sha256=digest({**request["question"], "answer":result["answer"]}),
                    validated_decision_sha256=receipt["sha256"], native_terminal_sha256=result["receipt_sha256"],
                    release_sha256=release["sha256"])
    closure = dict(observer_result=result, evidence=evidence, dispatch_receipt=None)
    exchange = dict(envelope=envelope, grant=grant, receipt=receipt)
    if purpose.CAMPAIGN:
        from .observer_custody_review import verify_campaign_check
        proof = _role_receipt(cache, key + ".checked.json", manifest["observer_uid"])
        try:
            verify_campaign_check(proof, grant)
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise Denied("PGX_OBSERVER_RECEIPT_DIVERGENT") from error
        exchange["check"] = proof
    return closure, exchange


def observation_closure(inbox, observer, operation, history, request, *, trajectory):
    """Cotejar la entrega de UID 995 con la respuesta persistida por UID 994."""
    closure, _ = _checked_observation(inbox, observer, operation, history, request, trajectory)
    return closure


def observer_commitment(ledger, inbox, observer):
    """Reconstruir el compromiso privado del emisor sin acceder al archivo del observador."""
    from .pgx_operational_registry import protected_directory
    from .pgx_trajectory_scope import terminal

    uid = os.geteuid()
    envelopes = protected_directory(observer["envelopes"], uid)
    history = ledger._history("handoff")
    exchanges = []
    denied = "PGX_OBSERVER_RECEIPT_DIVERGENT"
    issued, reserved, handoff = map(ledger._read, ledger._files("handoff"))
    must(issued and reserved and handoff and issued["sha256"] == reserved["issued_sha256"]
         and reserved["sha256"] == handoff["reservation_sha256"]
         and handoff["terminal"]["child_sha256"] == digest(issued["operation"])
         and handoff["terminal"]["status"] == "ADMITTED_AND_RELEASED"
         and observer["sha256"] == ledger.document["fixed_inputs"]["observer_manifest"], denied)
    for index, row in enumerate(history):
        operation = row["operation"]
        slot = operation["slot_id"]
        if not slot.startswith("observer-"):
            continue
        must(slot == f"observer-q{len(exchanges)+1}" and index >= 2
             and operation["authorization_sha256"] == digest(ledger.approval), denied)
        published = envelopes / f"{operation['session_id']}-{slot}.json"
        envelope = read_observer_json(bounded_file(published, uid))
        must(digest(envelope["request"]) == operation["input_sha256"], denied)
        closure, exchange = _checked_observation(
            inbox, observer, operation, history[:index], envelope["request"], ledger.document,
        )
        must(envelope == exchange["envelope"]
             and terminal(operation, **closure["evidence"]) == row["terminal"], denied)
        exchanges.append(exchange)
    if purpose.CAMPAIGN:
        from .pgx_trajectory_scope import DIALOGUE_MODULES, reviewed_variant

        count = len(exchanges)
        # El libro determina las dependencias del traspaso, incluso cuando
        # tres rechazos dejan la sesión sin ninguna pregunta al observador.
        stage = next(s for s in ledger.stages() if s["id"] == "handoff")
        must(count <= 3 and stage["requires"][:2] == [f"ct2l-e{count}", f"qwen-e{count}"]
             and (count == 3 or len(stage["requires"]) == 6), denied)
        modules = DIALOGUE_MODULES[reviewed_variant(ledger.document)]
        variant = f"D1-O{int(modules['osm'])}-V{int(modules['vlm'])}"
        from .observer_custody_review import campaign_commitment
        return campaign_commitment(observer["sha256"], variant, exchanges,
                                   session_id=ledger.document["session_id"], permission_sha256=digest(ledger.approval))
    must(len(exchanges) == 3, denied)
    variant = exchanges[0]["receipt"]["variant"]
    return digest(dict(observer_sha256=observer["sha256"], variant=variant, exchanges=exchanges))


def verify_observation(inbox, operation, history, request, receipt, *, observer_sha256):
    """Liga el cierre v3 al recibo público sin releer el archivo privado ni gastar otro permiso."""
    from .factorial_observer_receipts import verify_exchange

    evidence = receipt["evidence"]
    if evidence["status"] == "TERMINAL_VETO":
        return
    try:
        manifest = read_observer_json(bounded_file(inbox / "observer.manifest.json", os.geteuid()))
        envelope = question_envelope(operation, history[-2]["terminal"], request)
        result = receipt["observer_result"]
        verify_exchange(envelope, result, manifest)
        valid = (manifest["sha256"] == observer_sha256 and digest(request) == operation["input_sha256"]
                 and evidence["status"] == "ADMITTED_AND_RELEASED"
                 and evidence["native_terminal_sha256"] == result["receipt_sha256"]
                 and evidence["output_sha256"] == digest({**request["question"], "answer": result["answer"]}))
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        raise Denied("PGX_OBSERVER_RECEIPT_DIVERGENT") from error
    must(valid, "PGX_OBSERVER_RECEIPT_DIVERGENT")


def authorize_question(grant_root, operation, question_receipt, *, approval, request, observer_sha256, expires_at):
    """Liga una pregunta y una sola respuesta al terminal anterior del coordinador."""
    must(valid_sha(observer_sha256) and valid_session(operation["session_id"])
         and approval["approved"] is True and digest(approval) == operation["authorization_sha256"]
         and approval["session_id"] == operation["session_id"]
         and expiry(expires_at) <= expiry(approval["expires_at"])
         and operation["slot_id"] in {"observer-q1", "observer-q2", "observer-q3"}
         and question_receipt["status"] == "ADMITTED_AND_RELEASED"
         and digest(question_receipt) in operation["ordered_parent_receipt_sha256s"],
         "PGX_QUESTION_NOT_RELEASED")
    question = request["question"]
    must(digest(question) == question_receipt["output_sha256"]
         and question["round"] == int(operation["slot_id"][-1])
         and len(question["clarifications"]) <= operation["budget"]["max_clarifications"]
         and digest(request) == operation["input_sha256"], "PGX_QUESTION_SCOPE_DIVERGENT")
    envelope = question_envelope(operation, question_receipt, request)
    key = operation_sha256(envelope)
    body = {"operation_sha256": key, "observer_sha256": observer_sha256, "expires_at": expires_at}
    grant = {**body, "sha256": digest(body)}
    root = Path(grant_root)
    info = root.lstat()
    must(root.is_absolute() and root.resolve(strict=True) == root and info.st_uid == os.geteuid()
         and info.st_mode & 0o2000 and not info.st_mode & 0o027, "PGX_UNTRUSTED_GRANTS")
    target = root / (key + ".json")
    # Una segunda traducción de la misma ranura no puede emitir otro permiso.
    slot = root / f"{operation['session_id']}-{operation['slot_id']}.json"
    with checkpoint_writer_lock(root / "questions"):
        reserve = canonical_bytes({"child_sha256": digest(operation), "grant_sha256": grant["sha256"]}) + b"\n"
        fixed_file(slot, reserve)
        fixed_file(target, canonical_bytes(grant) + b"\n")
    return envelope


def fixed_file(path, payload, *, limit=64 * 1024):
    must(len(payload) <= limit, "PGX_CONTROL_FILE_OVERSIZED")
    if path.exists():
        must(bounded_file(path, os.geteuid(), limit=limit) == payload, "PGX_QUESTION_SLOT_ALREADY_USED")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent) as stream:
        os.fchmod(stream.fileno(), 0o640)
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
        os.link(stream.name, path)
        fd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
