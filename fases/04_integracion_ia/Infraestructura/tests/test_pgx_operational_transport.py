from importlib import import_module
import asyncio
from contextlib import asynccontextmanager
import errno
from hashlib import sha256
import json
import multiprocessing
import os
from pathlib import Path
import socket
import subprocess
from threading import Event, Thread
from time import monotonic, sleep
from types import SimpleNamespace
from uuid import uuid4
from urllib.parse import parse_qs, urlsplit

import pytest

from backend.atlas_api import dialogue_pgx
from backend.atlas_api.dialogue_sessions import DialogueSessions, public
from scripts.pgx_probe_operational_channels import reject_socket_channel
from scripts import run_factorial_runtime
from src.tfg_phase0 import dq_recovery_policy
from src.tfg_phase0 import pgx_container_inventory as inventory
from src.tfg_phase0.pgx_observer_session import SessionObserverClient
from src.tfg_phase0.pgx_supervisor_dispatch import digest

examples = import_module("fases.05_experimentos.Evaluacion_factorial.run_factorial_fixture")


@pytest.mark.parametrize("labels,clear", [
    (None, True),
    ({"org.atlas-tfg.accelerator": "unleased"}, False),
    ({"unrelated": "unleased"}, None),
])
def test_docker_query_is_scoped_and_returns_only_a_veto(tmp_path, monkeypatch, labels, clear):
    endpoint = tmp_path / "docker.sock"
    monkeypatch.setattr(inventory, "DOCKER_SOCKET", str(endpoint))
    payload = json.dumps([] if labels is None else [{"Labels": labels}]).encode()
    request = []

    def daemon(listener):
        connection, _ = listener.accept()
        with connection, connection.makefile("rb") as stream:
            while line := stream.readline():
                request.append(line)
                if line == b"\r\n":
                    break
            connection.sendall(
                b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "
                + str(len(payload)).encode() + b"\r\nConnection: close\r\n\r\n" + payload)

    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(str(endpoint))
        listener.listen()
        thread = Thread(target=daemon, args=(listener,), daemon=True)
        thread.start()
        if clear is None:
            with pytest.raises(ValueError, match="PGX_CONTAINER_INVENTORY_INVALID"):
                inventory.DockerInventory().pipeline_absent()
        else:
            assert inventory.DockerInventory().pipeline_absent() is clear
        thread.join(timeout=3)
    method, route, protocol = request[0].decode().split()
    assert (method, protocol) == ("GET", "HTTP/1.1")
    uri = urlsplit(route)
    assert uri.path == "/containers/json"
    assert parse_qs(uri.query) == {
        "all": ["0"], "filters": ['{"label":["org.atlas-tfg.accelerator=unleased"]}'],
    }


def test_control_channel_probe_accepts_absent_and_rejects_reachable_paths(tmp_path):
    endpoint = str(tmp_path / "control.sock")
    assert reject_socket_channel(endpoint) == errno.errorcode[errno.ENOENT]
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(endpoint)
        listener.listen()
        with pytest.raises(ValueError, match="alcanzable"):
            reject_socket_channel(endpoint)


def test_telemetry_transport_rejects_arbitrary_requests(tmp_path):
    endpoint = tmp_path / "atlas.sock"
    tmp_path.chmod(0o2750)
    ctx = multiprocessing.get_context("fork")
    queries = ctx.Value("i", 0)

    class FixedInventory:
        def pipeline_absent(self):
            with queries.get_lock():
                queries.value += 1
            return False

    daemon = ctx.Process(target=inventory.serve, args=(endpoint, os.geteuid()),
                         kwargs={"inventory_factory": FixedInventory})
    daemon.start()
    try:
        deadline = monotonic() + 3
        while not endpoint.exists() or endpoint.stat().st_mode & 0o777 != 0o660:
            assert daemon.is_alive() and monotonic() < deadline
            sleep(0.01)
        with socket.socket(socket.AF_UNIX) as connection:
            connection.settimeout(2)
            connection.connect(str(endpoint))
            connection.sendall(b"GET /anything\n")
            assert connection.recv(64) == b""
        assert queries.value == 0
        assert inventory.pipeline_absent(endpoint, telemetry_uid=os.geteuid()) is False
        assert queries.value == 1
    finally:
        daemon.terminate()
        daemon.join(timeout=3)


def fixture_operation():
    payload = {"input": "literal"}
    operation = {"operation_id": str(uuid4()), "session_id": str(uuid4()), "stage": "question",
                 "round": 0, "source": "supervised", "input_sha256": digest(payload)}
    return operation, payload


def fixture_receipt(dispatch, *, question_issue=None):
    body = {"operation_sha256": dispatch, "status": "SUCCEEDED", "terminal_sha256": "b" * 64,
            "release_sha256": "c" * 64, "reservation_sha256": "d" * 64}
    if question_issue is None:
        body["output_sha256"] = "e" * 64
    else:
        body.update(status="INVALID_QUESTION", question_issue=question_issue)
    return {**body, "sha256": digest(body)}


@pytest.mark.parametrize("stage,profile", [("osm", "f53-extraction"), ("vlm", "vlm-batch")])
def test_refinement_consumes_only_the_ticket_for_its_native_plan(tmp_path, monkeypatch, stage, profile):
    from src.tfg_phase0.pgx_native_session import visual_operation_id

    operation, _ = fixture_operation()
    operation["stage"] = stage
    expected = {"session_id": f'dq-iterative-{operation["session_id"]}', "stage": "E0",
                "component": "qwen" if stage == "osm" else "qwen3_vl_final", "model_revision": "f" * 40,
                "input": {"handoff_sha256": "9" * 64}}
    if stage == "osm":
        expected.update(f53_independent_runtime={}, f53_static_cache={})
        raw = "[]"
        result = {"raw_output": raw, "text_sha256": sha256(raw.encode()).hexdigest(),
                  "model_revision": expected["model_revision"], "native_operation_id": operation["operation_id"]}
    else:
        batch = "1" * 64
        operation["operation_id"] = visual_operation_id(batch)
        expected["input"].update(batch_sha256=batch, parent_operation_id=str(uuid4()),
                                 operation_input_sha256=operation["input_sha256"], views=["00"])
        result = {"views": {"fixture": {}}, "resources": {}}
    expected["operation_id"] = operation["operation_id"]
    plan = {"operation_sha256": digest(expected), "image_id": None}
    authority, dispatch = "f" * 64, "a" * 64
    body = {"operation": operation, "operation_sha256": dispatch, "authority_sha256": authority,
            "native_binding": {"operation_sha256": digest(expected), "plan_sha256": digest(plan)}}
    ticket = {**body, "sha256": digest(body)}
    monkeypatch.setattr(dialogue_pgx, "published_document", lambda *args: ticket)
    calls = []

    def call(action, **key):
        assert action == "status" and key == {"session_id": operation["session_id"], "operation_sha256": dispatch}
        calls.append(action)
        return fixture_receipt(dispatch)

    client = SimpleNamespace(call=call, read_released=lambda *_args, **_kwargs: result)
    worker = dialogue_pgx.PGXWorkerPort(client, tmp_path, tmp_path, publisher_uid=os.geteuid() + 1,
                                       authority_sha256="b" * 64, project=lambda *_: pytest.fail("Puerto extraño"),
                                       refinement_profiles=[profile], refinement_packets=tmp_path / "protected")
    if stage == "vlm":
        target = worker.visual_packet_target(expected)
        assert target == tmp_path / "protected" / digest(expected) and not target.exists()
    terminal = worker.refinement(operation, expected, plan, Event())
    assert terminal.result == result and terminal.released
    assert terminal.telemetry["pgx_authority_sha256"] == authority
    with pytest.raises(dialogue_pgx.StageStopped, match="PGX_OPERATION_DIVERGENT"):
        worker.refinement(operation, expected, {**plan, "another": "seal"}, Event())
    assert calls == ["status"]


