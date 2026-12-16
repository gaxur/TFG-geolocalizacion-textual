"""Relación entre la sesión Atlas y los identificadores de los puertos nativos."""

from uuid import NAMESPACE_URL, uuid5

from .pgx_supervisor_dispatch import must, valid_session, valid_sha


def visual_operation_id(batch_sha256):
    must(valid_sha(batch_sha256), "PGX_NATIVE_VISUAL_BATCH_DIVERGENT")
    return str(uuid5(NAMESPACE_URL, f"urn:atlas-tfg:vlm-batch:{batch_sha256}"))


def bound_native_session(profile, expected, session_id):
    native_session = expected.get("session_id")
    operation_id = expected.get("operation_id")
    must(valid_session(session_id) and valid_session(operation_id), "PGX_NATIVE_SESSION_DIVERGENT")
    iterative = f"dq-iterative-{session_id}"
    component = expected.get("component")
    if profile == "qwen-text":
        aligned = (component == "qwen" and native_session == iterative
                   and "f53_static_cache" not in expected and "f53_independent_runtime" not in expected)
    elif profile == "ct2l-text":
        aligned = component == "crosstext2loc" and native_session in (session_id, iterative)
    elif profile == "dq-question":
        payload = expected.get("input")
        aligned = (component == "dq_pilot" and native_session == f"dq-dev-b-flexible-{operation_id}"
                   and isinstance(payload, dict) and payload.get("pgx_session_id") == session_id)
    elif profile == "f53-extraction":
        aligned = (component == "qwen" and native_session == iterative
                   and expected.get("stage") in {"E0", "E1", "E2", "E3"}
                   and isinstance(expected.get("f53_independent_runtime"), dict)
                   and isinstance(expected.get("f53_static_cache"), dict))
    elif profile == "vlm-batch":
        payload = expected.get("input")
        aligned = (component == "qwen3_vl_final" and native_session == iterative
                   and expected.get("stage") in {"E0", "E1", "E2", "E3"}
                   and isinstance(payload, dict) and valid_session(payload.get("parent_operation_id"))
                   and valid_sha(payload.get("operation_input_sha256"))
                   and operation_id == visual_operation_id(payload.get("batch_sha256")))
    else:
        aligned = False
    must(aligned, "PGX_NATIVE_SESSION_DIVERGENT")
    return native_session
