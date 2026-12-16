"""Recibos opacos de un observador simulado, sin referencia geográfica."""
from hashlib import sha256
from uuid import uuid4

import pytest

from src.tfg_phase0.factorial_observer import digest, PROTOCOL, UNKNOWN
from src.tfg_phase0.factorial_observer_receipts import verify_exchange, verify_persisted
from src.tfg_phase0.pgx_observer_session import operation_sha256


def exchange():
    account = "Estoy en un paseo delante de una fuente."
    request = dict(query_id="H31", description=account, prior_turns=[],
                   question=dict(round=1, question="¿De qué color es la fuente?", clarifications=[]))
    env = dict(request=request, session_id=str(uuid4()), authorization_sha256="b"*64, question_terminal_sha256="c"*64)
    manifest = dict(protocol=PROTOCOL, custody_only=False, runner_uid=994, observer_uid=995,
                    model="simulado", document_bindings={"H31":sha256(account.encode()).hexdigest()})
    manifest["sha256"] = digest(manifest)
    result = dict(session_id=env["session_id"], operation_sha256=operation_sha256(env), answer=UNKNOWN,
                  prompt_version=PROTOCOL, request_sha256=digest(request), receipt_sha256="e"*64, cached=False,
                  model=None, elapsed_seconds=0.1, observer_sha256=manifest["sha256"])
    receipt = dict(source=PROTOCOL, session_id=env["session_id"], variant="D1-O0-V0", request=request,
                   request_sha256=digest(request), pgx_envelope_sha256=digest(env), result=result, exchange_seconds=0.12)
    return env, manifest, {**receipt,"sha256":digest(receipt)}


def verify(env, manifest, receipt):
    return verify_persisted(receipt,env,manifest,origin_variant="D1-O0-V0", answer=UNKNOWN)


def test_native_and_resumed_answer_refer_to_same_session():
    env, manifest, receipt = exchange()
    assert verify(env,manifest,receipt) == verify_exchange(env,receipt["result"],manifest)


@pytest.mark.parametrize("where,name,replacement", [
    ("receipt","session_id",str(uuid4())), ("receipt","variant","D1-O1-V0"),
    ("receipt","pgx_envelope_sha256","5"*64), ("receipt","exchange_seconds",-0.5),
    ("manifest","custody_only",True), ("manifest","runner_uid",995), ("manifest","document_bindings",{}),
    ("result","session_id",str(uuid4())), ("result","receipt_sha256",False), ("result","operation_sha256","a"*64),
    ("result","observer_sha256","4"*64), ("result","request_sha256","9"*64), ("result","model","otro"),
    ("result","prompt_version","antiguo"), ("result","cached",1), ("result","elapsed_seconds",-1),
    ("result","evidence",[]), ("result","answer","Otra respuesta"),
    ("env","question_terminal_sha256","f"*64), ("env","authorization_sha256","5"*64),
])
def test_local_reserialization_cannot_replace_linkage(where,name,replacement):
    env, manifest, receipt = exchange()
    {"env":env,"manifest":manifest,"result":receipt["result"],"receipt":receipt}[where][name] = replacement
    receipt["sha256"] = digest({k:v for k,v in receipt.items() if k != "sha256"})
    with pytest.raises(ValueError):
        verify(env,manifest,receipt)


@pytest.mark.parametrize("answer", ["Celda_11", "ranking 3", "Referencia GPS", "   ", "a"*2401])
def test_non_public_contents_never_reach_dialogue(answer):
    env, manifest, receipt = exchange()
    with pytest.raises(ValueError):
        verify_exchange(env,{**receipt["result"],"answer":answer},manifest)


@pytest.mark.parametrize("channel", ["description", "history", "question", "answer", "clarification", "result"])
@pytest.mark.parametrize("private", ["H49", "coordenadas del candidato", "tile_secreto", "40.1234"])
def test_public_boundary_precedes_dispatch_and_includes_history(channel, private):
    env, manifest, receipt = exchange()
    request = env["request"]
    if channel == "result":
        with pytest.raises(ValueError):
            verify_exchange(env, {**receipt["result"], "answer":private}, manifest)
        return
    request["prior_turns"] = [{**request["question"], "answer":"No lo sé."}]
    request["question"] = dict(question="¿Cuántos árboles ves?", round=2, clarifications=[])
    if channel == "description":
        request["description"] = private
    elif channel == "history":
        request["prior_turns"][0]["question"] = private
    elif channel == "answer":
        request["prior_turns"][0]["answer"] = private
    elif channel == "question":
        request["question"]["question"] = private
    else:
        request["question"]["clarifications"] = [private]
    with pytest.raises(ValueError):
        operation_sha256(env)