def test_public_acceptance_requires_a_protected_terminal_with_a_valid_seal(tmp_path):
    operation, _ = fixture_operation()
    store = DialogueSessions(tmp_path, SimpleNamespace(source="supervised"), {})
    try:
        state = store.new_session(operation["session_id"], "Veo una fachada.", "normal", None)
        state.update(status="stopped", stop_code="INVALID_QUESTION")
        receipt = fixture_receipt("a" * 64)
        terminal = {**operation, "status": "SUCCEEDED", "released": True,
                    "telemetry": {"supervisor_terminal": receipt}}
        state["workers"] = [{"operation": operation, "status": "SUCCEEDED", "terminal": terminal}]

        assert "atlas_release_verified" not in public(state)["operations"][0]
        terminal["telemetry"]["pgx_authority_sha256"] = "f" * 64
        assert public(state)["operations"][0]["atlas_release_verified"] is True
        receipt["release_sha256"] = "0" * 64
        assert "atlas_release_verified" not in public(state)["operations"][0]
    finally:
        store.close()


def cutover_verify(view, function, session_id, *, policy="dq-physical-contrast-bounded-v2"):
    script = Path(__file__).resolve().parents[4] / "scripts/cutover_mvp_hybrid_8080.sh"
    shell_functions, separator, _ = script.read_text().partition("\nmode=")
    assert separator
    return subprocess.run(
        ["bash", "-c", shell_functions + "\n" + function, str(script), session_id],
        input=json.dumps(view), text=True, capture_output=True, timeout=5,
        env={**os.environ, "ATLAS_HYBRID_DQ_POLICY": policy},
    ).returncode


@pytest.mark.parametrize("reason,extractor_status", [
    ("f53_coverage_blocked", "coverage_blocked"), ("no_effective_osm_signal", "admitted"),
])
def test_protected_publication_accepts_only_verified_zero_inference_osm_fallback(tmp_path, reason, extractor_status):
    original, _ = fixture_operation()
    sid = original["session_id"]
    store = DialogueSessions(tmp_path, SimpleNamespace(source="supervised"), {})
    try:
        state = store.new_session(sid, "Veo una fachada.", "normal", {"dialogue": False, "osm": True, "vlm": False})
        ids = [f"candidate-{index}" for index in range(50)]
        ranking = [{"candidate_id": cid} for cid in ids]
        evidence = {"f53_status": extractor_status, "selection_sha256": None}
        result = {"candidate_order": ids, "scores": {cid: {"osm_adjustment": 0.0, "rank_delta": 0} for cid in ids},
                  "fallback": reason, "evidence": evidence}
        operation = {**original, "stage": "osm"}
        terminal = {**operation, "status": "SUCCEEDED", "released": True, "result": result,
                    "telemetry": {"f53_model_calls": 0}}
        state.update(status="completed", stop_code="DIALOGUE_DISABLED", workers=[
            {"operation": operation, "status": "SUCCEEDED", "terminal": terminal},
        ], rankings=[{"round": 0, "ranking": {"gallery_id": "fixture", "results": ranking}, "reserve": ranking,
                      "query": {"text": "A façade."}}], refinement={"osm": result, "vlm": None},
            final_ranking={"results": ranking[:10]})

        view = public(state)
        assert view["operations"][0]["no_inference_fallback"] == reason
        assert "atlas_release_verified" not in view["operations"][0]
        assert cutover_verify(view, 'protected_variant "$1"', sid) == 0

        terminal["telemetry"]["f53_model_calls"] = 1
        assert cutover_verify(public(state), 'protected_variant "$1"', sid) == 1
        terminal["telemetry"]["f53_model_calls"] = 0
        result["scores"][ids[0]]["osm_adjustment"] = 0.1
        assert cutover_verify(public(state), 'protected_variant "$1"', sid) == 1
        result["scores"][ids[0]]["osm_adjustment"] = 0.0
        state["final_ranking"]["results"] = ranking[1:11]
        assert cutover_verify(public(state), 'protected_variant "$1"', sid) == 1
    finally:
        store.close()


@pytest.mark.parametrize("reason", ["no_admitted_visual_claim", "no_quality_admitted_view"])
def test_protected_publication_accepts_only_verified_zero_inference_vlm_fallback(tmp_path, reason):
    original, _ = fixture_operation()
    sid = original["session_id"]
    store = DialogueSessions(tmp_path, SimpleNamespace(source="supervised"), {})
    try:
        state = store.new_session(sid, "Veo una fachada.", "normal", {"dialogue": False, "osm": False, "vlm": True})
        ranking = [{"candidate_id": f"candidate-{index}"} for index in range(50)]
        no_claim = reason == "no_admitted_visual_claim"
        evidence = {"plan": {"claims": [] if no_claim else [{"claim_id": "observed"}], "physical": {"tasks": []}},
                    "quality": {} if no_claim else {"candidate-0": {"status": "SKIPPED_PRIVATE_EXCLUSION"}},
                    "physical_results": {}, "photography": {"candidates": [] if no_claim else [
                        {"available": False, "availability_reason": "no_qualified_view"},
                    ]}}
        result = {"candidate_order": [row["candidate_id"] for row in ranking], "fallback": reason, "evidence": evidence}
        text = {**original, "stage": "text"}
        visual = {**original, "stage": "vlm", "operation_id": str(uuid4())}
        terminal = {**visual, "status": "SUCCEEDED", "released": True, "result": result, "telemetry": {"visual_workers": []}}
        state.update(status="completed", stop_code="DIALOGUE_DISABLED", workers=[
            {"operation": text, "status": "SUCCEEDED", "terminal": {**text, "status": "SUCCEEDED", "released": True,
                "telemetry": {"supervisor_terminal": fixture_receipt("a" * 64), "pgx_authority_sha256": "f" * 64}}},
            {"operation": visual, "status": "SUCCEEDED", "terminal": terminal},
        ], rankings=[{"round": 0, "ranking": {"gallery_id": "fixture", "results": ranking}, "reserve": ranking,
                      "query": {"text": "A façade."}}], refinement={"vlm": result, "osm": None},
            final_ranking={"results": ranking[:10]})

        view = public(state)
        assert view["operations"][-1]["no_inference_fallback"] == reason
        assert "atlas_release_verified" not in view["operations"][-1]
        assert cutover_verify(view, 'protected_variant "$1"', sid) == 0
        view["operations"][0].pop("atlas_release_verified")
        assert cutover_verify(view, 'protected_variant "$1"', sid) == 1
        state["final_ranking"] = {"results": ranking[1:11]}
        assert "no_inference_fallback" not in public(state)["operations"][-1]
        state["final_ranking"] = {"results": ranking[:10]}
        if not no_claim:
            evidence["photography"]["candidates"][0]["availability_reason"] = "acquisition_error"
            assert public(state)["refinement_states"]["vlm"] == "technical_failure"
            assert "no_inference_fallback" not in public(state)["operations"][-1]
        terminal["telemetry"]["visual_workers"].append({"status": "FAILED"})
        assert "no_inference_fallback" not in public(state)["operations"][-1]
    finally:
        store.close()


