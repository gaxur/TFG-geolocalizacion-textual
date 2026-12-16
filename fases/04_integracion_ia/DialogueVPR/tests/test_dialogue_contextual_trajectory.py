from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from threading import Barrier, Event
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.atlas_api.dialogue_interactive_routes import InteractiveSessions
from backend.atlas_api.dialogue_sessions import QUESTION_REVIEW, Conflict, DialogueSessions
from backend.atlas_api.dialogue_workers import FixtureWorkers, StageStopped, Terminal, operation_for
from src.tfg_phase0 import dialogue_fidelity_equivalence as v4
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0 import qwen_cartographic_normalization as textual


@pytest.mark.parametrize("source,target,expected", [
    ("Estoy en una plaza sin pavimentar.", "I'm in an unpaved square.", "admit"),
    ("Me encuentro en un jardín pavimentado.", "I am located in a paved garden.", "admit"),
    ("No estoy en una plaza pavimentada.", "I am in a paved square.", "SEMANTIC_MISMATCH"),
    ("Estoy en un jardín pavimentado.", "I see a paved garden.", "UNVERIFIED"),
    ("Estoy en una plaza pavimentada.", "I am in a square.", "SEMANTIC_MISMATCH"),
    ("Detrás se alza una torre de metal sobre un puente.", "A metal tower stands atop a bridge behind me.", "admit"),
    ("Delante se levanta una puerta de madera sobre un puente.", "A wooden door stands on a bridge in front of me.", "admit"),
    ("Delante se alza una torre sobre un puente.", "In front of me there is a tower.", "SEMANTIC_MISMATCH"),
    ("Delante se alza una torre sobre un puente.", "Behind me there is a tower on a bridge.", "SEMANTIC_MISMATCH"),
    ("Detrás no veo una torre de piedra sobre un puente.", "Behind me there is no stone tower on a bridge.", "SEMANTIC_MISMATCH"),
    ("Delante quizá hay una torre sobre un puente.", "There is a tower on a bridge in front of me.", "SEMANTIC_MISMATCH"),
    ("Delante se alza una torre. Delante no hay una torre.", "In front of me there is a tower.", "CONTRADICTION"),
    ("Detrás se alza una torre sobre un puente.", "Behind me there is a tower floating above a bridge.", "UNVERIFIED"),
])
def test_observer_position_controls(source, target, expected):
    verdict = v4.assess(source, [target])
    assert verdict.get("reason", verdict["decision"]) == expected


ANSWERS = (
    "Hay dos arcos. Veo el paso de peatones.",
    "Corrijo: hay tres arcos.",
    "Hay tres arcos.",
)
OUTPUTS = (("There are two arches.", "I see the pedestrian path."), ("Correction: there are three arches.",), ())
SOURCE = "Me encuentro en una plaza pavimentada. Detrás se alza una torre de metal sobre un puente."
E0 = ("I am in a paved square.", "A metal tower stands on a bridge behind me.")


def test_contextual_worker_pins_segmented_prompt_for_new_sessions(tmp_path, monkeypatch):
    from backend.atlas_api import dialogue_native as app

    monkeypatch.setenv("ATLAS_QWEN_TEXT_PROFILE", "gb10_ats_contextual")
    monkeypatch.delenv("ATLAS_QWEN_UNITS_PROMPT", raising=False)
    monkeypatch.setattr(app.StageLease, "for_host", lambda: object())
    worker = app.NativeWorkers(tmp_path / "sessions", external_acquisition=True)
    area = {"bbox": {"west": -4, "south": 40, "east": -3, "north": 41}}
    store = DialogueSessions(tmp_path / "sessions", worker, area)
    try:
        session = store.new_session(str(uuid4()), SOURCE, "normal", None)
        assert session["qwen_units_prompt_version"] == blocks.SEGMENTED_UNITS_PROMPT_VERSION
        assert store.text_payload(session)["request"]["prompt_version"] == blocks.CARTOGRAPHIC_PROMPT_VERSION

        monkeypatch.setenv("ATLAS_QWEN_UNITS_PROMPT", blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION)
        previous_worker = app.NativeWorkers(tmp_path / "historical-sessions", external_acquisition=True)
        assert previous_worker.qwen_units_prompt_version == blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION
        assert session["qwen_units_prompt_version"] == blocks.SEGMENTED_UNITS_PROMPT_VERSION
    finally:
        store.close()


