from importlib import import_module
from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection
from backend.atlas_api.dialogue_workers import StageStopped
from src.tfg_phase0 import dialogue_text_blocks as blocks


@pytest.fixture
def projection():
    ids = tuple(f"cell-{index:02}" for index in range(52))
    identity = {"gallery_id": "fixture", "candidate_count": len(ids)}
    return ReleasedProjection(SimpleNamespace(ids=ids, area={"catalog_identity": identity}, seal="a" * 64))


def test_qwen_projection_validates_format_and_original_text(projection):
    request = blocks.cartographic_request(blocks.begin_cartographic("fixture", "Veo una puerta."), [], arm="common")
    text = '[{"turn":0,"units":[{"text":"I see a door.","replaces":[]}]}]'
    result = {"text": text, "text_sha256": blocks.text_digest(text), "prompt_version": request["prompt_version"],
              "raw_output": " " + text, "producer": "Qwen/Qwen3-8B"}
    operation = {"stage": "text"}
    assert projection(operation, {"request": request}, result) == {
        "raw_output": result["raw_output"], "producer": "Qwen/Qwen3-8B"}
    with pytest.raises(StageStopped, match="Salida Qwen"):
        projection(operation, {"request": request}, {**result, "raw_output": "Different output"})


def test_ct2l_projection_preserves_the_full_ranking_and_handoff_identity(projection):
    rows = [{"candidate_id": cid, "rank": index, "cosine_similarity": 1 - index / 100,
             "latitude": 40.4 + index / 10000, "longitude": -3.7}
            for index, cid in enumerate(sorted(projection.candidate_ids), 1)]
    query = "I see a door."
    receipt = {"ranking": {"text_sha256": blocks.text_digest(query), "rows": rows,
                            "reserve": rows[:50], "top_k": rows[:10]}}
    operation = {"stage": "retrieval"}
    payload = {"query": {"text": query}, "catalog_identity": projection.identity}
    result = projection(operation, payload, receipt)
    assert result["native_ranking"]["ranking"] == rows
    assert result["native_ranking"]["profile_sha256"] == projection.profile_sha256
    assert result["native_ranking"]["reserve_top50"] == [row["candidate_id"] for row in rows[:50]]
    assert result["results"][0] == {"candidate_id": "cell-00", "rank": 1, "lat": 40.4001,
                                    "lon": -3.7, "score": 0.99}
    changed = deepcopy(receipt)
    changed["ranking"]["reserve"] = rows[1:51]
    with pytest.raises(StageStopped, match="Ranking fuera"):
        projection(operation, payload, changed)
    with pytest.raises(StageStopped, match="Ranking fuera"):
        projection(operation, {**payload, "query": {"text": "A different input"}}, receipt)

    cpu_projection = ReleasedProjection(SimpleNamespace(
        ids=projection.candidate_ids, area={"catalog_identity": projection.identity}, seal=projection.profile_sha256,
    ), require_cpu=True)
    profile = {"device": "CPU", "dtype": "float32", "threads": 4}
    assert cpu_projection(operation, payload, {**receipt, "runtime_profile": profile}) == {
        **result, "runtime_profile": profile,
    }
    for terminal in (receipt, {**receipt, "runtime_profile": {**profile, "threads": 8}}):
        with pytest.raises(StageStopped, match="CPU FP32 de cuatro hilos"):
            cpu_projection(operation, payload, terminal)


def test_dq_projection_preserves_the_question_and_binds_the_panel(projection):
    operation = {"stage": "question"}
    payload = {"panel": {"id": "fixture"}}
    result = {"question": "¿Cómo es la entrada?", "clarifications": ["¿De qué color es?"], "request_sha256": "b" * 64}
    assert projection(operation, payload, result) == {
        "main_question": result["question"], "clarifications": result["clarifications"],
        "validated": True, "panel_sha256": blocks.digest(payload["panel"])}
    with pytest.raises(StageStopped, match="Pregunta DQ-Pilot"):
        projection(operation, payload, {**result, "clarifications": [result["question"]]})