@pytest.mark.parametrize("native_issue", [None, "single_question"])
def test_protected_publication_accounts_for_released_question_retries(tmp_path, native_issue):
    operation, _ = fixture_operation()
    retry = {**operation, "operation_id": str(uuid4())}
    store = DialogueSessions(tmp_path, SimpleNamespace(source="supervised"), {})
    try:
        state = store.new_session(operation["session_id"], "Veo una fachada.", "normal", None)
        state.update(status="stopped", stop_code="INVALID_QUESTION")
        active = {"operation": operation, "status": "SUCCEEDED", "terminal": {
            **operation, "status": "SUCCEEDED", "released": True, "telemetry": {
                "supervisor_terminal": fixture_receipt("a" * 64), "pgx_authority_sha256": "f" * 64,
            },
        }}
        status = "SUCCEEDED" if native_issue is None else "INVALID_QUESTION"
        rejected = {"operation": retry, "status": status, "terminal": {
            **retry, "status": status, "released": True, "telemetry": {
                "supervisor_terminal": fixture_receipt("b" * 64, question_issue=native_issue), "pgx_authority_sha256": "f" * 64,
            },
        }, "question_review": {"rejected_literal": "¿Qué rasgo privado se citó?"}}
        state["workers"] = [active]
        state["question_recoveries"] = {"0": [{"category": "semantic", "code": "INVALID_QUESTION",
                                              "attempt": rejected}]}

        def verify(view, function, policy="dq-physical-contrast-bounded-v2"):
            return cutover_verify(view, function, operation["session_id"], policy=policy)

        candidate = public(state)
        raw = candidate["question_recovery_attempts"]
        assert raw == [{"operation_id": retry["operation_id"], "session_id": operation["session_id"],
                        "stage": "question", "round": 0, "status": status, "category": "semantic",
                        "code": "INVALID_QUESTION", "released": True, "atlas_release_verified": True}]
        assert verify(candidate, 'protected_variant "$1"') == 0
        assert verify({**candidate, "question_recovery_attempts": []}, 'protected_variant "$1"') == 0
        assert verify({**candidate, "question_recovery_attempts": raw * 2}, 'protected_variant "$1"') == 1
        assert verify({**candidate, "question_recovery_attempts": [{**raw[0], "round": 1}]},
                      'protected_variant "$1"') == 1
        assert verify({key: value for key, value in candidate.items() if key != "question_recovery_attempts"},
                      'protected_variant "$1"') == 1
        rejected["terminal"]["telemetry"]["supervisor_terminal"]["release_sha256"] = "0" * 64
        assert verify(public(state), 'protected_variant "$1"') == 1
        state["mode"] = "witness"
        assert "question_recovery_attempts" not in public(state)

        profile = {"atlas_dispatch_stages": ["osm", "question", "retrieval", "text", "vlm"],
                   "vlm_max_views": 4, "dq_recovery_policy": "dq-physical-contrast-bounded-v2",
                   "qwen_text_profile": "gb10_ats_contextual",
                   "qwen_units_prompt_version": "dialogue-en-cartographic-flexible-units-v5"}
        settings = {"available": True, "source": "supervised", "interactive_available": True,
                    "refinement_available": True, "dialogue_available": True,
                    "search_area": {"catalog_identity": {"candidate_count": 1671}}, "profile": {
                        **profile, "retrieval": "CrossText2Loc/CPU/FP32/direct_mmap_text",
                        "dq_pilot_profile": "gb10_ats_sequential", "vlm_profile": "gb10_ats_joint", "vlm_prefill_mlp_tokens": 256,
                    }}
        assert verify({"profile": profile}, "check_protected_profile") == 0
        assert verify({"profile": {**profile, "qwen_units_prompt_version": "dialogue-en-cartographic-flexible-units-v4"}},
                      "check_protected_profile") == 1
        assert verify({"profile": {**profile, "dq_recovery_policy": "dq-physical-contrast-bounded-v1"}},
                      "check_protected_profile") == 1
        for flexible in dq_recovery_policy.FLEXIBLE_VERSIONS:
            assert verify({**settings, "profile": {**settings["profile"], "dq_recovery_policy": flexible}},
                          "check_profile true true", flexible) == 0
            assert verify({"profile": profile}, "check_protected_profile", flexible) == 1
            assert verify({"profile": {**profile, "dq_recovery_policy": flexible}},
                          "check_protected_profile", flexible) == 0
            admitted = {**candidate, "question_policy": flexible, "completed_rounds": 1,
                        "question_admissions": [{"round": 1, "level": "B", "reasons": []}]}
            assert verify(admitted, 'protected_variant "$1"', flexible) == 0
            rejected = {**admitted, "question_admissions": [{"round": 1, "level": "C", "reasons": []}]}
            assert verify(rejected, 'protected_variant "$1"', flexible) == 1
    finally:
        store.close()


def test_cutover_reports_partial_e0_with_a_top10_without_counting_it_as_complete():
    operation, _ = fixture_operation()
    sid = operation["session_id"]
    view = {"id": sid, "status": "completed", "source": "supervised", "completed_rounds": 0,
            "stop_code": "DIALOGUE_PARTIAL_RANKING", "operations": [], "refinement_states": {},
            "interactive_modules": {"dialogue": True, "osm": True, "vlm": True},
            "dialogue_continuation": {"completed_rounds": 0, "exhausted_round": 1},
            "final_ranking": {"final": True, "round": 0, "results": [{"rank": i} for i in range(1, 11)]}}
    command = """session=$(cat)
    variant_report V08 "$1" "$(variant_modules V08)" "$session" |
        jq -e '.outcome == "dialogo_parcial"'"""
    assert cutover_verify(view, command, sid) == 0
    assert cutover_verify(view, 'variant_success "$1" "$(variant_modules V08)"', sid) == 1
    view["final_ranking"]["results"].pop()
    assert cutover_verify(view, command, sid) == 1


