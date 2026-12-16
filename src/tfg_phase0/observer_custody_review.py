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