@pytest.mark.parametrize("stage,status,expected_status", [
    ("text", "SUCCEEDED", "ADMITTED_AND_RELEASED"),
    ("retrieval", "SUCCEEDED", "ADMITTED_AND_RELEASED"),
    ("question", "SUCCEEDED", "ADMITTED_AND_RELEASED"),
    ("question", "SUCCEEDED", "REJECTED_AND_RELEASED"),
    ("question", "INVALID_QUESTION", "REJECTED_AND_RELEASED"),
    ("question", "STOPPED_MEMORY", "TERMINAL_VETO"),
    ("question", "FAILED", "TERMINAL_VETO"),
    ("question", "TIMED_OUT", "TERMINAL_VETO"),
    ("question", "CANCELLED", "TERMINAL_VETO"),
    ("text", "STOPPED_MEMORY", "TERMINAL_VETO"),
    ("retrieval", "FAILED", "TERMINAL_VETO"),
])
def test_native_closure_uses_independent_receipt_and_private_request(
        tmp_path, projection, stage, status, expected_status):
    import os
    from uuid import uuid4
    from backend.atlas_api.dialogue_sessions import DialogueSessions
    from scripts.pgx_publish_reserved_operation import read_native_result
    from src.tfg_phase0 import qwen_cartographic_normalization as textual
    from src.tfg_phase0.development_dialogue_profile import bind_session, TEXT, VERSION
    from src.tfg_phase0.pgx_operational_registry import PendingEvidence
    from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest
    store = import_module("fases.04_integracion_ia.Infraestructura.tests.test_pgx_operation_mounts").store

    sid, local, uid = str(uuid4()), str(uuid4()), os.geteuid()
    structural = status == "SUCCEEDED" and expected_status == "REJECTED_AND_RELEASED"
    profile, permission = digest(3), digest(4)
    check = dict(id=sid, visual_profile="B_adaptive", visual_minimum=0, reserve_size=50,
                 flexible_units_only=True, question_policy=VERSION, status="running",
                 search_area=dict(catalog_identity=projection.identity, bbox=dict(south=-1, north=1, west=-1, east=1)))
    bind_session(check, units=TEXT, seal=profile)
    if stage == "text":
        slot, kind = "qwen-e0", "qwen-text"
        state = blocks.begin_cartographic(sid, "Veo una puerta.")
        payload = DialogueSessions.text_payload(dict(round=0, text_state=state))
        proof = dict(textual.format_binding(payload["request"]), stop_reason="eos", parser_can_end=True,
                     observed_eos_allowed=True)
        text = '[{"turn":0,"units":[{"text":"I see a door.","replaces":[]}]}]'
        result = dict(text=text, raw_output=text, prompt_version=payload["request"]["prompt_version"],
                      text_sha256=blocks.text_digest(text), producer="Qwen/Qwen3-8B", format_proof=proof)
    elif stage == "retrieval":
        slot, kind = "ct2l-e0", "ct2l-text"
        payload = dict(query=dict(text="I see a door."), reserve_size=50, catalog_identity=projection.identity)
        rows = [dict(candidate_id=cid, rank=i, cosine_similarity=1-i/100, latitude=0, longitude=0)
                for i,cid in enumerate(sorted(projection.candidate_ids), 1)]
        result = dict(ranking=dict(text_sha256=blocks.text_digest(payload["query"]["text"]), rows=rows,
                                  reserve=rows[:50], top_k=rows[:10]),
                      runtime_profile=dict(device="CPU", dtype="float32", threads=4))
    else:
        slot, kind = "dq-a1-q1", "dq-question"
        payload = dict(panel=dict(images=[]), original="Veo una plaza.", history=[],
                       question_recovery=dict(version=VERSION))
        question = "¿Ves árboles y puedes ver bancos?" if structural else "¿De qué color es la puerta?"
        result = dict(question=question, clarifications=[], request_sha256=digest(8))
    envelope = dict(session_id=sid, operation_id=local, stage=stage, source="supervised", round=0,
                    input_sha256=digest(payload))
    material = dict(profile=kind)
    scope = dict(session_id=sid, profile=kind)
    key = digest(scope)
    operation = dict(slot_id=slot, session_id=sid, authorization_sha256=permission, input_sha256=digest(payload))
    issued = dict(operation=operation, material=material, dispatch=dict(scope=scope,
                  approval=dict(operation_sha256=key, authority_sha256=permission)))
    issued["sha256"] = digest(issued)
    reserved = dict(issued_sha256=issued["sha256"], sha256=digest(11))
    delivery = dict(permission_sha256=permission, slot=slot, material=material, envelope=envelope)
    if stage == "question":
        delivery["dq_request_sha256"] = result["request_sha256"]
    captured = dict(operation=envelope, authority_sha256=permission, payload=payload)
    request_file = tmp_path/"requests"/(local+".json")
    store(request_file, captured)
    terminal_file = tmp_path/"state"/(key+".terminal.json")
    terminal_file.parent.mkdir(mode=0o700)
    checkpoint = tmp_path/"sessions"/(sid+".json")
    receipt = dict(operation_sha256=key, status=status, terminal_sha256=digest(12),
                   release_sha256=digest(13), reservation_sha256=digest(14))
    telemetry = dict(supervisor_terminal=receipt, pgx_authority_sha256=permission)
    output = {}
    if status == "SUCCEEDED":
        result.update(session_id=sid, operation_sha256=key, native_terminal_sha256=receipt["terminal_sha256"],
                      release_sha256=receipt["release_sha256"])
        receipt["output_sha256"] = store(tmp_path/"out"/(key+".json"), result)
        output = projection(envelope, payload, result)
        if stage == "text":
            assessment = DialogueSessions.contextual_assessment(payload, output)
            proposal, review = DialogueSessions.contextual_proposal(payload, output, assessment)
            accepted = blocks.accept(state, proposal, review, arm="common")
            check.update(text_admissions={"0":assessment}, text_state=accepted,
                         text_proposals=[dict(proposal=proposal, review=review)],
                         queries=[dict(status="READY_FOR_CT2L", state_sha256=digest(accepted),
                                       text=" ".join(blocks.active_units(accepted).values()))])
            admitted = accepted
        elif stage == "retrieval":
            from backend.atlas_api.dialogue_interactive_routes import InteractiveSessions

            ordinary = object.__new__(InteractiveSessions)
            ordinary.consensus_geometry = {"fixture":dict.fromkeys(projection.candidate_ids)}
            check["round"] = 0
            admitted = ordinary.ranking_checkpoint(check, payload["query"], output)
            check.update(rankings=[admitted])
        else:
            admitted = dict(round=1, question=result["question"], clarifications=[])
    if status == "INVALID_QUESTION":
        receipt["question_issue"] = telemetry["question_issue"] = "invalid_output"
    receipt["sha256"] = digest(receipt)
    worker = dict(operation=envelope, status=status)
    check.update(workers=[worker])
    store(checkpoint, check)

    def verify():
        return read_native_result(issued, reserved, delivery, profile_sha256=profile, project=projection,
            supervisor=dict(state=terminal_file.parent, outbox=tmp_path/"out", supervisor_uid=uid),
            runner=dict(sessions=checkpoint.parent, requests=request_file.parent, runner_uid=uid))

    with pytest.raises(PendingEvidence):
        verify()
    store(terminal_file, receipt)
    with pytest.raises(PendingEvidence):
        verify()
    worker.update(terminal=dict(**envelope, status=status, telemetry=telemetry, released=True, result=output))
    store(checkpoint, check)
    if stage == "question" and status == "SUCCEEDED":
        with pytest.raises(PendingEvidence):
            verify()
        if structural:
            scope = dict(main_question=question, clarifications=[], panel_sha256=digest(payload["panel"]),
                         native_terminal_sha256=receipt["terminal_sha256"])
            worker.update(question_admission=dict(level="C", reasons=["single_question"]),
                          question_review=dict(status="REJECTED", review_issue="single_question",
                                               rejected_literal=question, round_sha256=digest(scope),
                                               source="question_structure"))
            previous = dict(category="semantic", code="INVALID_QUESTION", attempt=worker)
            retrying = dict(check, workers=[], status="awaiting_authorization", question_recoveries={"0":[previous]})
            store(checkpoint, retrying)
            decision, actual = verify()
            assert decision["status"] == expected_status and actual == receipt and verify() == (decision, receipt)
            for change in (dict(rejected_literal="¿Ves árboles?"), dict(round_sha256=digest("otro")),
                           dict(review_issue="nonredundant"), dict(source="model")):
                altered = deepcopy(retrying)
                altered["question_recoveries"]["0"][0]["attempt"]["question_review"].update(change)
                store(checkpoint, altered)
                assert verify()[0]["status"] == "TERMINAL_VETO"
            store(checkpoint, dict(retrying, status="stopped"))
            assert verify()[0]["status"] == "TERMINAL_VETO"
            return
        check["status"] = "awaiting_question_review"
        store(checkpoint, check)
    decision, actual = verify()
    assert verify() == (decision, receipt) and receipt == actual and decision["status"] == expected_status
    if stage == "question" and status in {"SUCCEEDED", "INVALID_QUESTION"}:
        history = {"0":[dict(code="INVALID_QUESTION", attempt=worker)]}
        store(checkpoint, dict(check, question_recoveries=history))
        with pytest.raises(Denied):
            verify()
        store(checkpoint, dict(check, workers=[], question_recoveries=history))
        if status == "INVALID_QUESTION":
            assert verify() == (decision, receipt)
        else:
            assert verify()[0]["status"] == "TERMINAL_VETO"
        store(checkpoint, dict(check, workers=[], question_recoveries={"1":history["0"]}))
        with pytest.raises(Denied):
            verify()
        store(checkpoint, check)
    if status == "SUCCEEDED":
        assert decision["output_sha256"] == digest(admitted)
        if stage == "question":
            delivery["dq_request_sha256"] = digest("otra")
            with pytest.raises(Denied):
                verify()
            delivery["dq_request_sha256"] = result["request_sha256"]
    for field in ("payload", "authority_sha256", "operation"):
        store(request_file, {**captured, field:{}})
        with pytest.raises(Denied):
            verify()
    store(request_file, captured)
    for field in ("released", "operation_id", "telemetry"):
        changed = deepcopy(check)
        changed["workers"][0]["terminal"][field] = False if field != "telemetry" else {**telemetry, "supervisor_terminal":{}}
        store(checkpoint, changed)
        with pytest.raises(Denied):
            verify()
    if status == "SUCCEEDED":
        store(checkpoint, check)
        store(tmp_path/"out"/(key+".json"), dict(result, session_id=str(uuid4())))
        with pytest.raises(Denied):
            verify()