def test_settings_only_advertise_effective_protected_refinement_ports(tmp_path):
    from backend.atlas_api.routes.dialogue import settings

    class Refinement:
        def run(self):
            pytest.fail("La lectura de settings no debe ejecutar la etapa")

    native = dialogue_pgx.PGXWorkerPort(
        SimpleNamespace(), tmp_path, tmp_path, publisher_uid=os.geteuid() + 1,
        authority_sha256="b" * 64, project=lambda: None,
        refinement_profiles=["f53-extraction", "vlm-batch"], refinement_packets=tmp_path,
    )
    refinement = Refinement()
    refinement.max_visual_views = 4
    refinement.cuda_visual_batch = None
    refinement.inference = SimpleNamespace(
        f53_profile="cpu", f53_independent_runtime=None, conditioned_f53=False,
        visual_profile="cpu", visual_independent_runtime=None,
    )
    active = SimpleNamespace(
        workers=SimpleNamespace(
            source="supervised", protected_dispatch=True, protected_refinement_dispatch=native.refinement,
            ports={"text": native, "retrieval": native, "question": native,
                   "osm": refinement.run, "vlm": refinement.run},
        ),
        area={}, visual_profile="B_adaptive", visual_minimum=9, dialogue_available=True, refinement_handoff=object(),
    )
    app = SimpleNamespace(state=SimpleNamespace(dialogue=SimpleNamespace(active=active, expanded=active)))
    request = SimpleNamespace(app=app)
    assert settings(request)["profile"]["atlas_dispatch_stages"] == ["question", "retrieval", "text"]

    refinement.inference.f53_profile = "gb10_ats_static"
    refinement.inference.f53_independent_runtime = {"sealed": True}
    refinement.inference.visual_profile = "gb10_ats_joint"
    refinement.inference.visual_independent_runtime = {"sealed": True}
    refinement.cuda_visual_batch = refinement.run
    assert settings(request)["profile"]["atlas_dispatch_stages"] == ["osm", "question", "retrieval", "text", "vlm"]

    refinement.inference.conditioned_f53 = True
    assert settings(request)["profile"]["atlas_dispatch_stages"] == ["question", "retrieval", "text", "vlm"]

    refinement.inference.f53_selector_runtime = {"sealed": True}
    assert settings(request)["profile"]["atlas_dispatch_stages"] == ["osm", "question", "retrieval", "text", "vlm"]


@pytest.mark.parametrize("after_disconnect,busy", [
    ("PENDING", False), ("RESERVED", False), ("RESERVED", True), ("SUCCEEDED", False),
])
def test_dispatch_recovers_the_same_operation_after_disconnect(tmp_path, monkeypatch, after_disconnect, busy):
    operation, payload = fixture_operation()
    dispatch, authority = "a" * 64, "f" * 64
    body = {"operation": operation, "operation_sha256": dispatch, "authority_sha256": authority}
    ticket = {**body, "sha256": digest(body)}
    monkeypatch.setattr(dialogue_pgx, "published_document", lambda *args: ticket)
    saved_receipt = fixture_receipt(dispatch)
    attempts = []
    marker = tmp_path / (dispatch + ".json")
    delays = []
    monkeypatch.setattr(dialogue_pgx, "sleep", delays.append)

    class Client:
        timeout_seconds = 3
        status = "PENDING"
        submits = 0

        def call(self, action, *, timeout_seconds=None, **key):
            attempts.append(action)
            assert key == {"session_id": operation["session_id"], "operation_sha256": dispatch}
            if action == "status":
                if attempts == ["status", "submit", "status"]:
                    assert timeout_seconds == min(5, self.timeout_seconds)
                return saved_receipt if self.status == "SUCCEEDED" else {"status": self.status}
            if action == "recover":
                assert 0 < timeout_seconds <= self.timeout_seconds
                if busy and attempts.count(action) == 1:
                    raise dialogue_pgx.Denied("PGX_SUPERVISOR_BUSY")
                self.status = "SUCCEEDED"
                return saved_receipt
            assert action == "submit" and marker.exists()
            self.submits += 1
            if self.submits == 1:
                # El cliente pierde la conexión antes o después de la reserva durable.
                self.status = after_disconnect
                raise TimeoutError("resultado de entrega desconocido")
            assert self.status == "PENDING"
            self.status = "SUCCEEDED"
            return saved_receipt

        def read_released(self, receipt, **key):
            assert receipt == saved_receipt
            return {"literal": "edificio"}

    client = Client()
    worker = dialogue_pgx.PGXWorkerPort(client, tmp_path, tmp_path, publisher_uid=os.geteuid() + 1,
                                       authority_sha256=authority, project=lambda op, inp, output: output)
    if after_disconnect == "PENDING":
        with pytest.raises(TimeoutError):
            worker(operation, payload, Event())
    terminal = worker(operation, payload, Event())
    assert terminal.released and terminal.result == {"literal": "edificio"}
    assert worker(operation, payload, Event()) == terminal
    resumes = {"PENDING": ["status", "submit"], "RESERVED": ["recover"] * (2 if busy else 1), "SUCCEEDED": []}
    assert attempts == ["status", "submit", "status", *resumes[after_disconnect], "status"]
    assert delays == ([1] if busy else [])


@pytest.mark.parametrize("stage,profile", [("question", None), ("osm", "f53-extraction"), ("vlm", "vlm-batch")])
def test_interrupted_protected_session_reuses_operation_once(tmp_path, monkeypatch, stage, profile):
    operation, _ = fixture_operation()
    operation["stage"] = stage
    port = dialogue_pgx.PGXWorkerPort(object(), tmp_path, tmp_path, publisher_uid=os.geteuid() + 1,
                                      authority_sha256="f" * 64, project=lambda op, inp, output: output,
                                      refinement_profiles=[profile] if profile else [], refinement_packets=tmp_path)
    workers = SimpleNamespace(ports={"question": port}, source="supervised", protected_dispatch=True,
                              protected_refinement_dispatch=port.refinement)
    root = tmp_path / "sessions"
    first = DialogueSessions(root, workers, {})
    state = first.new_session(operation["session_id"], "Veo una fachada.", "normal", None)
    state["workers"].append({"operation": operation.copy(), "status": "running"})
    first.transition(state, stage)
    first.close()

    restarted = DialogueSessions(root, workers, {})
    try:
        recorded = []
        monkeypatch.setattr(restarted, "enqueue", lambda session: (restarted.save(session), recorded.append(session)))
        recovered = restarted.load(operation["session_id"])
        with restarted.lock:
            assert restarted.resume_protected_dispatch(recovered)
            assert not restarted.resume_protected_dispatch(restarted.load(operation["session_id"]))
        assert len(recorded) == 1
        assert recorded[0]["workers"][0]["operation"] == operation
    finally:
        restarted.close()


