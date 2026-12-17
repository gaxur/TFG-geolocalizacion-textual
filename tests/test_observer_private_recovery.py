"""Recuperación sin GT. El expediente se crea en tmp_path con material de prueba."""
import json
from hashlib import sha256

import pytest

from src.tfg_phase0.factorial_observer import (
    UNKNOWN, ObservationArchive, ObserverFailure, digest, private_read,
)
from src.tfg_phase0.factorial_observer_receipts import verify_exchange
from tests.test_factorial_observer_receipts import exchange
from tests.test_factorial_runtime_adapter import DESCRIPTION, archive_fixture


def fixture(tmp_path, *, empty=False):
    root, config = archive_fixture(tmp_path)
    if empty:
        dossier = root / "dossiers/fixture.json"
        doc = json.loads(dossier.read_bytes())
        doc["statements"] = []
        raw = json.dumps(doc).encode()
        dossier.write_bytes(raw)
        (root / "index.json").write_text(json.dumps({"fixture": sha256(raw).hexdigest()}))
    calls = []

    def generate(body, assets):
        calls.append(body)
        assert not assets and not set(body) & {"observer_reference", "candidates", "query_id"}
        return {"selected": ["s1"], "unconfirmed": [1] if len(body["current_questions"]) > 1 else []}, None

    archive = ObservationArchive(root, config, generate)
    archive.require_verified_history = True
    question = {"round": 1, "question": "¿De qué color es la puerta?", "clarifications": ["¿Pone un nombre?"]}
    return archive, calls, dict(query_id="fixture", description=DESCRIPTION, question=question, prior_turns=[])


def continuation(request, answer):
    turn = {**request["question"], "answer": answer}
    return {**request, "prior_turns": [*request["prior_turns"], turn],
            "question": {**request["question"], "round": turn["round"] + 1}}


def reseal(path, **edits):
    row = private_read(path)
    del row["sha256"]
    row.update(edits)
    path.write_text(json.dumps({**row, "sha256": digest(row)}))


def test_history_verified_on_call_and_resume_including_abstentions(tmp_path):
    archive, calls, request = fixture(tmp_path)
    for count in range(1, 4):
        response = archive.answer(request)
        assert response["answer"] == "Veo una puerta verde. " + UNKNOWN
        assert response["cached"] is False
        assert archive.answer(request) == {**response, "cached": True}
        assert len(calls) == count
        request = continuation(request, response["answer"])
    assert len(list(archive.cache.glob("*.attempt.json"))) == 3


def test_absence_of_statements_only_emits_fixed_abstention(tmp_path):
    archive, calls, request = fixture(tmp_path, empty=True)
    for _ in range(3):
        value = archive.answer(request)
        assert value["answer"] == UNKNOWN and value["model"] is None
        assert archive.answer(request)["cached"]
        request = continuation(request, UNKNOWN)
    assert not calls and not list(archive.cache.glob("*.attempt.json"))


@pytest.mark.parametrize("name,value", [
    ("answer", "Otra respuesta."), ("selected_statement_ids", []), ("selected_statement_ids", ["s2"]),
    ("selected_statement_ids", ["s1", "s1"]), ("support_evidence_ids", []), ("evidence", []),
    ("unconfirmed", None), ("unconfirmed", []), ("unconfirmed", ["¿Pone un nombre?"]*2),
    ("unconfirmed", ["¿Otra pregunta?"]), ("observer_sha256", "9"*64), ("request_sha256", "8"*64),
    ("prompt_sha256", "2"*64), ("prompt_version", "test"), ("request", {}), ("model", None),
    ("date", "2026-01-01"), ("elapsed_seconds", -1), ("elapsed_seconds", True), ("privado", True),
    ("error", "texto ajeno al protocolo"),
])
def test_local_reseal_of_private_record_never_triggers_regeneration(tmp_path, name, value):
    archive, calls, request = fixture(tmp_path)
    first = archive.answer(request)
    later = continuation(request, first["answer"])
    path, = archive.cache.glob("*.result.json")
    reseal(path, **{name: value})
    for item in (request, later):
        with pytest.raises(ObserverFailure, match="OBSERVER_PRIVATE_RECEIPT_MISMATCH"):
            archive.answer(item)
    assert len(calls) == 1