@pytest.mark.parametrize("variant", ["V01", "V02", "V03", "V04", "V05"])
def test_retrieval_uses_released_qwen_query_and_madrid_bindings(monkeypatch, variant):
    from uuid import uuid4
    from backend.atlas_api.dialogue_sessions import DialogueSessions
    from backend.atlas_api.dialogue_workers import SequentialWorkers
    from scripts import pgx_native_ct2l as ct
    from scripts.prepare_pgx_text_scope import build_retrieval_packet
    from src.tfg_phase0 import pgx_trajectory_scope as scope, refinement_pipeline, qwen_cartographic_normalization as norm
    from src.tfg_phase0.development_dialogue_profile import bind_session, TEXT, VERSION
    from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest
    fixture_receipt = import_module("fases.04_integracion_ia.Infraestructura.tests.test_pgx_operational_transport").fixture_receipt
    _pgx_reviewed_trajectory_fixtures = import_module("fases.04_integracion_ia.Infraestructura.tests.test_pgx_reviewed_trajectory")
    candidate = _pgx_reviewed_trajectory_fixtures.candidate
    PROFILE = _pgx_reviewed_trajectory_fixtures.PROFILE

    doc, auth = candidate()
    sid, description = doc["session_id"], "Veo una puerta."
    modules = dict(dialogue=True, osm=False, vlm=False)
    if variant != "V05":
        fixed = {name:digest(name) for name in ("scene_seal","custody_receipt","native_scope",
                                                 "native_assets","namespace","catalogue")}
        doc = scope.control_scope(variant, sid, dict(fixed, dialogue_profile=PROFILE), status="SEALED_FOR_APPROVAL")
        auth["manifest_sha256"] = digest(doc)
        modules = scope.CONTROL_MODULES[variant]
    monkeypatch.setattr(refinement_pipeline, "PGX_DEVELOPMENT_TEXT_SHA256", blocks.text_digest(description))
    state = blocks.begin_cartographic(sid, description)
    payload = DialogueSessions.text_payload(dict(round=0, text_state=state))
    proof = dict(norm.format_binding(payload["request"]), stop_reason="eos", parser_can_end=True, observed_eos_allowed=True)
    output = dict(raw_output='[{"turn":0,"units":[{"text":"I see a door.","replaces":[]}]}]',
                  producer="Qwen/Qwen3-8B", format_proof=proof)
    admission = DialogueSessions.contextual_assessment(payload, output)
    proposal, review = DialogueSessions.contextual_proposal(payload, output, admission)
    accepted = blocks.accept(state, proposal, review, arm="common")
    receipt = fixture_receipt(digest(33))
    query = dict(text=" ".join(blocks.active_units(accepted).values()), status="READY_FOR_CT2L", state_sha256=digest(accepted))
    op = dict(session_id=sid, operation_id=str(uuid4()), stage="text", source="supervised", round=0,
              input_sha256=digest(payload))
    terminal = dict(**op, status="SUCCEEDED", released=True, result=output, telemetry=dict(supervisor_terminal=receipt))
    parent = scope.child(doc, auth, [], doc["fixed_inputs"], stage_id="qwen-e0", input_sha256=digest(payload),
                         plan_sha256=digest(2))
    released = scope.terminal(parent, status="ADMITTED_AND_RELEASED", output_sha256=digest(accepted),
        validated_decision_sha256=digest(23), native_terminal_sha256=receipt["terminal_sha256"],
        release_sha256=receipt["release_sha256"])
    ledger = SimpleNamespace(approval=auth, document=doc, _history=lambda _: [dict(operation=parent, terminal=released)])
    identity = dict(candidate_count=1671)
    check = dict(id=sid, description=description, visual_profile="B_adaptive", visual_minimum=0, reserve_size=50,
                 flexible_units_only=True, question_policy=VERSION, status="awaiting_authorization",
                 interactive_modules=modules, panels=[],
                 search_area=dict(catalog_identity=identity), workers=[dict(operation=op,terminal=terminal)],
                 queries=[query], text_state=accepted, cartographic_fidelity=norm.ADMISSION,
                 text_admissions={"0":admission}, text_proposals=[dict(proposal=proposal, review=review)],
                 turns=[], rankings=[], round=0)
    bind_session(check, units=TEXT, seal=PROFILE)
    workers = SimpleNamespace(source="supervised", validate=SequentialWorkers.validate)
    request = DialogueSessions.retrieval_payload(SimpleNamespace(workers=workers), check)
    request["catalog_identity"] = identity
    op = dict(op, operation_id=str(uuid4()), stage="retrieval", input_sha256=digest(request))
    ticket = dict(operation=op, authority_sha256=digest(auth), contract="atlas-pgx-protected-dispatch-request/v1")
    check["workers"].append(dict(status=check["status"], operation=op, approval_scope=ticket))
    assets = {k:dict(path=str(ct.MADRID_PROFILE if k=="profile" else k),sha256=v) for k,v in ct.MADRID_ASSETS.items()}
    def build():
        return build_retrieval_packet(check, ticket, ledger=ledger, assets=assets, identity=identity, qwen_receipt=receipt)
    packet = build()
    assert packet == build() and packet["expected"]["input"]["profile"] == ct.CPU_PROFILE
    assert packet["plan"]["files"] == ct.MADRID_ASSETS and packet["plan"]["maximum_launches"] == 1
    assert packet["expected"]["input"]["text"] == query["text"]
    check["interactive_modules"] = dict(modules, dialogue=not modules["dialogue"])
    with pytest.raises(Denied):
        build()
    check["interactive_modules"] = modules
    query["state_sha256"] = digest(123)
    with pytest.raises(Denied):
        build()
    query["state_sha256"] = digest(accepted)
    assets["profile"]["path"] += "-otro"
    with pytest.raises(ValueError):
        build()


