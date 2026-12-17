"""Contrato de generación y sesión probados sin checkpoints ni inferencia."""
from importlib import import_module
from dataclasses import replace
from hashlib import sha256
import json
from threading import Event

import pytest

pytest.skip("Piloto de abstención archivado. El runtime ordinario ya no admite su configuración.",
            allow_module_level=True)

from fastapi.testclient import TestClient

from backend.atlas_api.dialogue_sessions import refinement_result
from backend.atlas_api.dialogue_supervised import SupervisedStage, SupervisedWorkers
from backend.atlas_api.dialogue_workers import FixtureWorkers, operation_for
from backend.atlas_api.settings import Settings
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0 import dq_flexible_abstention as dq
_fixture_api_dialogue = import_module("fases.04_integracion_ia.Backend.tests.test_api_dialogue")
app = _fixture_api_dialogue.app
start = _fixture_api_dialogue.start
wait = _fixture_api_dialogue.wait

THINK = "<think>Las vistas son parecidas.</think>"
REASON = "sin_contraste_adicional"
ABSTENTION = f"{THINK}<no_useful_question>{REASON}</no_useful_question>"
QUESTION = f"{THINK}<question>¿Qué hay en el centro de la plaza?</question>"


@pytest.mark.parametrize("raw, termination", [
    ("", "eos_or_stop_token"),
    (THINK, "eos_or_stop_token"),
    (THINK + "<question></question>", dq.QUESTION_CLOSED),
    (THINK + "<question> </question>", "eos_or_stop_token"),
    (THINK + "<no_useful_question> </no_useful_question>", dq.ABSTENTION_CLOSED),
    (ABSTENTION[:-1], "maximum_new_tokens"),
    (ABSTENTION, "maximum_new_tokens"),
    (ABSTENTION, dq.QUESTION_CLOSED),
    (ABSTENTION + QUESTION, "eos_or_stop_token"),
    (ABSTENTION + ABSTENTION, "eos_or_stop_token"),
    (ABSTENTION.replace(REASON, "El Top-1 es seguro."), dq.ABSTENTION_CLOSED),
])
def test_invalid_native_output(raw, termination):
    with pytest.raises(ValueError):
        dq.parse_output(raw, termination)


@pytest.mark.parametrize("raw, reason, kind", [
    (QUESTION, dq.QUESTION_CLOSED, "question"),
    (ABSTENTION, dq.ABSTENTION_CLOSED, "no_useful_question"),
    (ABSTENTION, "eos_or_stop_token", "no_useful_question"),
])
def test_native_output(raw, reason, kind):
    assert dq.parse_output(raw, reason)[0] == kind


def test_abstention_setting_is_opt_in(monkeypatch):
    monkeypatch.setenv("ATLAS_MVP_MODE", "offline")
    monkeypatch.delenv("ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION", raising=False)
    assert Settings.from_env().dialogue_automatic_abstention is False
    monkeypatch.setenv("ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION", "true")
    assert Settings.from_env().dialogue_automatic_abstention is True


def test_stopper_uses_only_generated_tokens_and_a_full_result():
    import torch
    from tokenizers import Tokenizer, decoders
    from tokenizers.models import BPE
    from transformers import PreTrainedTokenizerFast

    alphabet = sorted(set(QUESTION + ABSTENTION + "abcdefX"))
    tokens = alphabet + [">X", "<EOS>"]
    tokenizer = Tokenizer(BPE({token: i for i, token in enumerate(tokens)}, []))
    tokenizer.decoder = decoders.Fuse()
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=tokenizer, eos_token="<EOS>")
    prompt = ABSTENTION
    prompt_ids = tokenizer.encode(prompt)
    eos = tokenizer.eos_token_id

    def stop(raw, *, overhang=False, with_eos=False):
        stopper = dq.generation_stopper(tokenizer, len(prompt_ids), [eos])
        ids = tokenizer.encode(raw)
        if overhang:
            ids[-1] = tokenizer.convert_tokens_to_ids(">X")
        if with_eos:
            ids.append(eos)
        sequence = torch.tensor([prompt_ids + ids])
        assert not stopper(sequence[:, :len(prompt_ids)], None).item()
        return stopper(sequence, None).item(), stopper.termination_reason

    assert len(tokenizer.encode("</no_useful_question>")) > 1
    assert stop(ABSTENTION) == (True, dq.ABSTENTION_CLOSED)
    assert stop(QUESTION) == (True, dq.QUESTION_CLOSED)
    assert stop(ABSTENTION[:-1]) == (False, None)
    assert stop(ABSTENTION, overhang=True) == (False, None)
    assert stop(ABSTENTION, with_eos=True) == (False, None)
    assert stop(ABSTENTION + QUESTION) == (False, None)
    assert stop(ABSTENTION + ABSTENTION) == (False, None)
    assert stop(THINK + "<question></question>") == (False, None)