@pytest.mark.parametrize("choice", ["different_history", "absent", "attempt", "interrupted", "hardlink", "symlink"])
def test_failed_recovery_is_terminal_for_that_request(tmp_path, choice):
    archive, calls, request = fixture(tmp_path)
    answer = archive.answer(request)["answer"]
    path, = archive.cache.glob("*.result.json")
    later = continuation(request, answer)
    if choice == "different_history":
        later["prior_turns"][0]["answer"] = UNKNOWN
    elif choice == "absent":
        path.unlink()
    elif choice == "attempt":
        attempt, = archive.cache.glob("*.attempt.json")
        reseal(attempt, request_sha256="e"*64)
    elif choice == "interrupted":
        path.unlink()
        later = request
    elif choice == "symlink":
        target = path.rename(tmp_path / "other.json")
        path.symlink_to(target)
    else:
        (tmp_path / "alias").hardlink_to(path)
    with pytest.raises(ObserverFailure):
        archive.answer(later)
    assert len(calls) == 1 and len(list(archive.cache.glob("*.attempt.json"))) == 1


def test_no_model_cannot_return_nonempty_support():
    env, manifest, receipt = exchange()
    with pytest.raises(ValueError):
        verify_exchange(env, {**receipt["result"], "answer": "Veo una puerta verde."}, manifest)


@pytest.mark.parametrize("uid", [994, 995, False, -1])
def test_grant_identity_cannot_coincide_with_runner_or_observer(uid):
    env, manifest, receipt = exchange()
    manifest.update(grant_publisher_uid=uid)
    manifest.pop("sha256")
    manifest["sha256"] = digest(manifest)
    with pytest.raises(ValueError):
        verify_exchange(env, {**receipt["result"], "observer_sha256": manifest["sha256"]}, manifest)


def test_field_record_changed_before_call_never_spends_quota(tmp_path):
    archive, calls, request = fixture(tmp_path)
    (archive.root / "record.txt").write_text("Una ficha distinta")
    with pytest.raises(ValueError, match="huella"):
        archive.answer(request)
    assert not calls and not list(archive.cache.glob("*.attempt.json"))


def test_codex_transport_three_questions_with_restart_and_local_aliases(tmp_path, monkeypatch):
    """El doble del CLI solo responde con ordinales. No acredita llamadas reales."""
    from pathlib import Path
    from types import SimpleNamespace
    from src.tfg_phase0 import factorial_observer as obs

    archive, _, request = fixture(tmp_path)
    model = object.__new__(obs.CodexGeneration)
    model.config, model.binary, model.env = archive.config, Path("codex-fixture"), {}
    calls = []

    def generate(argv, **kwargs):
        assert argv[1] == "exec" and argv[-1] == "-" and "--ephemeral" in argv
        assert "--ignore-user-config" in argv and "--ignore-rules" in argv
        assert 'forced_login_method="chatgpt"' in argv and 'cli_auth_credentials_store="file"' in argv
        assert "shell_tool" in argv and 'web_search="disabled"' in argv
        assert "apps" in argv and argv[argv.index("apps") - 1] == "--disable"
        assert "--image" not in argv and kwargs["env"] == {}
        context = json.loads(kwargs["input"].removeprefix(obs.PROMPT))
        assert not {"query_id", "observer_reference", "candidates", "session_id"} & context.keys()
        assert context["statements"] == {"E1": "Veo una puerta verde."}
        assert set(context["evidence_dates_by_statement"]) == {"E1"}
        assert all(secret not in kwargs["input"] for secret in ('"s1"', "obs-1", "record.txt", "40.41001"))
        assert len(context["prior_turns"]) == len(calls)
        calls.append(context)
        choice = ({"selected": ["E1"], "unconfirmed": [1]} if len(calls) == 1
                  else {"selected": [], "unconfirmed": [0]})
        Path(argv[argv.index("--output-last-message") + 1]).write_text(json.dumps(choice))
        return SimpleNamespace(stdout='{"type":"turn.started"}\n'
                               '{"type":"item.completed","item":{"type":"agent_message"}}\n'
                               '{"type":"turn.completed","usage":{"input_tokens":17,"output_tokens":5}}\n')

    monkeypatch.setattr(obs.subprocess, "run", generate)
    for index, question in enumerate(["¿De qué color es la puerta?", "¿Qué material tiene?", "¿Qué forma tiene?"]):
        request["question"]["question"] = question
        if index:
            request["question"]["clarifications"] = []
        archive = ObservationArchive(archive.root, archive.config, model)
        archive.require_verified_history = True
        outcome = archive.answer(request)
        assert outcome["answer"] == ("Veo una puerta verde. " if not index else "") + UNKNOWN
        resumed = ObservationArchive(archive.root, archive.config, model)
        resumed.require_verified_history = True
        assert resumed.answer(request) == dict(outcome, cached=True)
        request = continuation(request, outcome["answer"])
    assert len(calls) == len(list(archive.cache.glob("*.attempt.json"))) == 3
    assert len(list(archive.cache.glob("*.result.json"))) == 3


