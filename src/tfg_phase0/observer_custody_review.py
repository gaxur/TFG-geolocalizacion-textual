"""Contraste retrospectivo del observador, exclusivo del lado de custodia.

El custodio aporta el archivo ya validado, el manifiesto esperado y las
proyecciones comprobadas por el supervisor. No se conectan sockets, ni se
autorizan operaciones, ni se abren expedientes desde el ejecutor factorial.
"""
from datetime import datetime
from pathlib import Path
from hashlib import sha256

from . import pgx_observer_session as session
from .factorial_observer import UNKNOWN, ObserverFailure, digest, fields
from .factorial_observer_receipts import verify_persisted


def _check(rule):
    if not rule:
        raise ValueError("El historial no corresponde a la revisión de custodia")


def _check_manifest(archive, manifest):
    expected = {**archive.manifest, "parent_sha256": archive.manifest["sha256"],
                "session_binding_sha256": sha256(Path(session.__file__).read_bytes()).hexdigest(),
                "grant_publisher_uid": manifest["grant_publisher_uid"], "custody_only": False}
    del expected["sha256"]
    _check(manifest == {**expected, "sha256": digest(expected)})
    _check(archive.manifest["sha256"] == digest({k: v for k,v in archive.manifest.items() if k != "sha256"}))


def _verify_grant_projection(grant, key, manifest):
    fields(grant, session.GRANT)
    expiry = datetime.fromisoformat(grant["expires_at"])
    _check(expiry.tzinfo is not None and grant["operation_sha256"] == key
           and grant["observer_sha256"] == manifest["sha256"]
           and grant["sha256"] == digest({k: v for k,v in grant.items() if k != "sha256"}))
    # Es una revisión de proyecciones pasadas. Solo el servicio en vivo puede
    # acreditar que la concesión era vigente cuando se recibió la solicitud.


def verify_campaign_check(proof, grant):
    """Primera comprobación local del permiso. No prueba la hora de generación."""
    fields(proof, {"operation_sha256", "grant_sha256", "checked_at", "sha256"})
    checked = datetime.fromisoformat(proof["checked_at"])
    _check(proof["sha256"] == digest({k: v for k, v in proof.items() if k != "sha256"})
           and proof["operation_sha256"] == grant["operation_sha256"]
           and proof["grant_sha256"] == grant["sha256"]
           and checked.tzinfo is not None and checked < datetime.fromisoformat(grant["expires_at"]))


def campaign_commitment(observer_sha256, variant, entries, *, session_id, permission_sha256):
    # Incluso el diálogo sin turnos pertenece a una única sesión y permiso.
    return digest(dict(observer_sha256=observer_sha256, variant=variant, exchanges=entries,
                       session_id=session_id, permission_sha256=permission_sha256))


def review_campaign_exchanges(archive, manifest, entries, *, variant, expected_sha256,
                              session_id, permission_sha256, completed_rounds):
    """Recibe el número de turnos del traspaso conciliado por el emisor, nunca de la caché."""
    from .pgx_campaign import check_observer
    from .pgx_supervisor_dispatch import valid_session, valid_sha
    from .factorial_observer import private_read

    check_observer(manifest)
    _check(type(completed_rounds) is int and 0 <= completed_rounds <= 3
           and variant in ("D1-O0-V0", "D1-O1-V0", "D1-O0-V1", "D1-O1-V1")
           and valid_session(session_id) and valid_sha(permission_sha256)
           and isinstance(entries, list) and len(entries) == completed_rounds
           and campaign_commitment(manifest["sha256"], variant, entries, session_id=session_id,
                                   permission_sha256=permission_sha256) == expected_sha256)
    exchanges = []
    for item in entries:
        fields(item, {"envelope", "grant", "receipt", "check"})
        envelope = item["envelope"]
        _check(envelope["session_id"] == session_id and envelope["authorization_sha256"] == permission_sha256)
        key = session.operation_sha256(envelope)
        verify_campaign_check(item["check"], item["grant"])
        _check(private_read(archive.cache / (key + ".checked.json")) == item["check"])
        exchanges.append({k: item[k] for k in ("envelope", "grant", "receipt")})
    return _review(archive, manifest, exchanges, variant, completed_rounds)


