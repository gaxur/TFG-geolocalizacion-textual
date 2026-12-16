"""Regresiones del perfil de continuidad para las tres rondas de desarrollo."""
from hashlib import sha256
import json

import pytest

from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.dq_personal_observation import (
    extract_public_interrogative, neutral_last_attempt, neutral_retry_lexicon, observer_side_conflict, pending_question_label,
    personal_observer_prompt, question_label_fragments, recover_question_envelope, rejected_question_key,
    rejected_scene_qualifiers, rejected_type_openers,
)
from src.tfg_phase0.dq_personal_panels import complete_truncated_panel


def test_observer_side_conflict_preserves_the_referent_and_frame():
    account = ["A mi derecha hay una fachada gris de piedra con ventanas anchas arriba."]
    assert observer_side_conflict(
        "¿Qué tipo de fachada gris de piedra con ventanas anchas arriba se puede ver a la izquierda?", account)
    assert not observer_side_conflict(
        "¿Qué tipo de fachada gris de piedra con ventanas anchas arriba hay a la derecha?", account)
    assert not observer_side_conflict(
        "¿Ves otra fachada gris de piedra con ventanas anchas arriba a la izquierda?", account)
    assert not observer_side_conflict(
        "¿Está la fachada gris de piedra con ventanas anchas arriba a la izquierda del puente?", account)
    assert not observer_side_conflict("¿Qué color tiene la puerta a la izquierda?", account)


def test_prompt_keeps_witness_history_and_explains_retry():
    history = "Relato: Hay un arco.\nPregunta: ¿Es de piedra el arco?\nRespuesta: No lo distingo."
    native = {"messages": [{"content": "old"}, {"content": [{"type": "image"}, {"text": "old"}]}]}
    request = {"question_recovery": {"retry": "semantic",
                                    "review_issue": "nonredundant",
                                    "rejected_question": "¿El arco es de piedra?"}}
    personal_observer_prompt(native, request, {"nonredundant": "Pide otro dato."}, context_text=history,
                             focus={"referent": "un arco", "property": "forma"})
    parts = native["messages"][1]["content"]
    assert parts[0] == {"type": "image"}
    assert history in parts[1]["text"]
    assert "«forma»" in parts[1]["text"]
    assert request["question_recovery"]["rejected_question"] in parts[1]["text"]
    assert "dentro de <question> y </question>" in native["messages"][0]["content"]


def test_rejected_question_key_ignores_only_generic_location():
    original = "¿Qué tipo de árboles hay a ambos lados del camino?"
    key = rejected_question_key(original.encode())
    assert key == rejected_question_key(original.replace("?", " en la escena?").encode())
    assert key == rejected_question_key(original.replace("?", " aquí?").encode())
    assert key != rejected_question_key(original.replace("?", " junto a los escalones?").encode())
    assert key != rejected_question_key(original.replace("ambos lados", "la derecha").encode())


def test_rejected_type_openers_apply_to_unsupported_premise_on_retry():
    issue = {"retry": "semantic", "review_issue": "grounded_options_or_neutral",
             "rejected_question": "¿Qué tipo de árboles hay a ambos lados del camino?"}
    phrases = rejected_type_openers(issue)
    assert "¿qué tipo de árboles" in phrases and "¿qué clase de los árboles" in phrases
    assert "¿ves árboles" not in phrases and "¿qué tipo de arcos" not in phrases
    assert not rejected_type_openers({**issue, "review_issue": "human_answerable"})


def test_last_retry_changes_the_unsupported_scene_assumption():
    issue = {"retry": "semantic", "review_issue": "grounded_options_or_neutral",
             "rejected_question": "¿Qué tipo de árboles se pueden ver en el parque?",
             "previous_rejections": ["¿Qué tipo de camino hay en el parque?"]}
    assert "¿qué tipo de camino" in rejected_type_openers(issue)
    assert " en el parque" in rejected_scene_qualifiers(issue)
    assert " junto al camino" not in rejected_scene_qualifiers(issue)
    assert not neutral_last_attempt(issue)
    assert neutral_last_attempt({**issue, "contingency": True})
    assert not neutral_last_attempt({**issue, "contingency": True, "review_issue": "nonredundant"})


