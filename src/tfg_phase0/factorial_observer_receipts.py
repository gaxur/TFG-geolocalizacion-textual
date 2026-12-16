"""Verifica proyecciones públicas del observador PGX sin acceder a custodia."""
from hashlib import sha256
from math import isfinite

from .factorial_observer import PROTOCOL, PUBLIC_RESPONSE, SEALED_ID, UNKNOWN, digest, fields, public_text
from .pgx_observer_session import operation_sha256


def verify_exchange(envelope, result, manifest):
    """Coteja la respuesta inicial o guardada sin gastar otro permiso."""
    key = operation_sha256(envelope)
    request = envelope["request"]
    fields(result, PUBLIC_RESPONSE | {"session_id", "operation_sha256"})
    elapsed = result["elapsed_seconds"]
    if "grant_publisher_uid" in manifest:
        issuer = manifest["grant_publisher_uid"]
        if type(issuer) is not int or issuer < 0 or issuer in {manifest["runner_uid"], manifest["observer_uid"]}:
            raise ValueError("Identidad del emisor del permiso incompatible")
    if (manifest["protocol"] != PROTOCOL or manifest["custody_only"] is not False
            or any(type(manifest[k]) is not int or manifest[k] <= 0 for k in ("runner_uid","observer_uid"))
            or manifest["runner_uid"] == manifest["observer_uid"]
            or manifest["sha256"] != digest({k:v for k,v in manifest.items() if k != "sha256"})
            or result["prompt_version"] != PROTOCOL
            or result["observer_sha256"] != manifest["sha256"]
            or result["session_id"] != envelope["session_id"]
            or result["operation_sha256"] != key or result["request_sha256"] != digest(request)
            or not isinstance(result["receipt_sha256"], str) or not SEALED_ID.fullmatch(result["receipt_sha256"])
            or type(result["cached"]) is not bool
            or type(elapsed) not in (int, float) or not isfinite(elapsed) or elapsed < 0
            or result["model"] is None and result["answer"] != UNKNOWN
            or result["model"] is not None and result["model"] != manifest["model"]
            or manifest["document_bindings"].get(request["query_id"]) != sha256(
                request["description"].encode()).hexdigest()):
        raise ValueError("El recibo no corresponde a la sesión y al observador")
    public_text(result["answer"])
    return key


def verify_persisted(receipt, envelope, manifest, *, origin_variant, answer):
    """El prefijo sigue ligado al terminal original, incluso tras retirar el sobre."""
    fields(receipt, {"source", "session_id", "variant", "request", "request_sha256",
                     "pgx_envelope_sha256", "result", "exchange_seconds", "sha256"})
    request = envelope["request"]
    if (receipt["sha256"] != digest({k:v for k,v in receipt.items() if k != "sha256"})
            or receipt["source"] != PROTOCOL or receipt["session_id"] != envelope["session_id"]
            or receipt["variant"] != origin_variant or receipt["request"] != request
            or receipt["request_sha256"] != digest(request)
            or receipt["pgx_envelope_sha256"] != digest(envelope)
            or type(receipt["exchange_seconds"]) not in (int, float)
            or not isfinite(receipt["exchange_seconds"]) or receipt["exchange_seconds"] < 0
            or receipt["result"]["answer"] != answer):
        raise ValueError("Divergencia en el historial del observador")
    return verify_exchange(envelope, receipt["result"], manifest)