@pytest.mark.parametrize("event", [
    {"type": "turn.started"}, {"type": "thread.started"},
    {"type": "item.started", "item": {"type": "command_execution"}},
    {"type": "item.completed", "item": {"type": "mcp_tool_call"}},
    {"type": "turn.failed"}, {"type": "error"}, {"type": "turn.completed", "usage": {}},
    {"type": "turn.completed", "usage": {"input_tokens": True, "output_tokens": 2}},
    {"type": "turn.completed", "usage": {"input_tokens": 40, "output_tokens": 2}},
])
def test_codex_rejects_tools_errors_and_second_completion(event):
    from src.tfg_phase0.factorial_observer import _codex_usage

    good = {"type": "turn.completed", "usage": {"input_tokens": 34, "output_tokens": 6}}
    with pytest.raises(ValueError):
        _codex_usage('{"type":"turn.started"}\n{"type":"item.completed","item":{"type":"agent_message"}}\n'
                     + json.dumps(event) + "\n" + json.dumps(good))


@pytest.mark.parametrize("prefix", ["", '{"type":"turn.started"}\n'])
def test_codex_requires_complete_message_before_accounting(prefix):
    from src.tfg_phase0.factorial_observer import _codex_usage

    with pytest.raises(ValueError):
        _codex_usage(prefix + '{"type":"turn.completed","usage":{"input_tokens":34,"output_tokens":6}}')


def test_wrong_binary_or_identity_never_starts_cli(tmp_path, monkeypatch):
    from scripts import run_pgx_session_observer as pgx
    from src.tfg_phase0 import factorial_observer as obs

    binary = tmp_path / "codex"
    binary.write_bytes(b"fixture")
    monkeypatch.setattr(obs.subprocess, "check_output", lambda *a, **kw: pytest.fail("CLI sin verificar"))
    with pytest.raises(ValueError, match="Huella"):
        obs.CodexGeneration(binary, {"cli_sha256": "0" * 64})
    with pytest.raises(ValueError, match="custodia"):
        pgx.check_operational_context(binary, {})


@pytest.mark.parametrize("where", ["description", "statement"])
@pytest.mark.parametrize("secret", ["H38", "40.41001, -3.70002", "ranking top-10"])
def test_development_rejects_reserved_literals_before_call(where, secret):
    from scripts.run_pgx_session_observer import BoundDevelopmentArchive

    archive = object.__new__(BoundDevelopmentArchive)
    archive.production = False
    archive.config = {"max_image_bytes": 100}
    archive._asset = lambda *a: b""
    doc = {"query_id": "obs-1", "description": "Veo una puerta.", "orientation_degrees": None,
           "evidence": [{"id": "img-1", "kind": "field_record", "path": "record.txt",
                         "sha256": "0" * 64, "source": "ficha", "date": "2026-11-30",
                         "authorized_for_codex": True}],
           "statements": [{"id": "s1", "literal": "Puerta verde.", "evidence_ids": ["img-1"],
                           "verified_by": "custodia"}]}
    archive._validate_dossier(doc, "obs-1")
    if where == "description":
        doc["description"] = secret
    else:
        doc["statements"][0]["literal"] = secret
    with pytest.raises(ValueError, match="privilegiados"):
        archive._validate_dossier(doc, "obs-1")


def test_usage_keeps_only_counts():
    from src.tfg_phase0.factorial_observer import _codex_usage

    def parse(**extra):
        usage = {"input_tokens": 40, "output_tokens": 7, **extra}
        return _codex_usage('\n'.join(map(json.dumps, [
            {"type": "turn.started"}, {"type": "item.completed", "item": {"type": "agent_message"}},
            {"type": "turn.completed", "usage": usage}])))

    assert parse(cached_input_tokens=31, private="omitido") == {
        "input_tokens": 40, "output_tokens": 7, "cached_input_tokens": 31}
    for invalid in (-1, True, 41):
        with pytest.raises(ValueError):
            parse(cached_input_tokens=invalid)