class DecisionWorkers(FixtureWorkers):
    def __init__(self, bounds, abstain_at, fault=None):
        super().__init__(bounds)
        self.abstain_at, self.fault = abstain_at, fault
        self.entered, self.release = Event(), Event()
        self.question_inputs = []

    def run(self, operation, payload, cancelled):
        terminal = super().run(operation, payload, cancelled)
        if terminal.status != "SUCCEEDED":
            return terminal
        if self.fault == "panel" and operation["stage"] == "panel":
            terminal.result["images"].pop()
        if operation["stage"] != "question":
            return terminal
        self.question_inputs.append(payload.copy())
        if self.fault == "memory":
            return replace(terminal, status="STOPPED_MEMORY", released=False)
        if self.fault == "crash":
            raise RuntimeError("fixture")
        if operation["round"] != self.abstain_at:
            return terminal
        if self.fault == "wait":
            self.entered.set()
            assert self.release.wait(4)
        result = dq.abstention_result(ABSTENTION, dq.ABSTENTION_CLOSED, blocks.digest(payload["panel"]))
        if self.fault == "mixed":
            result["main_question"] = "¿Hay árboles?"
        if self.fault == "empty":
            result["raw_output"] = ""
        return replace(terminal, result=result)


def decision_app(root, abstain_at, *, enabled=True, fault=None):
    return app(root, lambda bbox: DecisionWorkers(bbox, abstain_at, fault),
               automatic_abstention=enabled)


@pytest.mark.parametrize("index, mode", [(0, "witness"), (1, "normal"), (2, "normal")])
def test_abstention_persists_only_real_rounds(tmp_path, index, mode):
    instance = decision_app(tmp_path, index)
    with TestClient(instance) as client:
        request, path = start(client, mode)
        for number in range(1, index + 1):
            wait(client, path, "awaiting_answer")
            assert client.post(f"{path}/answers", json={"round": number, "answer": f"Respuesta {number}."}).status_code == 202
        state = wait(client, path, "completed")
        assert state["stop_code"] == dq.STOP_CODE and state["completed_rounds"] == index
        assert len(state["turns"]) == index
        if mode == "normal":
            assert [entry["round"] for entry in state["rankings"]] == list(range(index + 1))
        else:
            assert "rankings" not in state
        events = client.get(path + "/events", headers={"Last-Event-ID": str(state["revision"] - 1)})
        assert events.text.count("event: transition") == 1 and dq.STOP_CODE in events.text
        assert ABSTENTION not in events.text and REASON not in events.text and REASON not in json.dumps(state)
        assert client.post(path + "/finish").json() == state
        assert client.post(path + "/cancel").json() == state
        assert client.post(path.rsplit("/", 1)[0], json=request).json() == state
        inputs = client.app.state.dialogue.workers.question_inputs
        assert len(inputs) == index + 1 and all(item["automatic_abstention"] for item in inputs)

    saved = json.loads((tmp_path / f"{request['id']}.json").read_text())
    expected = refinement_result(saved)
    assert inputs[-1]["accumulated_description"] == expected["query"]["text"]
    assert saved["abstention"]["raw_output"] == ABSTENTION
    assert saved["abstention"]["dq_pilot_inferences"] == index + 1
    assert saved["abstention"]["validation"]["semantic"] == "not_evaluated"
    assert [work["operation"]["stage"] for work in saved["workers"]] == ["text", "retrieval", "panel", "question"] * (index + 1)
    assert expected["round"] == index and len(expected["ranking"]["results"]) == 256
    assert expected["reserve"] == expected["ranking"]["results"][:50] and len(expected["turns"]) == index
    with TestClient(decision_app(tmp_path, index)) as client:
        assert client.get(path).json() == state