def test_native_qwen_prefill_profile_seals_and_recovers_the_same_plan(tmp_path, monkeypatch):
    from backend.atlas_api import dialogue_native as app
    from scripts import qwen_gb10_supervised_text as cuda

    workers = app.NativeWorkers.__new__(app.NativeWorkers)
    workers.text_profile = "gb10_ats_contextual"
    workers.cartographic_fidelity = True
    workers.text_prefill_mlp_tokens = 256
    workers.lease = object()
    workers.stage = lambda _supervisor, _port, _operation, expected, plan, *_: (expected, plan)
    monkeypatch.setattr(app, "independent_runtime", lambda _: {"python": "/fixtures/sealed/python"})
    monkeypatch.setattr(cuda, "text_assets", lambda _: {})
    monkeypatch.setattr(cuda, "Port", lambda *args, **kwargs: object())
    sid = str(uuid4())
    state = blocks.begin_cartographic(sid, SOURCE)
    payload = {"state": state, "turns": [], "request": blocks.cartographic_request(state, [], arm="common")}
    operation = operation_for(sid, "text", 0, "supervised", payload)
    temporary = tmp_path / "candidato"
    temporary.mkdir()
    expected, plan = workers.text(operation, payload, temporary, Event())
    assert expected["configuration_sha256"] == cuda.TEXT_PREFILL_CONFIGURATION
    assert expected["text_prefill_mlp_tokens"] == plan["text_prefill_mlp_tokens"] == 256
    assert plan["operation_sha256"] == blocks.digest(expected)
    workers.text_prefill_mlp_tokens = None
    assert workers.text(operation, payload, temporary, Event()) == (expected, plan)

    baseline = tmp_path / "referencia"
    baseline.mkdir()
    expected, plan = workers.text(operation, payload, baseline, Event())
    assert expected["configuration_sha256"] == cuda.CONFIGURATION
    assert "text_prefill_mlp_tokens" not in expected and "text_prefill_mlp_tokens" not in plan


class Workers(FixtureWorkers):
    flexible_units_only = True
    cartographic_fidelity = True

    def __init__(self, *, failure=None, at=0):
        bounds = {"west": -4, "south": 40, "east": -3, "north": 41}
        super().__init__(bounds)
        self.failure, self.at = failure, at
        self.executed = []

    def run(self, operation, payload, cancelled):
        stage, index = operation["stage"], operation["round"]
        self.executed.append((stage, index))
        if stage != "text":
            result = getattr(self, stage)(payload, index)
            return Terminal(**operation, status="SUCCEEDED", released=True, result=result)
        request = payload["request"]
        units = E0 if not index else OUTPUTS[index - 1]
        failure = self.failure if index == self.at else None
        if failure == "coverage":
            units = ("I am floating in an unusual place.",)
        if index:
            raw = json.dumps([{"text": unit} for unit in units if unit is not None])
        else:
            raw = json.dumps([{"turn": 0, "units": [{"text": unit, "replaces": []} for unit in units]}])
        proof = {**textual.format_binding(request), "stop_reason": "eos",
                 "parser_can_end": True, "observed_eos_allowed": failure != "eos"}
        terminal = Terminal(**operation, status="SUCCEEDED", released=True,
                            result={"raw_output": raw, "producer": "fixture", "format_proof": proof})
        return replace(terminal, released=False) if failure == "release" else terminal