def review_in_custody(archive, manifest, entries, *, variant, expected_sha256):
    """Verifica el compromiso conjunto ya recibido por un canal de custodia.

    La salida no incluye preguntas, respuestas, documentos, huellas por caso
    ni datos de identidad. Ante un fallo no se expone el registro privado.
    """
    _check(isinstance(entries, list) and len(entries) == 3)
    _check(digest({"observer_sha256": manifest["sha256"], "variant": variant,
                   "exchanges": entries}) == expected_sha256)
    return _review(archive, manifest, entries, variant, 3)


def _review(archive, manifest, entries, variant, count):
    try:
        _check_manifest(archive, manifest)
        history, original = [], None
        seen = {"operation": set(), "terminal": set(), "receipt": set(), "grant": set()}
        abstentions = 0
        for item in entries:
            fields(item, {"envelope", "grant", "receipt"})
            envelope, grant, receipt = item["envelope"], item["grant"], item["receipt"]
            request = envelope["request"]
            identity = (envelope["session_id"], request["query_id"], request["description"])
            if original is None:
                original = identity
            _check(identity == original and request["prior_turns"] == history)
            public = receipt["result"]
            operation = verify_persisted(receipt, envelope, manifest, origin_variant=variant, answer=public["answer"])
            _verify_grant_projection(grant, operation, manifest)
            seen["operation"].add(operation)
            seen["terminal"].add(envelope["question_terminal_sha256"])
            seen["grant"].add(grant["sha256"])
            seen["receipt"].add(public["receipt_sha256"])
            doc = archive.documents[request["query_id"]]
            _check(doc["description"] == request["description"])
            checked = archive._checked_answer(request, doc, cached=True)
            _check(checked["observer_sha256"] == manifest["parent_sha256"])
            # cached es propio del intercambio, la respuesta privada no prueba
            # si se devolvió en vivo o se reabrió. Es una marca del recibo público.
            _check(public == {**checked, "cached": public["cached"], "observer_sha256": manifest["sha256"],
                              "operation_sha256": operation, "session_id": envelope["session_id"]})
            history.append({**request["question"], "answer": checked["answer"]})
            abstentions += int(checked["answer"] == UNKNOWN)
        _check(all(len(group) == count for group in seen.values()))
    except (ValueError, KeyError, TypeError, OSError, ObserverFailure, OverflowError):
        raise ValueError("No se pudo conciliar el historial del observador") from None
    return dict(matched=count, complete_abstentions=abstentions, grants_checked=count,
                model_calls=0, issued_authorizations=0, dispatch_allowed=False,
                authenticates_grant_time=False, certifies_custody=False, certifies_b11=False)