def test_missing_ticket_pauses_for_protected_publication(tmp_path, monkeypatch):
    operation, payload = fixture_operation()
    ready = tmp_path / (operation["operation_id"] + ".json")

    def missing(root, filename, uid):
        assert root / filename == ready
        raise FileNotFoundError(errno.ENOENT, "Falta la publicación", str(ready))

    monkeypatch.setattr(dialogue_pgx, "published_document", missing)
    worker = dialogue_pgx.PGXWorkerPort(object(), tmp_path, tmp_path, publisher_uid=os.geteuid() + 1,
                                       authority_sha256="f" * 64, project=lambda op, inp, output: output)
    with pytest.raises(dialogue_pgx.StagePending) as caught:
        worker(operation, payload, Event())
    pause = caught.value
    assert pause.status == "awaiting_authorization" and pause.ready_file == ready
    assert pause.approval_scope["operation"] == operation
    assert not list(tmp_path.iterdir())
    worker.capture_requests = True
    snapshot = tmp_path / "requests" / ready.name
    for _ in range(2):
        with pytest.raises(dialogue_pgx.StagePending) as resumed:
            worker(operation, payload, Event())
        assert resumed.value.approval_scope == pause.approval_scope
        assert json.loads(snapshot.read_bytes()) == dict(operation=operation, payload=payload,
                                                         authority_sha256="f" * 64)
        assert not (snapshot.stat().st_mode | snapshot.parent.stat().st_mode) & 0o077
    snapshot.write_bytes(b"{}\n")
    with pytest.raises(dialogue_pgx.StageStopped, match="PGX_OPERATION_DIVERGENT"):
        worker(operation, payload, Event())
    assert snapshot.read_bytes() == b"{}\n" and not ready.exists()


def test_cancellation_reaches_the_registered_worker_before_reporting_release(tmp_path, monkeypatch):
    operation, payload = fixture_operation()
    dispatch, authority = "a" * 64, "f" * 64
    body = {"operation": operation, "operation_sha256": dispatch, "authority_sha256": authority}
    monkeypatch.setattr(dialogue_pgx, "published_document", lambda *args: {**body, "sha256": digest(body)})
    terminal = {key: value for key, value in fixture_receipt(dispatch).items()
                if key not in {"output_sha256", "sha256"}}
    terminal["status"] = "CANCELLED"
    cancelled, cancel_delivered = Event(), Event()
    actions = []

    class Client:
        def call(self, action, **key):
            assert key == {"session_id": operation["session_id"], "operation_sha256": dispatch}
            actions.append(action)
            if action == "status":
                return {"status": "PENDING"}
            if action == "submit":
                cancelled.set()
                assert cancel_delivered.wait(3)
                return {**terminal, "sha256": digest(terminal)}
            assert action == "cancel"
            if actions.count("cancel") == 1:
                raise dialogue_pgx.Denied("PGX_NO_OWNED_ACTIVE_OPERATION")
            cancel_delivered.set()
            return {"status": "CANCEL_REQUESTED"}

    worker = dialogue_pgx.PGXWorkerPort(Client(), tmp_path, tmp_path, publisher_uid=os.geteuid() + 1,
                                       authority_sha256=authority, project=None)
    result = worker(operation, payload, cancelled)
    assert actions == ["status", "submit", "cancel", "cancel"]
    assert result.status == "CANCELLED" and result.released and not result.result


def test_observer_envelope_is_bound_to_question_and_released_terminal(tmp_path, monkeypatch):
    operation, _ = fixture_operation()
    dispatch, authority = "a" * 64, "f" * 64
    terminal = fixture_receipt(dispatch)
    sid = operation["session_id"]
    request = {"query_id": "dev-7c9f", "description": "Miro a un edificio de piedra.",
               "question": {"round": 1, "question": "¿Qué forma tiene la entrada?", "clarifications": []},
               "prior_turns": []}
    envelope = {"session_id": sid, "request": request, "authorization_sha256": authority,
                "question_terminal_sha256": terminal["terminal_sha256"]}
    monkeypatch.setattr(dialogue_pgx, "published_document", lambda *args: envelope)
    worker = {"operation": operation, "terminal": {"released": True, "status": "SUCCEEDED",
              "telemetry": {"supervisor_terminal": terminal, "pgx_authority_sha256": authority}}}
    binder = dialogue_pgx.PGXQuestionBinding(Path(tmp_path), publisher_uid=os.geteuid() + 1)
    assert binder({"id": sid, "workers": [worker]}, request) == envelope
    grouped = dialogue_pgx.PGXQuestionBinding(tmp_path, publisher_uid=os.geteuid()+1,
                                               authority_for={sid: authority}.__getitem__)
    assert grouped({"id": sid, "workers": [worker]}, request) == envelope
    worker["terminal"]["telemetry"]["pgx_authority_sha256"] = "b" * 64
    with pytest.raises(dialogue_pgx.StageStopped, match="PGX_OBSERVER_SESSION_DIVERGENT"):
        grouped.released_envelope({"id": sid, "workers": [worker]}, request)
    worker["terminal"]["telemetry"]["pgx_authority_sha256"] = authority
    envelope["question_terminal_sha256"] = sha256(b"otro terminal").hexdigest()
    assert binder.released_envelope({"id": sid, "workers": [worker]}, request)["question_terminal_sha256"] == terminal["terminal_sha256"]
    with pytest.raises(dialogue_pgx.StageStopped, match="PGX_OBSERVER_SESSION_DIVERGENT"):
        binder({"id": sid, "workers": [worker]}, request)
    worker["terminal"]["released"] = False
    with pytest.raises(dialogue_pgx.StageStopped, match="PGX_OBSERVER_QUESTION_NOT_RELEASED"):
        binder({"id": sid, "workers": [worker]}, request)