def new_session(tmp_path, workers, *, interactive=False):
    area = {"bbox": workers.bounds}
    if interactive:
        store = InteractiveSessions(tmp_path / "interactive", workers, area, experimental_root=tmp_path / "history")
        modules = {"dialogue": True, "osm": False, "vlm": False}
    else:
        store = DialogueSessions(tmp_path, workers, area)
        modules = None
    session = store.new_session(str(uuid4()), SOURCE, "normal", modules)
    session["status"] = "queued"
    store.save(session)
    return store, session["id"]


def advance(store, sid, index):
    session = store.load(sid)
    if index and session["round"] != index:
        session["turns"][-1]["answer"] = ANSWERS[index - 1]
        session["round"] = index
        store.save(session)
    store.advance(session, Event())
    return store.load(sid)


@pytest.mark.parametrize("prompt_version", [blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION,
                                           blocks.SEGMENTED_UNITS_PROMPT_VERSION])
def test_contextual_session_consumes_only_admitted_rounds_and_replays_checkpoints(tmp_path, prompt_version):
    workers = Workers()
    workers.qwen_units_prompt_version = prompt_version
    store, sid = new_session(tmp_path, workers)
    try:
        advance(store, sid, 0)
        advance(store, sid, 1)
        store.close()
        store = DialogueSessions(tmp_path, workers, {"bbox": workers.bounds})
        advance(store, sid, 2)
        final = advance(store, sid, 3)
        assert final["status"] == "completed"
        assert [event["proposal"]["origin"]["prompt_version"] for event in final["text_state"]["events"]] == [
            blocks.CARTOGRAPHIC_PROMPT_VERSION, prompt_version, prompt_version, prompt_version,
        ]
        assert [(stage, i) for stage, i in workers.executed if stage in {"text", "retrieval"}] == [
            (stage, i) for i in range(4) for stage in ("text", "retrieval")
        ]
        assert tuple(blocks.active_units(final["text_state"]).values()) == (
            *E0, "I see the pedestrian crossing.", *OUTPUTS[1],
        )
        receipt = final["text_admissions"]["1"]
        assert receipt["changes_applied"] and "pedestrian path" in receipt["raw_output"]
        assert "pedestrian crossing" in final["queries"][1]["text"]
        assert final["queries"][2]["text"] == final["queries"][3]["text"]
        assert final["text_admissions"]["3"]["final_verdict"]["decision"] == "keep_previous"
        previous = workers.executed.copy()
        advance(store, sid, 3)
        assert workers.executed == previous
    finally:
        store.close()


def test_restart_after_native_terminal_uses_persisted_output(tmp_path):
    workers = Workers()
    store, sid = new_session(tmp_path, workers)
    session = store.load(sid)
    state = session["text_state"]
    request = blocks.cartographic_request(state, [], arm="common")
    store.execute(session, Event(), "text", {"state": state, "turns": [], "request": request})
    store.close()
    store = DialogueSessions(tmp_path, workers, {"bbox": workers.bounds})
    try:
        store.resume_pending()
        store.pool.submit(lambda: None).result(timeout=3)
        assert store.load(sid)["status"] == "awaiting_answer"
        assert workers.executed.count(("text", 0)) == 1
        assert workers.executed.count(("retrieval", 0)) == 1
    finally:
        store.close()


def test_released_checkpoint_with_persistent_error_is_resumed_once(tmp_path, monkeypatch):
    workers = Workers()
    store, sid = new_session(tmp_path, workers)
    calls = []

    def fail_projection(session, _event):
        calls.append(session["id"])
        raise RuntimeError("No se pudo proyectar el terminal")

    try:
        session = store.load(sid)
        store.execute(session, Event(), "text", store.text_payload(session))
        store.transition(session, "stopped", "WORKER_INTERRUPTED")
        monkeypatch.setattr(store, "advance", fail_projection)
        store.resume_pending()
        store.pool.submit(lambda: None).result(timeout=3)
        failed = store.load(sid)
        assert failed["stop_code"] == "WORKER_INTERRUPTED"
        assert "released_resume" in failed["workers"][-1]
        assert failed["workers"][-1]["terminal"] == session["workers"][-1]["terminal"]
    finally:
        store.close()

    store = DialogueSessions(tmp_path, workers, {"bbox": workers.bounds})
    try:
        monkeypatch.setattr(store, "advance", fail_projection)
        store.resume_pending()
        store.resume_pending()
        store.pool.submit(lambda: None).result(timeout=3)
        assert calls == [sid]
        assert workers.executed == [("text", 0)]
        assert store.load(sid) == failed
    finally:
        store.close()


