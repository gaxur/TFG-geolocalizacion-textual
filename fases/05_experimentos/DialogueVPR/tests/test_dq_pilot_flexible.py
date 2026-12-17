from importlib import import_module
import pytest

from research.dq_pilot_flexible_v1 import confirm_flexible_review, project_flexible_round
from research.dq_pilot_zero_shot_v1 import DQPilotHostError, canonical_sha256, sha256_text

Q2 = ("¿Qué material se usa para el pavimento en la plaza? "
      "¿Es de baldosas grandes, de adoquines, de piedra o de hormigón?")


def project(question, *, history=(), maximum=3, index=None):
    raw = f"<think>Una diferencia en el pavimento.</think>\n<question>{question}</question>"
    request = {
        "round_index": len(history) if index is None else index,
        "history": {"turn_count": len(history), "prior_questions": history},
        "request_id": "fixture",
        "source_panel_sha256": "a" * 64,
        "source_ranking_sha256": "b" * 64,
    }
    return project_flexible_round(raw, request=request, request_sha256="c" * 64, maximum=maximum)


def test_q2_literal_projects_one_joint_answer_and_preserves_provenance():
    plan = project(Q2, history=["¿Cómo son las fachadas?"])
    assert plan["main_question"] == Q2.split("? ")[0] + "?"
    assert plan["clarifications"] == [Q2.split("? ")[1]]
    assert plan["public_question"] == Q2
    assert plan["answer_count"] == 1
    assert plan["automatic_approval"] is False
    assert plan["stage_before"] == "E1"
    assert plan["stage_after"] == "E2"
    assert plan["native_output_sha256"] == sha256_text(
        f"<think>Una diferencia en el pavimento.</think>\n<question>{Q2}</question>"
    )
    assert "Una diferencia" not in str(plan)


@pytest.mark.parametrize("extra, error", [
    ("¿Hay una fuente?", "clarification_unlinked"),
    ("¿Es de la imagen I2?", "ambiguous_reference"),
    ("¿Es de", "incomplete"),
    ("¿Es de?", "incomplete"),
    ("¿Es de piedra? Texto sobrante", "incomplete"),
    ("¿Es de piedra? ¿Es de piedra?", "redundant"),
    ("¿Es de piedra? ¿Es liso? ¿Es rojizo?", "interrogative_limit"),
])
def test_rejects_bad_clarifications(extra, error):
    with pytest.raises(DQPilotHostError, match=error):
        project(f"¿Cómo es el pavimento? {extra}")


def test_three_round_boundary_and_history_duplicates():
    first = "¿Cómo es el pavimento?"
    second = Q2
    third = "¿Qué altura tienen los edificios?"
    stages = [project(first), project(second, history=[first]), project(third, history=[first, second])]
    assert [stages[0]["stage_before"], *[r["stage_after"] for r in stages]] == ["E0", "E1", "E2", "E3"]
    with pytest.raises(DQPilotHostError, match="round_history_invalid"):
        project("¿Hay soportales?", history=[first, second, third])
    with pytest.raises(DQPilotHostError, match="redundant"):
        project("¿Es de baldosas grandes, de adoquines, de piedra o de hormigón?", history=[Q2])
    with pytest.raises(DQPilotHostError, match="interrogative_limit"):
        project(Q2, maximum=1)


def test_reviewer_verifies_visual_relationship_and_can_reject_same_shape():
    plan = project("¿Cómo es el pavimento? ¿Es alta la torre cercana?")
    checks = dict(same_visual_referent=False, nonredundant=True, grounded_options_or_neutral=True,
                  discriminative=True, human_answerable=True)
    receipt = dict(round_sha256=canonical_sha256(plan), ground_truth_used=False, reviewer="fixture", checks=checks)
    with pytest.raises(DQPilotHostError, match="directed_review_required"):
        confirm_flexible_review(plan, receipt)
    valid = project(Q2)
    confirm_flexible_review(valid, dict(receipt, round_sha256=canonical_sha256(valid),
                                       checks=dict(checks, same_visual_referent=True)))
    with pytest.raises(DQPilotHostError, match="directed_review_required"):
        confirm_flexible_review(plan, dict(receipt, checks=dict(checks, same_visual_referent=True), round_sha256="0"*64))