def test_last_retry_avoids_presence_of_referents_mentioned_in_the_literal_testimony():
    request = {"iterative_context": {"original": "Delante hay una barandilla. Detrás se ve un camino recto.",
                                    "turns": [{"question": "¿Se ve una fuente?", "answer": "Hay un sendero."}]}}
    openings = {"¿Hay un".encode(), "¿Ves alguna".encode()}
    bans = neutral_retry_lexicon(request, openings)
    assert "¿hay un camino" in bans
    assert "¿ves alguna barandilla" in bans
    assert "¿hay un sendero" in bans
    assert "¿ves alguna fuente" not in bans
    assert neutral_retry_lexicon({"history": {"native_text": "Witness: Veo el arco."}}, openings) == (
        "¿hay un arco", "¿ves alguna arco",
    )


@pytest.mark.parametrize("raw", [
    "¿De qué color es el muro?",
    "<think>color</think>¿De qué color es el muro?",
    "<think>color</think><question>¿De qué color es el muro?",
    "<question>¿De qué color es el muro?</question>",
])
def test_literal_envelope_recovery_preserves_span(raw):
    literal, (start, end) = extract_public_interrogative(raw)
    assert literal == "¿De qué color es el muro?"
    assert raw[start:end] == literal


@pytest.mark.parametrize("raw", [
    "<think>¿De qué color es el muro?</think>",
    "<question>¿Hay un muro? ¿De qué color es?</question>",
    "Recomiendo preguntar: ¿Hay un muro?",
    "<think>dato <question>¿Hay un muro?",
    "<question>¿De qué color",
])
def test_ambiguous_or_incomplete_raw_has_no_recovery(raw):
    assert extract_public_interrogative(raw) is None


def test_recovery_requires_release_valid_projection_and_native_commit(tmp_path):
    request = {"round_index": 1, "history": {"prior_questions": ["¿Ves un puente?"], "turn_count": 1},
               "request_id": "id", "source_panel_sha256": "a" * 64, "source_ranking_sha256": "b" * 64}
    request_hash = "c" * 64
    post = {"stop_reason": None, "timed_out": False, "process": {"oom_killed": False}, "cuda_pids": [],
            "worker_close_verified": True, "resource_release_verified": True}
    native = {"evidence": {"postflight_sha256": blocks.digest(post)}}
    (tmp_path / "private").mkdir()

    def commit_raw(text):
        def put(path, content):
            raw = json.dumps(content).encode()
            (tmp_path / path).write_bytes(raw)
            return sha256(raw).hexdigest()

        file_hash = put("private/native-output.json", {"request_sha256": request_hash, "raw_output": text})
        commit = put("private/raw-commit.json", {"request_sha256": request_hash,
            "native_output_file_sha256": file_hash, "raw_output_sha256": blocks.text_digest(text)})
        decision = put("host-decision.json", {"request_sha256": request_hash, "raw_commit_sha256": commit,
            "reason_codes": ["native_output:format_invalid"], "decision": "REJECT", "publishable": False})
        put("terminal-commit.json", {"contract_version": "dq-pilot-generation-terminal-commit-v1",
            "status": "HOST_REJECTED", "request_sha256": request_hash,
            "refs": {"host_decision_sha256": decision, "raw_commit_sha256": commit}})

    commit_raw("¿De qué material es el puente?")
    recovery = recover_question_envelope(tmp_path, native, request, request_hash, post)
    assert recovery["literal"] == recovery["projection"]["main_question"]
    assert recovery["automatic_approval"] is False
    assert recover_question_envelope(tmp_path, native, request, request_hash, {**post, "cuda_pids": [42]}) is None
    (tmp_path / "private/native-output.json").write_text("{}")
    assert recover_question_envelope(tmp_path, native, request, request_hash, post) is None
    for invalid in ("¿Ves un puente?", "¿Qué se ve en la imagen?", "¿Hay un coche aparcado?"):
        commit_raw(invalid)
        assert recover_question_envelope(tmp_path, native, request, request_hash, post) is None