def test_factorial_scopes_pgx_ports_to_model_stages(tmp_path, monkeypatch):
    from backend.atlas_api import main

    base = object()
    names = ("text", "retrieval", "question", "panel", "osm", "vlm")
    workers = SimpleNamespace(ports=dict.fromkeys(names, base), source="supervised", interactive_panel=True,
                              acquisition=SimpleNamespace(client=object()))
    store = SimpleNamespace(workers=workers, refinement_handoff=object(), dialogue_available=True)

    @asynccontextmanager
    async def lifespan(app):
        yield

    app = SimpleNamespace(state=SimpleNamespace(dialogue=SimpleNamespace(expanded=store)),
                          router=SimpleNamespace(lifespan_context=lifespan))
    worker = SimpleNamespace(refinement_profiles=())
    workers.approval = workers.lease = None
    workers.protected_dispatch = True
    workers.ports.update(dict.fromkeys(names[:3], worker))

    def factory(*, poll_dialogue_approvals, pgx_worker):
        assert not poll_dialogue_approvals and pgx_worker is worker
        return app

    monkeypatch.setattr(main, "create_app", factory)
    binding = lambda *args: None
    observer = SessionObserverClient(tmp_path / "observer.sock", {"custody_only": False})

    def run_campaign(directory, **kwargs):
        adapter = kwargs["execute"].__self__
        assert adapter.observer is observer and adapter.observer_binding is binding
        assert workers.ports == {name: worker if name in names[:3] else base for name in names}
        assert kwargs["maximum_new"] == 0
        return {"new": 0, "finished": 0}

    monkeypatch.setattr(run_factorial_runtime, "run_campaign", run_campaign)
    from src.tfg_phase0.factorial_execution import sealed

    manifest = sealed({"contract": "factorial-inference/v1", "runtime": {}})
    with pytest.raises(ValueError, match="Sello"):
        run_factorial_runtime.session_namespace({**manifest, "sha256": "a" * 64})
    approval = tmp_path / "approval.json"
    approval.write_text("{}")
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    checks = []
    monkeypatch.setattr(observer, "check", lambda cohort: checks.append("peer"))
    monkeypatch.setattr(run_factorial_runtime, "verify_authorization", lambda *args: checks.append("scope"))
    args = SimpleNamespace(directory=tmp_path, maximum_new=0, approval=approval, development_block=False,
                           verified_config={}, verified_approval={})
    profile = SimpleNamespace(ids=[])
    window = SimpleNamespace(admits_stage=lambda: True)
    result = asyncio.run(run_factorial_runtime.execute(
        args, manifest, [], profile, {}, observer, window, pgx_worker=worker, pgx_observer_binding=binding))
    assert result == {"new": 0, "finished": 0}
    assert checks == ["scope", "peer", "scope"]
    workers.ports["retrieval"] = base
    with pytest.raises(ValueError, match="puerto protegido"):
        asyncio.run(run_factorial_runtime.execute(
            args, manifest, [], profile, {}, observer, window, pgx_worker=worker, pgx_observer_binding=binding))
    assert checks == ["scope", "peer", "scope"] and workers.ports["retrieval"] is base
    workers.ports["retrieval"] = worker
    approval.write_text('{"revoked": true}')
    with pytest.raises(ValueError, match="sustituido"):
        asyncio.run(run_factorial_runtime.execute(
            args, manifest, [], profile, {}, observer, window, pgx_worker=worker, pgx_observer_binding=binding))
    assert checks == ["scope", "peer", "scope"]


def test_factorial_configuration_binds_protected_ports_and_operational_observer(tmp_path, monkeypatch):
    config = {
        "contract": "atlas-factorial-pgx-runtime/v1", "supervisor_uid": os.geteuid() + 1,
        "dispatch_publisher_uid": os.geteuid() + 2, "question_publisher_uid": os.geteuid() + 3,
        "timeout_seconds": 480, "authority_sha256": "a" * 64,
        **{key: str(tmp_path / key) for key in (
            "supervisor_socket", "supervisor_outbox", "dispatch_bindings", "question_envelopes")},
    }
    manifest = {"custody_only": False, "session_binding_sha256": "b" * 64,
                "grant_publisher_uid": config["question_publisher_uid"]}
    path = tmp_path / "atlas-factorial.json"
    raw = json.dumps(config).encode()

    def protected_file(file, uid):
        assert file == path and uid == 0
        return raw

    monkeypatch.setattr(dialogue_pgx, "bounded_file", protected_file)
    loaded, seal = run_factorial_runtime.load_pgx_runtime(path, manifest)
    assert loaded == config and seal == sha256(raw).hexdigest()
    profile = SimpleNamespace(ids=[str(i) for i in range(50)], seal="c" * 64,
                              area={"catalog_identity": {"candidate_count": 50}})
    for incomplete in (loaded, {**loaded, "refinement_profiles": ["f53-extraction"]},
                       {**loaded, "refinement_profiles": ["vlm-batch"],
                        "refinement_packets": str(tmp_path / "refinement_packets")}):
        with pytest.raises(ValueError, match="puertos protegidos de F5.3 y VLM"):
            run_factorial_runtime.pgx_ports(incomplete, profile, tmp_path, tmp_path / "observer.sock", manifest)
    config.update(refinement_profiles=["f53-extraction", "vlm-batch"],
                  refinement_packets=str(tmp_path / "refinement_packets"))
    raw = json.dumps(config).encode()
    loaded, seal = run_factorial_runtime.load_pgx_runtime(path, manifest)
    observer, worker, binding = run_factorial_runtime.pgx_ports(
        loaded, profile, tmp_path, tmp_path / "observer.sock", manifest,
    )
    assert observer.manifest == manifest and isinstance(observer, SessionObserverClient)
    assert worker.client.supervisor_uid == config["supervisor_uid"]
    assert worker.authority_sha256 == config["authority_sha256"]
    assert worker.refinement_profiles == frozenset(config["refinement_profiles"])
    assert binding.publisher_uid == config["question_publisher_uid"]
    cpu_profile = {"device": "CPU", "dtype": "float32", "threads": 4}
    raw = json.dumps({**config, "retrieval_profile": cpu_profile}).encode()
    cpu_config, _ = run_factorial_runtime.load_pgx_runtime(path, manifest)
    _, cpu_worker, _ = run_factorial_runtime.pgx_ports(
        cpu_config, profile, tmp_path, tmp_path / "observer.sock", manifest,
    )
    assert cpu_worker.project.require_cpu
    literal = dict(cpu_config, refinement_profiles=["vlm-batch"], vlm_assets={"max_views":4})
    for changed, mode in ((manifest, True), (dict(manifest, partition="development_fixture"), False)):
        with pytest.raises(ValueError):
            run_factorial_runtime.pgx_ports(literal, profile, tmp_path, tmp_path / "observer.sock", changed,
                                             literal_osm=mode)
    _, visual_worker, _ = run_factorial_runtime.pgx_ports(
        literal, profile, tmp_path, tmp_path / "observer.sock", dict(manifest, partition="development_fixture"),
        literal_osm=True,
    )
    assert visual_worker.project.require_cpu and visual_worker.refinement_profiles == {"vlm-batch"}
    raw = json.dumps({**config, "retrieval_profile": {**cpu_profile, "device": "CUDA"}}).encode()
    with pytest.raises(ValueError, match="observador de sesión incompatible"):
        run_factorial_runtime.load_pgx_runtime(path, manifest)
    raw = json.dumps(config).encode()
    with pytest.raises(ValueError, match="observador de sesión incompatible"):
        run_factorial_runtime.load_pgx_runtime(path, {**manifest, "custody_only": True})