@pytest.mark.parametrize("enabled", [False, True])
def test_question_compatibility_and_max_rounds(tmp_path, enabled):
    with TestClient(decision_app(tmp_path, None, enabled=enabled)) as client:
        _, path = start(client)
        for index in range(1, 4):
            state = wait(client, path, "awaiting_answer")
            assert state["turns"][-1]["question"].endswith("?")
            assert client.post(path + "/answers", json={"round": index, "answer": "Una respuesta."}).status_code == 202
        state = wait(client, path, "completed")
        assert (state["stop_code"], state["completed_rounds"]) == ("MAX_ROUNDS", 3)
        inputs = client.app.state.dialogue.workers.question_inputs
        assert len(inputs) == 3
        assert all(("automatic_abstention" in item) == enabled for item in inputs)


@pytest.mark.parametrize("enabled, fault, stop_code", [
    (False, None, "INVALID_QUESTION"),
    (True, "mixed", "INVALID_QUESTION"),
    (True, "empty", "INVALID_QUESTION"),
    (True, "panel", "INCOMPLETE_PANEL"),
    (True, "memory", "STOPPED_MEMORY"),
    (True, "crash", "WORKER_INTERRUPTED"),
])
def test_failure_is_distinct_from_abstention(tmp_path, enabled, fault, stop_code):
    with TestClient(decision_app(tmp_path, 0, enabled=enabled, fault=fault)) as client:
        _, path = start(client)
        state = wait(client, path, "stopped")
        assert state["stop_code"] == stop_code and state["turns"] == []
        assert [row["round"] for row in state["rankings"]] == [0]


@pytest.mark.parametrize("cancel", [False, True])
def test_user_action_racing_abstention(tmp_path, cancel):
    with TestClient(decision_app(tmp_path, 0, fault="wait")) as client:
        _, path = start(client)
        worker = client.app.state.dialogue.workers
        try:
            assert worker.entered.wait(4)
            assert client.post(path + "/finish").status_code == 409
            if cancel:
                assert client.post(path + "/cancel").json()["status"] == "cancelling"
        finally:
            worker.release.set()
        state = wait(client, path, "cancelled" if cancel else "completed")
        assert state["stop_code"] == ("USER_CANCELLED" if cancel else dq.STOP_CODE)
        assert client.post(path + "/finish").json() == state