def test_native_dq_matches_admitted_panel_transcript_and_retrieval(monkeypatch):
    from uuid import uuid4
    from research.dq_pilot_real_adapters_v1 import native_round_request
    from scripts.pgx_publish_reserved_operation import check_question_packet
    from src.tfg_phase0 import dq_iterative_context as context, refinement_pipeline
    from src.tfg_phase0.development_dialogue_profile import TEXT, VERSION, bind_session
    from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest
    fixture_receipt = import_module("fases.04_integracion_ia.Infraestructura.tests.test_pgx_operational_transport").fixture_receipt

    sid, permission, profile = str(uuid4()), digest(0), digest(1)
    original, text = "Veo una puerta.", "I see a green door."
    monkeypatch.setattr(refinement_pipeline, "PGX_DEVELOPMENT_TEXT_SHA256", blocks.text_digest(original))
    turn = dict(round=1, question="¿De qué color es?", clarifications=[], answer="Verde.")
    retrieval = fixture_receipt(digest(2))
    candidates = [dict(candidate_id=f"fixture-{i}",rank=i) for i in range(1,11)]
    ranking = dict(results=candidates)
    entry = dict(ranking=ranking, query=dict(text=text))
    panel = dict(profile="B_adaptive", candidate_count=10, image_count=0, minimum_images=0, images=[],
                 ranking_sha256=digest(ranking), candidates=[dict(**c,visual_status="unavailable", image_ref=None,
                 missing_reason="NO_ELIGIBLE_LOCAL_IMAGE", association=None) for c in candidates])
    payload = dict(panel=panel, original=original, history=[turn], ranking=ranking, accumulated_description=text,
                   ct2l_terminal_sha256=digest(retrieval), question_prompt_version=context.UNNUMBERED_OBSERVER_VERSION,
                   question_recovery=dict(version=VERSION, retry=None))
    op = dict(session_id=sid,operation_id=str(uuid4()), stage="question", round=1, source="supervised",
              input_sha256=digest(payload))
    request = native_round_request(session_id="dq-dev-b-flexible-"+op["operation_id"], query_id=sid+"-E1",
        round_index=1, panel=dict(source_ranking_sha256=digest(ranking)), blind_images=[],
        original_description=original, dialogue_history=[dict(index=1, question_original=turn["question"],
        answer_literal=turn["answer"])], expectation={})
    request.update(accumulated_description=text, observer_context_version=payload["question_prompt_version"],
                   question_recovery=payload["question_recovery"], iterative_context=context.from_session(original,[turn]))
    expected = dict(input=dict(pgx_session_id=sid, description_sha256=blocks.text_digest(original),
        accumulated_description_sha256=blocks.text_digest(text), ct2l_terminal_sha256=digest(retrieval), request=request))
    check = dict(id=sid, description=original, visual_profile="B_adaptive", visual_minimum=0, reserve_size=50,
                 flexible_units_only=True, question_policy=VERSION, status="awaiting_authorization", round=1,
                 workers=[dict(operation=dict(stage="retrieval", round=1), terminal=dict(
                     telemetry=dict(supervisor_terminal=retrieval))),dict(operation=op)],
                 rankings=[{},entry], panels=[{},dict(panel,round=1)], turns=[turn])
    bind_session(check, units=TEXT, seal=profile)
    history = [dict(operation=dict(slot_id=slot),terminal=dict(status="ADMITTED_AND_RELEASED",
                 native_terminal_sha256=retrieval["terminal_sha256"],release_sha256=retrieval["release_sha256"],
                 output_sha256=digest(item))) for slot,item in [("observer-q1",turn),("ct2l-e1",entry),("panel-q2",panel)]]
    capture = dict(operation=op, authority_sha256=permission, payload=payload)
    def verify():
        check_question_packet(check, capture, op, expected, history, slot="dq-a1-q2", permission=permission, profile=profile)
    verify()
    for obj, key, wrong in ((request, "images", [{}]), (request, "history", {}), (request, "query_id", "other"),
                            (history[0]["terminal"], "output_sha256", digest(9)),
                            (history[1]["terminal"], "native_terminal_sha256", digest(8)),
                            (history[2]["terminal"], "output_sha256", digest(7))):
        with monkeypatch.context() as change:
            change.setitem(obj, key, wrong)
            with pytest.raises(Denied):
                verify()