@pytest.mark.parametrize("event", ["revoked", "replaced", "budget", "success", "photo", "photo-offline"])
def test_quota_wait_and_grant_rechecked_before_expenditure(tmp_path, monkeypatch, event):
    from datetime import datetime, timedelta, timezone
    import os
    from scripts import run_pgx_session_observer as dev
    from src.tfg_phase0 import pgx_observer_session as session
    from src.tfg_phase0.factorial_observer import private_write

    uid = os.geteuid()
    root, config = archive_fixture(tmp_path)
    config["runner_uid"] = uid + 1
    dossier = root / "dossiers/fixture.json"
    doc = json.loads(dossier.read_bytes())
    doc.pop("observer_reference")
    photo = event.startswith("photo")
    if photo:
        from PIL import Image
        image = root / "scene.jpg"
        Image.new("RGB", (30, 30), "green").save(image)
        doc["evidence"][0].update(kind="photo", path=image.name, sha256=sha256(image.read_bytes()).hexdigest())
        config.update(max_calls=3, max_images=1, timeout_seconds=60, runner_uid=994)
    dossier.write_text(json.dumps(doc))
    (root / "index.json").write_text(json.dumps({"fixture": sha256(dossier.read_bytes()).hexdigest()}))
    grants = tmp_path / "grants"
    grants.mkdir(mode=0o750)
    calls, windows = [], []

    def generate(context, images):
        calls.append(True)
        return {"selected": ["s1"], "unconfirmed": []}, None

    if photo:
        archive = dev.BoundPhotoArchive(root, config, generate, grants=grants, publisher_uid=uid)
        archive.manifest["observer_uid"] = 995
        archive.manifest["sha256"] = digest({k:v for k,v in archive.manifest.items() if k != "sha256"})
    else:
        archive = dev.BoundDevelopmentArchive(root, config, generate, grants=grants, publisher_uid=uid)
    with monkeypatch.context() as patch:
        patch.setattr(os, "geteuid", lambda: uid + 2)
        service = (dev.PhotoSession if photo else session.SessionBoundArchive)(archive, grants, uid, custody_only=False)
    request = dict(query_id="fixture", description=DESCRIPTION, prior_turns=[],
                   question=dict(round=1, question="¿De qué color es la puerta?", clarifications=[]))
    envelope = dict(request=request, session_id="00000000-0000-4000-8000-000000000001",
                    authorization_sha256="1"*64, question_terminal_sha256="2"*64)
    key = session.operation_sha256(envelope)
    now = datetime.now(timezone.utc)
    expiry = (now + timedelta(minutes=5)).isoformat()
    budget = grants / (archive.manifest["sha256"] + ".budget.json")
    private_write(budget, dict(contract="atlas-observer-included-only/v1",
                  observer_sha256=archive.manifest["sha256"], confirmed_at=now.isoformat(),
                  expires_at=expiry, maximum_calls=config["max_calls"],
                  additional_spend_allowed=False, proof_sha256="b"*64))
    path = grants / (key + ".json")
    grant = dict(operation_sha256=key, observer_sha256=service.manifest["sha256"], expires_at=expiry)
    private_write(path, grant)

    def check():
        windows.append(True)
        if event == "photo-offline" and len(windows) == 2:
            raise TimeoutError
        if event == "revoked":
            (grants / ("1"*64 + ".revoked")).touch()
        elif event == "replaced":
            path.unlink()
            private_write(path, {**grant, "expires_at": (now + timedelta(hours=1)).isoformat()})
        elif event == "budget":
            budget.unlink()
        return {"codex/primary": {"remaining_percent": 70}}

    monkeypatch.setattr(dev, "read_account_windows", check)
    if event == "success" or photo:
        result = service.answer(envelope)
        assert not result["cached"] and service.answer(envelope) == dict(result, cached=True)
        assert len(calls) == 1
        if photo:
            quota = private_read(archive.cache / (key + ".quota.json"))
            assert quota["before"]["remaining"] == {"codex/primary": 70}
            assert quota["status"] == ("measured" if event == "photo" else "unverified")
            assert (quota["after"] is None) == (event == "photo-offline")
            marker = private_read(archive.cache / (key + ".released.json"))
            assert set(marker) == {"operation_sha256", "observer_sha256", "response_sha256", "sha256"}
            assert marker["response_sha256"] == digest({k:v for k,v in result.items() if k != "cached"})
    else:
        reason = "BUDGET_UNVERIFIED" if event == "budget" else "SESSION_NOT_AUTHORIZED"
        with pytest.raises(ObserverFailure, match=reason):
            service.answer(envelope)
        assert not calls and not list(archive.cache.glob("*.attempt.json"))
    assert len(windows) == (2 if photo else 1)


def test_disabled_host_notice_is_exact_once_before_turn():
    from src.tfg_phase0.factorial_observer import DISABLED_HOST_NOTICE, _codex_usage
    start = {"type": "thread.started"}
    usage = {"input_tokens": 19, "output_tokens": 8}
    turn = [{"type": "turn.started"}, {"type": "item.completed", "item": {"type": "agent_message"}},
            {"type": "turn.completed", "usage": usage}]

    def read(items):
        return _codex_usage("\n".join(map(json.dumps, items)))

    notice = DISABLED_HOST_NOTICE
    assert read([start, notice, *turn]) == usage
    for sequence in ([notice, *turn], [start, notice, notice, *turn], [start, *turn[:1], notice, *turn[1:]],
                     [start, dict(notice, item=dict(notice["item"], message="other")), *turn],
                     [start, notice, *turn[:-1]], [start, *turn, notice]):
        with pytest.raises(ValueError):
            read(sequence)