def review_included_usage(archive, manifest, entries, *, variant, expected_sha256, previous_first=None,
                          previous_cached_first=None):
    """Coste de tres respuestas bajo custodia sin consultar la cuenta.

    Si se reabrió Q1, el custodio aporta el intercambio de origen. Se contrastan
    las liberaciones y la cuota de la generación original una sola vez.
    La entrega intermedia, si la hubo, necesita su concesión y su propio recibo.

    El recibo público vincula los tokens del resultado privado. Las lecturas de
    saldo son observaciones de la cuenta entera y no se atribuyen a una llamada.
    """
    import os
    from .factorial_observer import _validate_codex_usage
    from .pgx_observer_dispatch import _role_receipt
    from .pgx_operational_registry import PendingEvidence

    def read(name):
        row = _role_receipt(archive.cache, name, os.geteuid())
        _check(row["sha256"] == digest({k: v for k, v in row.items() if k != "sha256"}))
        return row

    def reading(row, minimum):
        fields(row, {"at", "remaining"})
        balance = row["remaining"]
        _check(isinstance(balance, dict) and balance and set(balance) <= {"codex/primary", "codex/secondary"}
               and all(type(v) is int and minimum <= v <= 100 for v in balance.values()))
        return datetime.fromisoformat(row["at"])

    audit = review_in_custody(archive, manifest, entries, variant=variant, expected_sha256=expected_sha256)
    def verify_release(result):
        key = result["operation_sha256"]
        released = read(key + ".released.json")
        fields(released, {"operation_sha256", "observer_sha256", "response_sha256", "sha256"})
        _check(released["operation_sha256"] == key and released["observer_sha256"] == manifest["sha256"]
               and released["response_sha256"] == digest({k: v for k, v in result.items() if k != "cached"}))

    tokens_in = tokens_out = measured = 0
    original_in = original_out = 0
    original_seconds = 0.0
    generation = exchange = 0.0
    first = last = None
    try:
        _check(previous_cached_first is None or previous_first is not None)
        for n, item in enumerate(entries):
            receipt = item["receipt"]
            result = receipt["result"]
            verify_release(result)
            inherited = n == 0 and previous_first is not None
            if inherited:
                fields(previous_first, {"envelope", "grant", "receipt"})
                old, grant = previous_first["envelope"], previous_first["grant"]
                origin = previous_first["receipt"]
                _check(result["cached"] is True and old["session_id"] != result["session_id"]
                       and old["request"] == item["envelope"]["request"]
                       and old["authorization_sha256"] != item["envelope"]["authorization_sha256"])
                key = verify_persisted(origin, old, manifest, origin_variant=variant, answer=result["answer"])
                _verify_grant_projection(grant, key, manifest)
                _check(origin["result"] == dict(result, session_id=old["session_id"], operation_sha256=key, cached=False)
                       and not os.path.lexists(archive.cache / (result["operation_sha256"] + ".quota.json")))
                if previous_cached_first is not None:
                    fields(previous_cached_first, {"envelope", "grant", "receipt"})
                    middle = previous_cached_first["envelope"]
                    replay = previous_cached_first["receipt"]
                    _check(middle["request"] == old["request"] and all(
                        len({old[field], middle[field], item["envelope"][field]}) == 3
                        for field in ("session_id", "authorization_sha256")))
                    cached_key = verify_persisted(replay, middle, manifest, origin_variant=variant, answer=result["answer"])
                    _verify_grant_projection(previous_cached_first["grant"], cached_key, manifest)
                    _check(replay["result"] == dict(result, session_id=middle["session_id"], operation_sha256=cached_key)
                           and not os.path.lexists(archive.cache / (cached_key + ".quota.json")))
                    verify_release(replay["result"])
                result = origin["result"]
                verify_release(result)
            else:
                grant = item["grant"]
            _check(result["cached"] is False and result["model"] is not None)
            operation = result["operation_sha256"]
            row = read(result["request_sha256"] + ".result.json")
            _check(row["sha256"] == result["receipt_sha256"])
            counts = _validate_codex_usage(row["usage"])
            tokens_in += counts["input_tokens"]
            tokens_out += counts["output_tokens"]
            generation += result["elapsed_seconds"]
            exchange += receipt["exchange_seconds"]
            if inherited:
                original_in, original_out, original_seconds = tokens_in, tokens_out, generation
            quota = read(operation + ".quota.json")
            fields(quota, {"operation_sha256", "before", "after", "status", "sha256"})
            started = datetime.fromisoformat(row["date"])
            _check(quota["operation_sha256"] == operation
                   and reading(quota["before"], 1) <= started < datetime.fromisoformat(grant["expires_at"]))
            if first is None:
                first = quota["before"]["remaining"]
            last = None
            if quota["status"] == "measured":
                _check(started <= reading(quota["after"], 0))
                last = quota["after"]["remaining"]
                measured += 1
            else:
                _check(quota["after"] is None and quota["status"] in {"insufficient_time", "unverified"})
    except (ValueError, KeyError, TypeError, OSError, AttributeError, OverflowError, PendingEvidence):
        raise ValueError("No se pudo conciliar el consumo del observador") from None
    cached = int(previous_first is not None)
    return dict(**audit, new_responses=3-cached, inherited_responses=cached,
                previous_cached_deliveries=int(previous_cached_first is not None),
                input_tokens=tokens_in, output_tokens=tokens_out,
                new_input_tokens=tokens_in-original_in, new_output_tokens=tokens_out-original_out,
                new_generation_seconds=generation-original_seconds,
                generation_seconds=generation, exchange_seconds=exchange, measured_after=measured,
                remaining_before=first, remaining_after=last)