def test_rechazo_previo_a_revision_por_redundancia(monkeypatch):
    """El filtro de observación precede al que sella la proyección para el revisor."""
    from dataclasses import asdict
    import json
    from scripts.pgx_publish_reserved_operation import confirmed_structural_rejection
    from src.tfg_phase0 import dq_iterative_context as context, dq_semantic_targets as targets
    from src.tfg_phase0.development_dialogue_profile import VERSION
    from src.tfg_phase0.dq_observation_ledger import ObservationLedger

    # El perfil exterior unifica los tres módulos al construir la entrega.
    monkeypatch.setattr(context, "ObservationLedger", ObservationLedger, raising=False)
    for name in ("selected_target", "target_issue"):
        monkeypatch.setattr(context, name, getattr(targets, name), raising=False)
    original = "Veo un edificio de tres plantas."
    question = "¿Cuántas plantas tiene el edificio?"
    payload = dict(original=original, history=[], panel=dict(images=[]), question_recovery=dict(version=VERSION))
    ledger = ObservationLedger(original)
    observed, issue = ledger.generative_check(question, bounded_open=True, premise_control=True)
    assert issue == "nonredundant"
    record = dict(
        observation_check={**ledger.evidence(observed), "literal": question, "issue": issue,
                           "relations": ledger.spatial_evidence(question)},
        question_admission=dict(level="C", reasons=[issue]),
        question_review=dict(status="REJECTED", review_issue=issue, rejected_literal=question,
                             source="question_structure"),
    )
    target = targets.selected_target(dict(iterative_context=dict(original=original, turns=[]),
                                          images=[], question_recovery=payload["question_recovery"]))
    if target:
        record["semantic_target"] = {**asdict(target), "issue": targets.target_issue(ledger, target, question)}
    entry = dict(category="semantic", code="INVALID_QUESTION", attempt=json.loads(json.dumps(record)))

    def verify(item):
        return confirmed_structural_rejection(item, payload, dict(main_question=question), {})

    assert verify(entry)
    for name in ("observation_check", "question_admission", "question_review", "semantic_target"):
        changed = deepcopy(entry)
        changed["attempt"][name] = {"issue": "single_question"}
        assert not verify(changed)
    assert not verify(dict(entry, category="memory"))
    assert not verify(dict(entry, code="INVALID_TERMINAL"))