def test_panel_recovery_uses_the_remaining_budget_inside_original_boxes():
    cell = (0, 0, 1, 1)
    original = {"west": -1, "south": -1, "east": 2, "north": 2}
    candidates = [{"candidate_id": key} for key in ("first", "second", "complete", "covered")]
    cells = {row["candidate_id"]: cell for row in candidates}
    pages = {key: {"status": "partial", "bbox": original} for key in cells}
    pages["complete"]["status"] = "complete"
    probes = []

    def probe(bbox):
        probes.append(bbox)
        return {"bbox": bbox, "status": "complete"}, True

    result = complete_truncated_panel(candidates, cells, {"covered": ["view"]}, pages,
                                      maximum=7, bounds=lambda bounds: bounds, probe=probe)
    assert [row["candidate_id"] for row in result] == ["first", "second", "first"]
    assert probes[0] == {"west": 0, "south": 0, "east": 1, "north": 1}
    assert probes[2] == {"west": -.5, "south": -.5, "east": 1.5, "north": 1.5}
    denied = complete_truncated_panel(
        candidates, cells, {}, pages, maximum=10, bounds=lambda bounds: bounds,
        probe=lambda bbox: ({"bbox": bbox, "status": "error"}, False))
    assert len(denied) == 1

def test_question_label_can_only_be_required_after_closed_thought():
    label = b"<question>"
    vocabulary = [(index, bytes([character])) for index, character in enumerate(label)]
    fragments = question_label_fragments([*vocabulary, (99, b"<question>Wrong")])
    for index in range(len(label)):
        suffix = pending_question_label(b"<think>New detail</think> " + label[:index])
        assert suffix == label[index:]
        assert index in fragments[suffix]
        assert 99 not in fragments[suffix]
    for output in (b"<think>unfinished", b"<think>detail</think><question>", b"public", b"<think>x</think> text"):
        assert pending_question_label(output) is None


@pytest.mark.parametrize("count", (0, 1, 2, 3, 6, 7, 8, 9, 10))
def test_variable_layout_uses_only_admitted_images_in_rank_order(count):
    from research.dq_pilot_e1_multivisual import adaptive_messages, request_image_layout
    from src.tfg_phase0.dq_personal_observation import POLICY

    request = {
        "session_id": "dq-dev-b-flexible-6c8c0b9f-eb68-4f91-b184-cd0829d7de84",
        "visual_profile": "B_adaptive",
        "question_recovery": {"version": POLICY},
        "missing_candidate_refs": [f"C{index}" for index in range(1, 11 - count)],
    }
    expected = [(f"I{index}", f"C{index}") for index in range(11 - count, 11)]
    assert request_image_layout(request) == expected
    messages = {"messages": [{}, {"content": [{"type": "text", "text": "Instrucción"},
                                             {"type": "text", "text": "Relato y respuestas"}]}]}
    content = adaptive_messages(messages, request)["messages"][1]["content"]
    assert [row["image_ref"] for row in content if row["type"] == "image"] == [a for a, _ in expected]
    assert content[-1]["text"] == "Relato y respuestas"
    if count < 9:
        request.pop("question_recovery")
        with pytest.raises(ValueError, match="cobertura adaptativa"):
            request_image_layout(request)