@pytest.mark.parametrize("contract,raw,termination", [
    (dq.CONTRACT, ABSTENTION, dq.ABSTENTION_CLOSED),
    (dq.COMPACT_CONTRACT, f"ABSTENER: {REASON}", "eos_or_stop_token"),
])
def test_supervised_abstention_requires_verified_private_output(tmp_path, contract, raw, termination):
    private = tmp_path / "private"
    private.mkdir()
    request_hash = "example"
    raw_hash = sha256(raw.encode()).hexdigest()

    def write(name, value):
        content = json.dumps(value).encode()
        (private / name).write_bytes(content)
        return sha256(content).hexdigest()

    refs = {"request_sha256": request_hash, "raw_output_sha256": raw_hash}
    raw_file_hash = write("native-output.json", {**refs, "raw_output": raw})
    metadata_hash = write("generation-metadata.json", {
        **refs, "generation": {"termination_reason": termination},
    })
    commit_hash = write("raw-commit.json", {
        **refs, "native_output_file_sha256": raw_file_hash, "generation_metadata_sha256": metadata_hash,
    })
    payload = {"automatic_abstention": True, "accumulated_description": "A plaza.", "panel": {}}
    if contract == dq.COMPACT_CONTRACT:
        payload["abstention_format"] = contract
    operation = operation_for("fixture", "question", 0, "supervised", payload)
    native = {
        "operation_id": operation["operation_id"], "operation_sha256": "plan", "status": "SUCCEEDED",
        "release": dict.fromkeys(("verified", "worker_released", "cuda_released", "policy_compliant"), True),
        "result": {**refs, "kind": "no_useful_question", "contract_version": contract,
                   "question": None, "reason": REASON, "private_output_sha256": raw_file_hash,
                   "raw_commit_sha256": commit_hash},
    }

    class Replay:
        def run(self, *args, **kwargs):
            return native

    def prepare(operation, payload, cancelled):
        expected = {"mode": "real", "operation_id": operation["operation_id"], "stage": "E0",
                    "component": "dq_pilot", "input": {"request": payload, "request_sha256": request_hash}}
        return SupervisedStage(Replay(), expected, {"operation_sha256": "plan"}, tmp_path,
                               {}, "", operation["input_sha256"], lambda _: pytest.fail("legacy projection"), dict)

    workers = SupervisedWorkers(prepare, None)
    terminal = workers.execute(operation, payload, Event())
    assert terminal["telemetry"]["dq_pilot_generation"]["termination_reason"] == termination
    result = workers.validate(operation, terminal)
    assert result == dq.abstention_result(raw, termination, blocks.digest(payload["panel"]), contract=contract)
    (private / "native-output.json").write_text("{}")
    assert workers.execute(operation, payload, Event())["status"] == "INVALID_QUESTION"

    native.update(status="FAILED", result=None)
    assert workers.execute(operation, payload, Event())["status"] == "FAILED"
    decision = json.dumps({
        "request_sha256": request_hash, "raw_commit_sha256": commit_hash,
        "decision": "REJECT", "publishable": False,
    }).encode()
    (tmp_path / "host-decision.json").write_bytes(decision)
    (tmp_path / "terminal-commit.json").write_text(json.dumps({
        "contract_version": "dq-pilot-generation-terminal-commit-v1",
        "status": "HOST_REJECTED", "request_sha256": request_hash,
        "refs": {"host_decision_sha256": sha256(decision).hexdigest(), "raw_commit_sha256": commit_hash},
    }))
    assert workers.execute(operation, payload, Event())["status"] == "INVALID_QUESTION"
    invalid = "<think>Sin contraste.</think><no_useful_question>UNKNOWN</no_useful_question>"
    invalid_sha = sha256(invalid.encode()).hexdigest()
    invalid_raw = write("native-output.json", dict(request_sha256=request_hash, raw_output=invalid,
                                                  raw_output_sha256=invalid_sha))
    invalid_commit = write("raw-commit.json", dict(request_sha256=request_hash, raw_output_sha256=invalid_sha,
                                                  native_output_file_sha256=invalid_raw))
    rejected = json.loads(decision) | {"raw_commit_sha256": invalid_commit}
    rejected_bytes = json.dumps(rejected).encode()
    (tmp_path / "host-decision.json").write_bytes(rejected_bytes)
    terminal_path = tmp_path / "terminal-commit.json"
    rejected_terminal = json.loads(terminal_path.read_bytes())
    rejected_terminal["refs"] = {"host_decision_sha256": sha256(rejected_bytes).hexdigest(),
                                 "raw_commit_sha256": invalid_commit}
    terminal_path.write_text(json.dumps(rejected_terminal))
    assert workers.execute(operation, payload, Event())["status"] == "INVALID_ABSTENTION"
    native["status"] = "STOPPED_MEMORY"
    assert workers.execute(operation, payload, Event())["status"] == "STOPPED_MEMORY"


