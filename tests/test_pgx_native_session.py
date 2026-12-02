import pytest

from src.tfg_phase0.pgx_native_session import bound_native_session
from src.tfg_phase0.pgx_supervisor_dispatch import Denied


SESSION = "694fa4d1-b02c-44d8-86c6-33e9b08feef4"
OPERATION = "7c78a79b-584a-4278-9d99-a05623f85597"


@pytest.mark.parametrize("profile,component,native_session", [
    ("qwen-text", "qwen", f"dq-iterative-{SESSION}"),
    ("ct2l-text", "crosstext2loc", f"dq-iterative-{SESSION}"),
    ("ct2l-text", "crosstext2loc", SESSION),
    ("dq-question", "dq_pilot", f"dq-dev-b-flexible-{OPERATION}"),
])
def test_native_session_is_tied_to_registry_and_profile(profile, component, native_session):
    expected = {"operation_id": OPERATION, "session_id": native_session, "component": component,
                "input": {"pgx_session_id": SESSION}}
    assert bound_native_session(profile, expected, SESSION) == native_session
    with pytest.raises(Denied, match="PGX_NATIVE_SESSION_DIVERGENT"):
        bound_native_session(profile, expected, OPERATION)
    with pytest.raises(Denied, match="PGX_NATIVE_SESSION_DIVERGENT"):
        bound_native_session(profile, {**expected, "component": "foreign"}, SESSION)