@pytest.mark.parametrize("origin", ["turn", "rejected_in_same_round", "rejected_in_previous_round"])
def test_equivalencia_del_controlador_exige_el_antecedente_exacto(monkeypatch, origin):
    from backend.atlas_api.dialogue_sessions import reject_repeated_question
    from scripts.pgx_publish_reserved_operation import confirmed_structural_rejection
    from src.tfg_phase0 import dq_iterative_context as context, dq_semantic_targets as targets
    from src.tfg_phase0.development_dialogue_profile import VERSION
    from src.tfg_phase0.dq_observation_ledger import ObservationLedger

    monkeypatch.setattr(context, "ObservationLedger", ObservationLedger, raising=False)
    monkeypatch.setattr(context, "selected_target", targets.selected_target, raising=False)
    monkeypatch.setattr(context, "target_issue", targets.target_issue, raising=False)
    old = "¿De qué color es el bordillo que ves?"
    new = "¿De qué color es el bordillo?"
    recovery = dict(version=VERSION)
    earlier = dict(round=1, question=old, clarifications=[], answer="No lo distingo.")
    turns, binding, rejected = [], {}, []
    if origin == "turn":
        turns = [earlier]
    else:
        binding["source"] = origin
        rejected = [old]
        if origin == "rejected_in_same_round":
            recovery["rejected_question"] = old
        else:
            earlier["round"] = None
            recovery["previous_rejections"] = rejected
    ledger = ObservationLedger("Veo una plaza.", turns, rejected)
    observed, issue = ledger.generative_check(new, bounded_open=True, premise_control=True)
    assert issue is None
    payload = dict(original=ledger.original, history=turns, panel=dict(images=[]), question_recovery=recovery)
    result = dict(main_question=new, clarifications=[], panel_sha256=blocks.digest(payload["panel"]))
    receipt = dict(terminal_sha256=blocks.digest("DQ"))
    projection = dict(result, native_terminal_sha256=receipt["terminal_sha256"])
    record = dict(observation_check={**ledger.evidence(observed), "literal": new, "issue": None,
                                    "relations": ledger.spatial_evidence(new)})
    with pytest.raises(StageStopped):
        reject_repeated_question(record, new, [earlier], round_sha256=blocks.digest(projection), **binding)
    record["question_admission"] = dict(level="C", reasons=["nonredundant"])
    entry = dict(category="semantic", code="INVALID_QUESTION", attempt=record)
    assert confirmed_structural_rejection(entry, payload, result, receipt)
    for field in ("round_sha256", "prior_literal_sha256", "prior_round", "source"):
        changed = deepcopy(entry)
        changed["attempt"]["question_repetition"][field] = "ajeno"
        assert not confirmed_structural_rejection(changed, payload, result, receipt)
    assert not confirmed_structural_rejection(entry, payload, result, dict(terminal_sha256=blocks.digest("otra")))


@pytest.mark.parametrize("main,reason", [
    ("¿Qué se ve en la imagen?", "internal_reference"),
    ("Qué color tiene la puerta?", "incomplete_question"),
])
def test_descarte_anterior_al_control_de_observacion(main, reason):
    from scripts.pgx_publish_reserved_operation import confirmed_structural_rejection
    from src.tfg_phase0.development_dialogue_profile import VERSION
    from src.tfg_phase0.dq_recovery_policy import valid_rejected_question

    payload = dict(question_recovery=dict(version=VERSION))
    review = dict(source="question_structure", status="REJECTED", review_issue=reason)
    if valid_rejected_question(main):
        review["rejected_literal"] = main
    record = dict(question_review=review, question_admission=dict(level="C", reasons=[reason]))
    entry = dict(category="semantic", code="INVALID_QUESTION", attempt=record)
    result = dict(main_question=main, clarifications=[])
    assert confirmed_structural_rejection(entry, payload, result, {})
    review["review_issue"] = "nonredundant"
    assert not confirmed_structural_rejection(entry, payload, result, {})