def test_factorial_proposal_binds_one_permission_per_row_without_dispatch(tmp_path, monkeypatch):
    from src.tfg_phase0.factorial_execution import plan_campaign

    runner = run_factorial_runtime
    cohort, catalog = examples.fixture()
    draft = dict(contract="atlas-factorial-pgx-runtime/v1", supervisor_uid=os.geteuid()+1,
                 dispatch_publisher_uid=0, question_publisher_uid=0, timeout_seconds=480,
                 retrieval_profile=dict(device="CPU", dtype="float32", threads=4),
                 refinement_profiles=["f53-extraction", "vlm-batch"],
                 **{k: str(tmp_path / k) for k in ("supervisor_socket", "supervisor_outbox", "dispatch_bindings",
                                                  "question_envelopes", "refinement_packets")})

    def plan(config):
        return plan_campaign(cohort, catalog, dict(
            pgx_runtime_config_sha256=sha256(json.dumps(config).encode()).hexdigest(),
            pgx_batch_config_sha256=runner.session_config_sha256(config),
        ))[0]

    proposal = runner.propose_sessions(plan(draft))
    slots = proposal["sessions"]
    assert set(slots) == {f"{i:03d}" for i in range(400)} and len(set(slots.values())) == 400
    pins = {sid: digest({"mock": sid}) for sid in slots.values()}
    config = dict(draft, session_authorities=pins, authority_sha256=digest(pins))
    approved = plan(config)
    assert approved["sha256"] != plan(draft)["sha256"]
    assert runner.verify_session_permissions(approved, config) == proposal
    assert len(json.dumps(config).encode()) < 65536
    first, other = slots["000"], slots["399"]
    swapped = {**pins, first:pins[other], other:pins[first]}
    assert plan(dict(draft, session_authorities=swapped, authority_sha256=digest(swapped)))["sha256"] != approved["sha256"]
    for change in (dict(list(pins.items())[1:]), {**pins, first:pins[other]},
                   {k if k != first else str(uuid4()):v for k, v in pins.items()}):
        with pytest.raises(ValueError):
            runner.verify_session_permissions(approved, dict(config, session_authorities=change,
                                                             authority_sha256=digest(change)))
    with pytest.raises(ValueError):
        runner.verify_session_permissions(approved, dict(config, supervisor_uid=9999))

    observer = dict(custody_only=False, session_binding_sha256="b"*64, grant_publisher_uid=0)
    with monkeypatch.context() as scoped:
        scoped.setattr(dialogue_pgx, "bounded_file", lambda file, uid: json.dumps(config).encode())
        loaded, pin = runner.load_pgx_runtime(tmp_path / "channels.json", observer)
        assert pin == approved["runtime"]["pgx_runtime_config_sha256"]
        with pytest.raises(ValueError):
            dialogue_pgx.load_pgx_worker_config(tmp_path / "channels.json", allow_human_answers=True)
    profile = SimpleNamespace(ids=catalog, seal="c"*64, area={"catalog_identity":{"candidate_count":len(catalog)}})
    _, worker, binding = runner.pgx_ports(loaded, profile, tmp_path, tmp_path / "observer.sock", observer)
    assert worker.authority_for(first) == binding.authority_for(first) == pins[first]
    assert worker.authority_for(other) == pins[other]
    with pytest.raises(dialogue_pgx.StageStopped):
        worker.authority_for(str(uuid4()))
    op = dict(session_id=first, operation_id=str(uuid4()), stage="text")
    worker._capture(op, {})
    request = worker.submissions / "requests" / (op["operation_id"]+".json")
    assert json.loads(request.read_bytes())["authority_sha256"] == pins[first]
    for seal in (pins[other], config["authority_sha256"], pins[first]):
        ticket = dict(operation=op, operation_sha256=digest(op), authority_sha256=seal)
        ticket["sha256"] = digest(ticket)
        monkeypatch.setattr(dialogue_pgx, "published_document", lambda *args: ticket)
        if seal == pins[first]:
            assert worker._ticket(op) == ticket
        else:
            with pytest.raises(dialogue_pgx.StageStopped):
                worker._ticket(op)

    # La propuesta conserva el UUID cuando cambia el permiso de una misma fila.
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter

    store = SimpleNamespace(workers=SimpleNamespace(ports={"text": worker}))
    adapter = FactorialSessionAdapter(store, profile, campaign_sha=approved["sha256"],
                                      responses=tmp_path, reuse_prefixes=True)
    job = approved["jobs"][0]
    receipt = fixture_receipt(ticket["operation_sha256"])
    telemetry = dict(supervisor_terminal=receipt, pgx_authority_sha256=pins[first])
    terminal = dict(**op, status="SUCCEEDED", released=True, telemetry=telemetry)
    record = dict(operation=op, status="SUCCEEDED", terminal=terminal)
    base = dict(id=first, workers=[record], status="completed")
    assert not adapter._verify_prefix(base, job)
    telemetry["pgx_authority_sha256"] = pins[other]
    with pytest.raises(ValueError, match="permiso"):
        adapter._verify_prefix(base, job)
    telemetry.update(pgx_authority_sha256=pins[first], supervisor_terminal=fixture_receipt("d" * 64))
    with pytest.raises(ValueError, match="PGX_TERMINAL_DIVERGENT"):
        adapter._verify_prefix(base, job)


def test_human_dialogue_config_keeps_protected_dispatch_without_an_observer(tmp_path, monkeypatch):
    config = {
        "contract": "atlas-interactive-pgx-runtime/v1",
        "supervisor_uid": os.geteuid() + 1,
        "dispatch_publisher_uid": os.geteuid() + 2,
        "timeout_seconds": 480,
        "authority_sha256": "a" * 64,
        "retrieval_profile": {"device": "CPU", "dtype": "float32", "threads": 4},
        **{key: str(tmp_path / key) for key in ("supervisor_socket", "supervisor_outbox", "dispatch_bindings")},
    }
    path = tmp_path / "atlas-interactive.json"
    raw = json.dumps(config).encode()

    def protected_file(file, uid):
        assert file == path and uid == 0
        return raw

    monkeypatch.setattr(dialogue_pgx, "bounded_file", protected_file)
    loaded, seal = dialogue_pgx.load_pgx_worker_config(path, allow_human_answers=True)
    assert loaded == config and seal == sha256(raw).hexdigest()
    profile = SimpleNamespace(ids=[str(i) for i in range(50)], seal="c" * 64,
                              area={"catalog_identity": {"candidate_count": 50}})
    worker = dialogue_pgx.build_pgx_worker(loaded, profile, tmp_path / "submissions")
    assert worker.client.endpoint == Path(config["supervisor_socket"])
    assert worker.project.require_cpu and worker.publisher_uid == config["dispatch_publisher_uid"]
    with pytest.raises(ValueError, match="observador de sesión incompatible"):
        run_factorial_runtime.load_pgx_runtime(path, {"custody_only": True})

    for patch in ({"question_envelopes": str(tmp_path / "observer")}, {"supervisor_uid": os.geteuid()},
                  {"retrieval_profile": {"device": "CUDA", "dtype": "float32", "threads": 4}}):
        raw = json.dumps({**config, **patch}).encode()
        with pytest.raises(ValueError, match="observador de sesión incompatible"):
            dialogue_pgx.load_pgx_worker_config(path, allow_human_answers=True)


