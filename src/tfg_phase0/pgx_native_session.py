"""Relación entre la sesión Atlas y los identificadores de los puertos nativos."""

from .pgx_supervisor_dispatch import must, valid_session


def bound_native_session(profile, expected, session_id):
    native_session = expected.get("session_id")
    operation_id = expected.get("operation_id")
    must(valid_session(session_id) and valid_session(operation_id), "PGX_NATIVE_SESSION_DIVERGENT")
    iterative = f"dq-iterative-{session_id}"
    component = expected.get("component")
    if profile == "qwen-text":
        aligned = component == "qwen" and native_session == iterative
    elif profile == "ct2l-text":
        aligned = component == "crosstext2loc" and native_session in (session_id, iterative)
    elif profile == "dq-question":
        payload = expected.get("input")
        aligned = (component == "dq_pilot" and native_session == f"dq-dev-b-flexible-{operation_id}"
                   and isinstance(payload, dict) and payload.get("pgx_session_id") == session_id)
    else:
        aligned = False
    must(aligned, "PGX_NATIVE_SESSION_DIVERGENT")
    return native_session