def test_runtime_patch_with_one_shot_double(tmp_path):
    import os
    from pathlib import Path
    import shutil
    import subprocess
    import sys

    root = Path(__file__).resolve().parents[4]
    source = root / ".runtime/dq-flex-batch-development/source/research"
    if not source.is_dir():
        pytest.skip("El snapshot de referencia es local y está fuera de Git")
    ignore = shutil.ignore_patterns("__pycache__", "*.orig")
    shutil.copytree(source, tmp_path / "research", ignore=ignore)
    shutil.copytree(source.parent / "src", tmp_path / "src", ignore=ignore)
    shutil.copy2(root / "src/tfg_phase0/dq_flexible_abstention.py", tmp_path / "src/tfg_phase0")
    subprocess.run(
        ["patch", "-p1", "-i", str(root / "scripts/dialogue_flexible_abstention.patch")],
        cwd=tmp_path, check=True, capture_output=True,
    )
    script = """
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from research import dq_pilot_gb10_runtime_v1 as runtime
from research.dq_pilot_supervised_visual_v1 import project_question
from src.tfg_phase0 import dq_flexible_abstention as dq

raw = "<think>Vistas similares.</think><no_useful_question>sin_contraste_adicional</no_useful_question>"
question = "<think>Hay contraste.</think><question>¿Cómo son las fachadas de la plaza?</question>"
media = []
for index in range(1, 11):
    image = bytes([index])
    path = f"image-{index}.fixture"
    Path(path).write_bytes(image)
    media.append(dict(image_ref=f"I{index}", candidate_ref=f"C{index}", logical_path=path,
                      sha256=sha256(image).hexdigest(), size_bytes=len(image)))
hash_text = lambda value: sha256(value.encode()).hexdigest()
history = "Descripción original: Estoy en la plaza."
base = {
    "schema_version": "1.0", "contract_version": runtime.REQUEST_CONTRACT, "round_index": 0,
    "session_id": "dq-dev-b-flexible-12345678-1234-1234-1234-123456789abc",
    "generation": runtime.GENERATION, "images": media,
    "source_panel_sha256": hash_text("panel"), "source_ranking_sha256": hash_text("ranking"),
    "processor_expectation": {"profile": "dq-development-profile-b"},
    "history": dict(native_text=history, sha256=hash_text(history), prior_questions=[], turn_count=0),
    "constraints": dict.fromkeys(("ground_truth_used", "coordinates_sent", "ranks_sent", "scores_sent",
                                  "answerer_used", "cmpl_used", "question_templates_used", "translation_performed"), False),
}
keys = ("runtime", "runtime_implementation", "checkpoint_manifest", "worker", "execution_supervisor",
        "panel_artifact", "ranking_artifact", "configuration", "preflight")
identities = dict.fromkeys((name + "_sha256" for name in keys), hash_text("fixture"))
for index, (enabled, output, stop) in enumerate((
    (True, raw, dq.ABSTENTION_CLOSED),
    (True, question, dq.QUESTION_CLOSED),
    (False, question, dq.QUESTION_CLOSED),
    (False, raw, "eos_or_stop_token"),
)):
    request = dict(base)
    if enabled:
        request.update(automatic_abstention=True, accumulated_description="A pedestrian plaza.")
    prompt = runtime.concise_request_messages(request)
    messages = prompt.pop("messages")
    assert (messages[0]["content"] == dq.SYSTEM_PROMPT) == enabled
    user = messages[1]["content"]
    assert len([part for part in user if part["type"] == "image"]) == 10
    assert history in user[-1]["text"]
    assert ("A pedestrian plaza." in user[-1]["text"]) == enabled
    request.update(native_messages=messages, native_prompt_identity=prompt)
    request["request_id"] = "dq-pilot13-round-request-sha256-" + sha256(runtime.canonical(request)).hexdigest()
    path = Path("request.json")
    path.write_bytes(runtime.canonical(request))
    output_root = Path(f"operation-{index}")
    backend = Mock()
    backend.load.return_value = {}
    backend.generate.return_value = {"raw_output": output, "termination_reason": stop}
    backend.release.return_value = {}
    backend.resource_snapshot.return_value = {}
    stage = runtime.DQPilotRuntime(backend=backend, probe=SimpleNamespace(snapshot=dict),
        policy=runtime.RuntimePolicy(), outcome_schema={}, cpu_only=True)
    with patch.object(runtime, "validate_authorization"), patch.object(runtime, "evaluate_resource_guard", return_value=[]):
        try:
            result = stage.execute(request_path=path, authorization={}, identities=identities, operation_root=output_root)
        except runtime.DQPilotRuntimeError as error:
            assert index == 3 and error.code == "PUBLIC_OUTPUT_INVALID"
        else:
            assert index != 3
            expected = {"input": {"request": request, "request_sha256": sha256(path.read_bytes()).hexdigest(),
                         "panel_sha256": base["source_panel_sha256"], "ranking_sha256": base["source_ranking_sha256"]}}
            assert project_question(expected, result) == result
            assert (result.get("kind") == "no_useful_question") == (index == 0)
            assert (result["question"] is None) == (index == 0)
            assert json.loads((output_root / "terminal-commit.json").read_text())["status"] == "PUBLISHED"
    assert backend.generate.call_count == 1
"""
    process = subprocess.run(
        [sys.executable, "-B", "-c", script], cwd=tmp_path, text=True, capture_output=True,
        env={**os.environ, "PYTHONPATH": str(root)}, timeout=30,
    )
    assert process.returncode == 0, process.stdout + process.stderr