def test_campaign_text_only_projection_and_included_budget(tmp_path, monkeypatch):
    """Cincuenta expedientes artificiales, sin abrir el archivo de evaluación ni ejecutar variantes."""
    from datetime import datetime, timedelta, timezone
    from scripts import run_factorial_observer as service
    from src.tfg_phase0.factorial_observer import ObservationArchive, ObserverFailure, private_write
    from tests.test_factorial_runtime_adapter import archive_fixture

    original, config = archive_fixture(tmp_path)
    original.chmod(0o700)
    uid = os.geteuid()
    config.update(partition="independent_evaluation", runner_uid=uid + 43)
    sample = json.loads((original / "dossiers/fixture.json").read_bytes())
    # El archivo sintético comprueba huellas y procedencia, sin validar contenido fotográfico.
    sample["evidence"][0].update(kind="photo", source="archivo de la persona autora")
    index = {}
    for i in range(50):
        key = f"synthetic-{i:02d}"
        sample["query_id"] = key
        sample["observer_reference"]["longitude"] = -3.71 - i / 10000
        raw = json.dumps(sample).encode()
        (original / "dossiers" / (key + ".json")).write_bytes(raw)
        index[key] = sha256(raw).hexdigest()
    (original / "index.json").write_text(json.dumps(index))
    source = ObservationArchive(original, config, service.forbidden_generation)
    dest = tmp_path / "delivery"
    seal = service.project(source, dest)
    grants = tmp_path / "grants"
    grants.mkdir()
    with pytest.raises(ValueError, match="Proyección"):
        service.CampaignTextArchive(dest, config, "0"*64, grants, uid)
    archive = service.CampaignTextArchive(dest, config, seal, grants, uid)
    assert archive.manifest["documents"] == 50 and archive.manifest["budget_mode"] == "included_only"
    files = b"".join(p.read_bytes() for p in dest.rglob("*") if p.is_file())
    for private in (b"latitude", b"observer_reference", b"40.41001", b"record.txt", b"persona autora",
                    (original / "record.txt").read_bytes()):
        assert private not in files
    from src.tfg_phase0.factorial_observer import digest, private_read
    from src.tfg_phase0.pgx_observer_session import operation_sha256

    # Solo se simulan las identidades de la entrega local. El lector comprueba los ficheros del UID de prueba.
    archive.manifest["observer_uid"] = uid + 2
    archive.manifest["sha256"] = digest({k:v for k,v in archive.manifest.items() if k != "sha256"})
    grants.chmod(0o750)
    with monkeypatch.context() as patch:
        patch.setattr(os, "geteuid", lambda: uid + 2)
        endpoint = archive.session()
    checks = []

    def windows():
        checks.append(True)
        return {"codex/primary": {"remaining_percent": 70}}

    monkeypatch.setattr("scripts.run_pgx_session_observer.read_account_windows", windows)
    with pytest.raises(ObserverFailure, match="UNVERIFIED"):
        archive.check_budget()
    now = datetime.now(timezone.utc)
    body = dict(contract="atlas-observer-included-only/v1", observer_sha256=archive.manifest["sha256"],
                confirmed_at=(now - timedelta(minutes=1)).isoformat(), expires_at=(now + timedelta(hours=1)).isoformat(),
                maximum_calls=config["max_calls"], additional_spend_allowed=False, proof_sha256="b"*64)
    budget = grants / (archive.manifest["sha256"] + ".budget.json")
    for patch in (dict(additional_spend_allowed=True), dict(maximum_calls=True), dict(observer_sha256="f"*64),
                  dict(expires_at=now.isoformat())):
        private_write(budget, {**body, **patch})
        budget.chmod(0o600)
        with pytest.raises(ObserverFailure, match="UNVERIFIED"):
            archive.check_budget()
        budget.unlink()
    assert not checks
    private_write(budget, body)
    budget.chmod(0o600)
    archive.check_budget()
    calls = []

    def respond(context, photos):
        assert not photos and "observer_reference" not in context
        calls.append(True)
        return {"selected": ["s1"], "unconfirmed": []}, None

    archive.generate = respond
    request = dict(query_id=key, description=sample["description"], prior_turns=[],
                   question=dict(round=1, question="¿De qué color es la puerta?", clarifications=[]))
    envelope = dict(request=request, session_id=str(uuid4()), authorization_sha256="1"*64,
                    question_terminal_sha256="2"*64)
    operation = operation_sha256(envelope)
    with pytest.raises(ObserverFailure, match="NOT_AUTHORIZED"):
        endpoint.answer(envelope)
    assert not calls and not list(archive.cache.glob("*.released.json"))
    grant = grants / (operation + ".json")
    private_write(grant, dict(operation_sha256=operation, observer_sha256=endpoint.manifest["sha256"],
                              expires_at=body["expires_at"]))
    grant.chmod(0o600)
    result = endpoint.answer(envelope)
    assert result["answer"] == "Veo una puerta verde." and result["cached"] is False
    assert endpoint.answer(envelope) == dict(result, cached=True) and len(calls) == 1 and len(checks) == 3
    quota = private_read(archive.cache / (operation + ".quota.json"))
    marker = private_read(archive.cache / (operation + ".released.json"))
    assert quota["status"] == "measured" and quota["before"]["remaining"] == quota["after"]["remaining"]
    assert set(marker) == {"operation_sha256", "observer_sha256", "response_sha256", "sha256"}
    assert marker["operation_sha256"] == operation and marker["observer_sha256"] == endpoint.manifest["sha256"]
    assert marker["response_sha256"] == digest({k:v for k,v in result.items() if k != "cached"})
    assert len(list(archive.cache.glob("*.quota.json"))) == len(list(archive.cache.glob("*.attempt.json"))) == 1
    for i in range(config["max_calls"] - 1):
        (archive.cache / f"{i}.attempt.json").touch()
    with pytest.raises(ObserverFailure, match="EXHAUSTED"):
        archive.check_budget(required=1)
    (dest / "records" / f"{key}-1.json").write_bytes(b"otro soporte")
    with pytest.raises(ValueError, match="huella"):
        service.CampaignTextArchive(dest, config, seal, grants, uid)