def test_flexible_rounds_drive_existing_controller_offline(tmp_path, monkeypatch):
    import json

    from research.dq_pilot_generation_transaction_v1 import GenerationTransaction
    from research.dq_pilot_iterative_controller_v1 import digest
    prepare = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot12_iterative_controller").prepare

    controller, store, ports = prepare(tmp_path, invalid_round="pending")
    questions = ["¿Cómo son las fachadas?", Q2, "¿Hay soportales en la plaza?"]
    answers = ["Son lisas.", "El pavimento es de adoquines.", "No veo soportales."]
    raw_outputs = []

    def generate(*, round_index, panel, dialogue_history, operation_root, **_):
        raw = f"<think>Contraste del fixture.</think><question>{questions[round_index]}</question>"
        raw_outputs.append(raw)
        request = {
            "round_index": round_index,
            "history": {"turn_count": len(dialogue_history),
                        "prior_questions": [row["question_original"] for row in dialogue_history]},
            "request_id": f"fixture-{round_index}",
            "source_panel_sha256": digest(panel),
            "source_ranking_sha256": panel["source_ranking_sha256"],
        }
        request_sha = canonical_sha256(request)
        transaction = GenerationTransaction.prepare(operation_root, request_sha256=request_sha,
                                                     request_id=request["request_id"])
        transaction.mark_generate_started()
        private = transaction.commit_private(raw, {})
        projection = project_flexible_round(raw, request=request, request_sha256=request_sha)
        return {
            "question": projection["public_question"], "projection": projection,
            "source_ranking_sha256": projection["ranking_sha256"], "panel_sha256": projection["panel_sha256"],
            "private_output_retained": True, "reasoning_public": False, **private,
        }

    # Simula la identidad ES confirmada del piloto supervisado con el controlador de fixtures.
    def present(store, state, *, round_index, panel, question, round_record):
        store.transition(state, "SPANISH_TRANSLATION")
        return controller._present_translation(store, state, round_index=round_index, panel=panel,
                                               question=question, translation={"translated_question": question})

    monkeypatch.setattr(controller.questioner, "generate", generate)
    monkeypatch.setattr(controller, "_translate_and_present", present)
    state = controller.start(store)
    for index, (question, answer) in enumerate(zip(questions, answers, strict=True)):
        assert state["controller_state"] == "AWAITING_QUESTION_REVIEW"
        path = store.root / f"rounds/round-{index}/dq-generation.json"
        generation = json.loads(path.read_text())
        projection = generation["projection"]
        receipt = dict(
            round_sha256=canonical_sha256(projection), reviewer="fixture", ground_truth_used=False,
            checks=dict(same_visual_referent=True, nonredundant=True, grounded_options_or_neutral=True,
                        discriminative=True, human_answerable=True),
        )
        confirm_flexible_review(projection, receipt)
        state = controller.apply_question_review(
            store, approved=True, review=dict(receipt, generation_sha256=digest(generation),
                                               panel_sha256=projection["panel_sha256"]),
        )
        assert state["pending_question"]["question_es"] == question
        assert len(state["turns"]) == index + 1
        state = controller.answer(store, answer_literal=answer)

    assert state["controller_state"] == "COMPLETED"
    assert state["questions_asked"] == 3
    assert [row["round_index"] for row in state["rounds"]] == [0, 1, 2, 3]
    assert [i for i, *_ in ports[0].calls] == [0, 1, 2, 3]
    assert [i for i, *_ in ports[1].calls] == [0, 1, 2, 3]
    assert [row["answer"]["literal"] for row in state["turns"]] == answers
    for index in range(4):
        round_dir = store.root / f"rounds/round-{index}"
        assert (round_dir / "ct2l-ranking.json").exists()
        assert (round_dir / "top-n-reserve.json").exists()
        if index < 3:
            private_path = round_dir / "dq-operation/private/native-output.json"
            assert json.loads(private_path.read_text())["raw_output"] == raw_outputs[index]
            assert private_path.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("termination", ["eos_or_stop_token", "maximum_new_tokens"])
def test_concise_cpu_worker_accepts_flexible_shape_and_preserves_raw_on_truncation(tmp_path, monkeypatch, termination):
    import json

    from research.dq_pilot_cpu_resident import VARIANT, cpu_runtime
    from research.dq_pilot_flexible_v1 import build_concise_messages
    from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntimeError, load_and_validate_request
    from research.dq_pilot_supervised_visual_v1 import ContractError, digest, native_bytes, project_question
    fixture = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot14_gb10_runtime")

    request_path = fixture.write_request(tmp_path / "request")
    request = json.loads(request_path.read_bytes())
    request["session_id"] = "dq-flex-cpu-11111111-2222-4333-8444-555555555555"
    native = build_concise_messages(image_refs=["I1", "I2", "I3", "I4"],
                                   dialogue_history=request["history"]["native_text"])
    request.update(native_messages=native.pop("messages"), native_prompt_identity=native)

    def seal():
        request.pop("request_id", None)
        request["request_id"] = "dq-pilot13-round-request-sha256-" + digest(request)
        request_path.write_bytes(native_bytes(request))

    request["native_messages"][0]["content"] += " Inyectado."
    seal()
    with pytest.raises(DQPilotRuntimeError, match="prompt Flexible divergente"):
        load_and_validate_request(request_path)
    request["native_messages"][0]["content"] = request["native_messages"][0]["content"].removesuffix(" Inyectado.")
    seal()

    backend = fixture.Backend()
    raw = f"<think>Detalle breve.</think><question>{Q2}</question>"
    monkeypatch.setattr(backend, "generate", lambda **_: {"raw_output": raw, "termination_reason": termination})
    output = tmp_path / "out"
    authorization = dict(fixture.authorization(request_path, mode="one_shot", output_root=output),
                         gpu_authorized=False, execution_variant=VARIANT)
    runtime = cpu_runtime(backend=backend, probe=fixture.Probe(), outcome_schema=fixture.SCHEMA, keep_resident=False)
    try:
        def execute():
            return runtime.execute(request_path=request_path, authorization=authorization,
                                   identities=authorization, operation_root=output)

        if termination == "eos_or_stop_token":
            result = execute()
            inp = dict(request=request, request_sha256=result["request_sha256"],
                       panel_sha256=result["panel_sha256"], ranking_sha256=result["source_ranking_sha256"])
            assert project_question({"input": inp}, result)["question"] == Q2
            legacy_request = dict(request, session_id="legacy")
            with pytest.raises(ContractError):
                project_question({"input": dict(inp, request=legacy_request)}, result)
        else:
            with pytest.raises(DQPilotRuntimeError, match="termination_incomplete"):
                execute()
            assert not (output / "generation-projection.json").exists()
        assert json.loads((output / "private/native-output.json").read_text())["raw_output"] == raw
    finally:
        runtime.close()