def test_third_attempt_requires_the_personal_budget_and_both_releases(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from scripts import personal_dq_cpu as cpu

    first = {"code": "STOPPED_MEMORY", "category": "computational"}
    second = {"code": "INVALID_QUESTION", "category": "semantic"}
    session = {"question_recoveries": {"1": [first, second]}}
    directory = tmp_path / "dq-q2-slot3"
    checked = []

    def release(session, index, attempt, prior, lease, operations):
        checked.append((prior.name, attempt))
        if attempt is first:
            return {"status": "STOPPED_MEMORY", "device": cpu.dq.PROFILE}
        return {"status": "SUCCEEDED", "device": cpu.VARIANT}

    monkeypatch.setattr(cpu, "_released_attempt", release)
    sample = SimpleNamespace(sample=lambda **_: {"host_available_bytes": cpu.MIN_AVAILABLE})
    monkeypatch.setattr(cpu.dq.host, "ProcSampleProvider", lambda: sample)
    with pytest.raises(ValueError, match="presupuesto"):
        cpu.recovery_parent(session, 1, directory, None, tmp_path)
    assert not checked
    session["question_maximum_attempts"] = 3
    cpu_parent, contingency = cpu.recovery_parent(session, 1, directory, None, tmp_path)
    assert checked == [("dq-q2-slot1", first), ("dq-q2-slot2", second)]
    assert cpu_parent == contingency
    assert contingency["attempt"] == 3 and contingency["device"] == cpu.VARIANT

    directory.mkdir()
    (directory / "contingency-recovery.json").write_text(json.dumps(contingency))
    sample.sample = lambda **_: {"host_available_bytes": cpu.MIN_AVAILABLE - 1}
    assert cpu.recovery_parent(session, 1, directory, None, tmp_path) == (cpu_parent, contingency)

    def missing_release(session, index, attempt, prior, lease, operations):
        if attempt is second:
            raise OSError("Falta el recibo")
        return {"status": "STOPPED_MEMORY", "device": cpu.dq.PROFILE}

    monkeypatch.setattr(cpu, "_released_attempt", missing_release)
    with pytest.raises(OSError, match="Falta"):
        cpu.recovery_parent(session, 1, directory, None, tmp_path)


def test_third_semantic_attempt_keeps_gb10_after_a_successful_native_retry(monkeypatch, tmp_path):
    from scripts import personal_dq_cpu as cpu

    session = {"question_recoveries": {"2": [
        {"code": "STOPPED_MEMORY", "category": "computational"},
        {"code": "INVALID_QUESTION", "category": "semantic"},
    ]}, "question_maximum_attempts": 3}
    verified = {
        "dq-q3-slot1": {"status": "STOPPED_MEMORY", "device": cpu.dq.PROFILE},
        "dq-q3-slot2": {"status": "SUCCEEDED", "device": cpu.dq.PROFILE, "review_release": {"sha256": "review"}},
    }

    def release(session, index, attempt, prior, lease, operations):
        return verified[prior.name]

    monkeypatch.setattr(cpu, "_released_attempt", release)
    parent, contingency = cpu.recovery_parent(session, 2, tmp_path / "dq-q3-slot3", None, tmp_path,
                                              retain_gb10_after_semantic=True)
    assert parent is None
    assert contingency == {"device": cpu.dq.PROFILE, "previous": list(verified.values()), "round": 3, "attempt": 3}


@pytest.mark.parametrize("source", ["question_structure", "question_repetition"])
def test_locally_rejected_question_keeps_retry_eligible(tmp_path, source):
    from types import SimpleNamespace

    from scripts import personal_dq_cpu as cpu

    local = {"source": source, "status": "REJECTED", "review_issue": "nonredundant"}
    native = {"status": "SUCCEEDED", "operation_sha256": "packet"}
    record = {"operation": {"operation_id": "question"}, "question_review": local,
              "terminal": {"released": True, "telemetry": {"supervisor_terminal": native}}}
    attempt = {"category": "semantic", "code": "INVALID_QUESTION", "attempt": record}
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json")
    session = {"id": "session"}
    prior = tmp_path / "slot2"
    packet = prior / "packets" / "packet"
    packet.mkdir(parents=True)
    expected = {"stage": "E1", "operation_id": "question", "input": {"pgx_session_id": "session",
                "request": {"question_recovery": {"version": cpu.POLICY}}}}
    key = cpu.dq.digest(expected)
    native["operation_sha256"] = key
    execution = {"cgroup_path": "/removed-test-dq-cgroup", "execution_id": "execution", "lease_id": "lease"}
    release = {"terminal_sha256": cpu.dq.digest(native), "cgroup_state": "removed", "execution_id": "execution",
               "lease": {"operation_sha256": key, "lease_id": "lease"}}
    for path, data in (
        (packet / "pending.json", {"expected": expected, "plan": {"execution_variant": cpu.VARIANT}}),
        (prior / "native.json", native),
        (lease.root / f"{key}.release.json", release),
        (lease.root / f"{key}.execution.json", execution),
    ):
        path.write_text(json.dumps(data))
    operations = tmp_path / "operations"
    proof = cpu._released_attempt(session, 1, attempt, prior, lease, operations)
    assert proof["local_rejection"] == local
    (operations / "question" / "revision-local").mkdir(parents=True)
    with pytest.raises(ValueError, match="artefactos"):
        cpu._released_attempt(session, 1, attempt, prior, lease, operations)


def test_cpu_first_in_a_later_round_requires_a_released_gb10_veto_and_an_admitted_cpu_question(monkeypatch, tmp_path):
    from scripts import personal_dq_cpu as cpu

    question = "¿De qué color es el muro?"
    accepted = {"operation": {"stage": "question", "round": 0, "session_id": "test"},
                "question_admission": {"level": "B"}, "terminal": {"result": {"main_question": question}}}
    veto = {"code": "STOPPED_MEMORY"}
    session = {"id": "test", "question_maximum_attempts": 3, "question_recoveries": {"0": [veto]},
               "turns": [{"round": 1, "question": question, "answer": "Es gris."}], "workers": [accepted]}
    calls = []

    def generator(current, index, record, directory, lease, statuses):
        calls.append(directory.name)
        assert current is session and index == 0 and record is accepted and statuses == ("SUCCEEDED",)
        return {"device": cpu.VARIANT, "status": "SUCCEEDED"}

    def stopped(current, index, failed, directory, lease, operations):
        calls.append(directory.name)
        assert current is session and index == 0 and failed is veto
        return {"device": cpu.dq.PROFILE, "status": "STOPPED_MEMORY"}

    monkeypatch.setattr(cpu, "_generator_release", generator)
    monkeypatch.setattr(cpu, "_released_attempt", stopped)
    monkeypatch.setattr(cpu, "_review_release", lambda *args, status: {"review": status})
    next_slot = tmp_path / "dq-q2-slot1"
    assert cpu.recovery_parent(session, 1, next_slot, None, tmp_path) == (None, None)
    assert not calls
    proof, contingency = cpu.recovery_parent(session, 1, next_slot, None, tmp_path, cpu_from_prior_round=True)
    assert calls == ["dq-q1-slot2", "dq-q1-slot1"]
    assert contingency is None
    assert (proof["round"], proof["prior_round"], proof["attempt"]) == (2, 1, 1)
    assert proof["review_release"] == {"review": "ACCEPTED"}
    accepted["question_admission"]["level"] = "C"
    assert cpu.recovery_parent(session, 1, next_slot, None, tmp_path, cpu_from_prior_round=True) == (None, None)


def test_cpu_first_plan_binds_the_prior_round_proof(monkeypatch):
    from scripts import personal_dq_cpu as cpu

    monkeypatch.setattr(cpu.dq, "expected_plan", lambda *args, **kwargs: {})
    expected = {"stage": "E1", "input": {"request": {"question_recovery": {"version": cpu.POLICY, "retry": None}}}}
    files = {"cpu_worker": "worker", "cpu_parent": "proof", "cpu_prior_round": "proof"}
    plan = cpu.build_plan(expected, files=files, image_id=None)
    assert plan["execution_variant"] == cpu.VARIANT and plan["memory_swap_max_bytes"] == 0
    with pytest.raises(ValueError, match="permiso"):
        cpu.build_plan({**expected, "stage": "E0"}, files=files, image_id=None)
    with pytest.raises(ValueError, match="permiso"):
        cpu.build_plan(expected, files={**files, "cpu_prior_round": "other"}, image_id=None)


def test_novelty_context_keeps_type_and_history_but_excludes_bare_presence():
    from scripts.personal_review_worker import novelty_context, presence_citation_for_type

    question = "¿Qué tipo de balcón se puede ver sobre el paso ancho?"
    mention = "Sobre el paso hay un balcón con barandilla."
    category = "Sobre el paso aparece un balcón corrido."
    turns = [{"question": question, "clarifications": [], "answer": category}]
    request = {"question": question, "description": f"{mention} {category}", "turns": turns}

    assert presence_citation_for_type(question, mention)
    assert not presence_citation_for_type(question, category)
    assert not presence_citation_for_type("¿Qué tipo de suelo hay?", "Hay un suelo con losas grises.")
    assert novelty_context(request)["relato_del_testigo"] == category
    assert novelty_context(request)["conversacion_anterior"] == turns