@pytest.mark.parametrize("failure", [None, "release", "coverage"])
@pytest.mark.parametrize("channel", ["manual", "interactive", "local", "protected"])
def test_readmission_preserves_rejection_and_uses_only_the_released_terminal(tmp_path, monkeypatch, failure, channel):
    workers = Workers()
    store, sid = new_session(tmp_path, workers, interactive=channel == "interactive")
    try:
        advance(store, sid, 0)
        session = store.load(sid)
        session["round"] = 1
        session["turns"][-1]["answer"] = ANSWERS[0]
        session.update(status="stopped", stop_code="TEXT_UNVERIFIED", source="supervised")
        payload = store.text_payload(session)
        operation = operation_for(sid, "text", 1, "supervised", payload)
        raw = json.dumps([{"text": unit} for unit in (
            ("I am floating in an unusual place.",) if failure == "coverage" else OUTPUTS[0]
        )])
        proof = {**textual.format_binding(payload["request"]), "stop_reason": "eos",
                 "parser_can_end": True, "observed_eos_allowed": True}
        output = {"raw_output": raw, "producer": "fixture", "format_proof": proof}
        key = blocks.digest(operation)
        native = {
            "operation_id": operation["operation_id"], "stage": "E1", "component": "qwen",
            "status": "SUCCEEDED", "operation_sha256": key, "ground_truth_used": False,
            "release": dict.fromkeys(("verified", "policy_compliant", "cuda_released", "worker_released"), True),
            "process": {"execution_id": "execution"},
            "result": {**output, "model": {"model_id": output["producer"]}},
        }
        lease_root = tmp_path / "lease"
        lease_root.mkdir()
        workers.lease = SimpleNamespace(root=lease_root)
        release = {"cgroup_state": "present" if failure == "release" else "removed",
                   "terminal_sha256": blocks.digest(native), "lease": {"operation_sha256": key},
                   "execution_id": "execution"}
        receipt = lease_root / f"{key}.release.json"
        receipt.write_text(json.dumps(release))
        receipt.chmod(0o600)
        terminal = Terminal(**operation, status="SUCCEEDED", released=True, result=output,
                            telemetry={"supervisor_terminal": native})
        session["workers"].append({"operation": operation, "status": terminal.status, "terminal": vars(terminal)})
        previous = {"raw_output": raw, "admitted_units": None, "structural": {"decision": "accept"},
                    "final_verdict": {"reason": "UNVERIFIED"}}
        session["text_admissions"]["1"] = previous
        dispatched = workers.executed.copy()
        queued = []

        def capture(value):
            queued.append(value)
            if channel != "manual":
                store.transition(value, "queued")

        monkeypatch.setattr(store, "enqueue", capture)
        if channel == "manual":
            if failure is None:
                store.readmit_contextual_text(session)
            else:
                with pytest.raises(Conflict):
                    store.readmit_contextual_text(session)
        elif channel == "interactive":
            store.save(session)
            if failure is None:
                assert store.retry_resources(sid)["status"] == "queued"
                with pytest.raises(Conflict):
                    store.retry_resources(sid)
            else:
                with pytest.raises(Conflict):
                    store.retry_resources(sid)
        else:
            workers.source = "supervised"
            workers.protected_dispatch = channel == "protected"
            session["question_review_policy"] = QUESTION_REVIEW
            store.save(session)
            readmitted = []
            readmit = store.readmit_contextual_text

            def check_once(value):
                readmitted.append(value["id"])
                return readmit(value)

            monkeypatch.setattr(store, "readmit_contextual_text", check_once)
            store.stage_window_open = lambda: False
            store.resume_pending()
            assert readmitted == []
            assert store.load(sid) == session
            store.stage_window_open = lambda: True
            store.resume_pending()
            store.resume_pending()
            assert readmitted == ([sid] if channel == "local" else [])
        if failure is None and channel != "protected":
            assert len(queued) == 1
            accepted = queued[0]
            assert accepted["text_readmissions"]["1"]["previous_admission"] == previous
            assert accepted["queries"][1]["text"].endswith("There are two arches. I see the pedestrian crossing.")
            assert accepted["workers"][-1]["terminal"] == vars(terminal)
            if channel == "local":
                assert accepted["question_review_policy"] == QUESTION_REVIEW
        else:
            if channel != "manual":
                assert store.load(sid)["text_admissions"]["1"] == previous
            assert queued == [] and session["text_admissions"]["1"] == previous
        assert workers.executed == dispatched
    finally:
        store.close()


