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


def review_in_custody(archive, manifest, entries, *, variant, expected_sha256):
    """Verifica el compromiso conjunto ya recibido por un canal de custodia.

    La salida no incluye preguntas, respuestas, documentos, huellas por caso
    ni datos de identidad. Ante un fallo no se expone el registro privado.
    """
    try:
        _check(isinstance(entries, list) and len(entries) == 3)
        _check(digest({"observer_sha256": manifest["sha256"], "variant": variant,
                       "exchanges": entries}) == expected_sha256)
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
        _check(all(len(group) == 3 for group in seen.values()))
    except (ValueError, KeyError, TypeError, OSError, ObserverFailure, OverflowError):
        raise ValueError("No se pudo conciliar el historial del observador") from None
    return dict(matched=3, complete_abstentions=abstentions, grants_checked=3,
                model_calls=0, issued_authorizations=0, dispatch_allowed=False,
                authenticates_grant_time=False, certifies_custody=False, certifies_b11=False)


def review_included_usage(archive, manifest, entries, *, variant, expected_sha256):
    """Coste agregado de tres respuestas nuevas bajo custodia, sin consultar la cuenta.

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
    tokens_in = tokens_out = measured = 0
    generation = exchange = 0.0
    first = last = None
    try:
        for item in entries:
            receipt = item["receipt"]
            result = receipt["result"]
            _check(result["cached"] is False and result["model"] is not None)
            operation = result["operation_sha256"]
            row = read(result["request_sha256"] + ".result.json")
            _check(row["sha256"] == result["receipt_sha256"])
            counts = _validate_codex_usage(row["usage"])
            tokens_in += counts["input_tokens"]
            tokens_out += counts["output_tokens"]
            generation += result["elapsed_seconds"]
            exchange += receipt["exchange_seconds"]
            released = read(operation + ".released.json")
            fields(released, {"operation_sha256", "observer_sha256", "response_sha256", "sha256"})
            _check(released["operation_sha256"] == operation and released["observer_sha256"] == manifest["sha256"]
                   and released["response_sha256"] == digest({k:v for k,v in result.items() if k != "cached"}))
            quota = read(operation + ".quota.json")
            fields(quota, {"operation_sha256", "before", "after", "status", "sha256"})
            started = datetime.fromisoformat(row["date"])
            _check(quota["operation_sha256"] == operation
                   and reading(quota["before"], 1) <= started < datetime.fromisoformat(item["grant"]["expires_at"]))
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
    return dict(**audit, new_responses=3, input_tokens=tokens_in, output_tokens=tokens_out,
                generation_seconds=generation, exchange_seconds=exchange, measured_after=measured,
                remaining_before=first, remaining_after=last)