@pytest.mark.parametrize("index", range(4))
@pytest.mark.parametrize("failure,code", [
    ("release", "RELEASE_UNVERIFIED"), ("coverage", "TEXT_UNVERIFIED"), ("eos", "INVALID_TEXT"),
])
def test_ct2l_cannot_execute_after_veto_or_unverified_release(tmp_path, index, failure, code):
    workers = Workers(failure=failure, at=index)
    store, sid = new_session(tmp_path, workers)
    try:
        for earlier in range(index):
            advance(store, sid, earlier)
        with pytest.raises(StageStopped) as stopped:
            advance(store, sid, index)
        assert stopped.value.code == code
        assert ("retrieval", index) not in workers.executed
        count = len(workers.executed)
        with pytest.raises(StageStopped):
            advance(store, sid, index)
        assert len(workers.executed) == count
    finally:
        store.close()


def test_repeated_abstention_and_answer_retry_advance_once_per_round(tmp_path, monkeypatch):
    class AbstentionWorkers(Workers):
        def run(self, operation, payload, cancelled):
            if operation["stage"] != "text" or operation["round"] == 0:
                return super().run(operation, payload, cancelled)
            self.executed.append(("text", operation["round"]))
            proof = {**textual.format_binding(payload["request"]), "stop_reason": "eos",
                     "parser_can_end": True, "observed_eos_allowed": True}
            return Terminal(**operation, status="SUCCEEDED", released=True,
                            result={"raw_output": "[]", "producer": "fixture", "format_proof": proof})

    workers = AbstentionWorkers()
    store, sid = new_session(tmp_path, workers, interactive=True)
    jobs = []
    monkeypatch.setattr(store.pool, "submit", lambda task, *args: jobs.append((task, args)))
    answer = "No distingo ese detalle."
    try:
        advance(store, sid, 0)
        for turn in range(1, 4):
            ready = Barrier(2)

            def submit_answer():
                ready.wait(timeout=5)
                return store.answer(sid, turn, answer)

            with ThreadPoolExecutor(max_workers=2) as pool:
                submissions = [pool.submit(submit_answer) for _ in range(2)]
                first, second = [future.result(timeout=5) for future in submissions]
            assert first == second
            with pytest.raises(Conflict):
                store.answer(sid, turn, answer + " Otra respuesta.")
            assert len(jobs) == 1
            task, args = jobs.pop()
            task(*args)
        final = store.load(sid)
        assert final["status"] == "completed"
        assert [row["answer"] for row in final["turns"]] == [answer] * 3
        assert [(stage, i) for stage, i in workers.executed if stage in {"text", "retrieval"}] == [
            (stage, i) for i in range(4) for stage in ("text", "retrieval")
        ]
        assert [row["round"] for row in final["rankings"]] == [0, 1, 2, 3]
        assert len({row["text"] for row in final["queries"]}) == 1
    finally:
        store.close()
