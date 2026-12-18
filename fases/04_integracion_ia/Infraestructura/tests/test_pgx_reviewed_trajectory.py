"""Trayectorias del custodio v3 con cierres artificiales. No se invocan modelos."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

from src.tfg_phase0 import pgx_reviewed_trajectory as flow
from src.tfg_phase0 import pgx_trajectory_scope as scope
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest

PROFILE = "b"*64


def candidate():
    template = json.loads((Path(__file__).parents[4] / "config/development_centre_trajectory_scope_v2.json").read_bytes())
    all_slots = {row["id"] for row in template["stage_order"]}
    template["fixed_inputs"] = {k:digest(k) for row in template["stage_order"] for k in row["requires"]
                                if k not in all_slots}
    template["session_id"] = str(uuid4())
    doc = flow.propose(template, PROFILE)
    assert doc["status"] == "DRAFT" and not doc["campaign_authorized"]
    doc["status"] = "SEALED_FOR_APPROVAL"
    auth = dict(approved=True, manifest_sha256=digest(doc), session_id=doc["session_id"], authority_sha256="a"*64,
                expires_at=(datetime.now(timezone.utc)+timedelta(hours=2)).isoformat())
    return doc, auth


def observer_delivery(doc, auth):
    from hashlib import sha256
    from src.tfg_phase0.factorial_observer import ACCOUNT_QUOTA_CHECK_SECONDS, PROTOCOL

    manifest = dict(protocol=PROTOCOL, partition="development_fixture", custody_only=False, documents=1,
                    grant_publisher_uid=os.geteuid(), observer_uid=995, runner_uid=994, parent_sha256=digest(16),
                    document_bindings={"test": sha256("Veo una plaza.".encode()).hexdigest()},
                    model="prueba", max_calls=3, timeout_seconds=60, quota_check_timeout_seconds=ACCOUNT_QUOTA_CHECK_SECONDS)
    manifest["sha256"] = digest(manifest)
    budget = dict(contract="atlas-observer-included-only/v1", observer_sha256=manifest["parent_sha256"],
                  confirmed_at=datetime.now(timezone.utc).isoformat(), expires_at=auth["expires_at"],
                  maximum_calls=3, proof_sha256=digest(17), additional_spend_allowed=False)
    budget["sha256"] = digest(budget)
    doc["fixed_inputs"].update(observer_manifest=manifest["sha256"], observer_budget=budget["sha256"])
    auth["manifest_sha256"] = digest(doc)
    return manifest, budget


@pytest.mark.parametrize("branches,length", [
    ({},21), ({"dq-a1-q1":flow.REJECT, "dq-a2-q1":flow.MEMORY, "review-a1-q2":flow.REJECT},25),
    ({f"review-a{a}-q{q}":flow.REJECT for a in (1,2) for q in (1,2,3)},33)])
def test_v3_uses_only_executed_parent_receipts(branches, length):
    doc, auth = candidate()
    history = []
    statuses = {}
    for step in flow.follows(doc, statuses.get):
        name = step["id"]
        op = scope.child(doc, auth, history, doc["fixed_inputs"], stage_id=name,
                         input_sha256=digest(name), plan_sha256=digest(step))
        if step["kind"] == "observer":
            assert step["requires"][0] == history[-2]["operation"]["slot_id"]
            assert step["requires"][-1] == history[-1]["operation"]["slot_id"]
            assert history[-1]["terminal"]["status"] == flow.ADMIT
        statuses[name] = branches.get(name, flow.ADMIT)
        outcome = scope.terminal(op, status=statuses[name], output_sha256=digest(name),
                                 validated_decision_sha256=digest([name]), native_terminal_sha256=digest([name,1]),
                                 release_sha256=digest([name,2]))
        history.append(dict(operation=op, terminal=outcome))
    assert len(history) == len(statuses) == length and history[-1]["operation"]["slot_id"] == "handoff"


def test_v3_blocks_overruns_bypasses_and_legacy_permission():
    doc, auth = candidate()
    with pytest.raises(Denied, match="EXHAUSTED"):
        list(flow.follows(doc, lambda name: flow.MEMORY if name.startswith("dq-") else flow.ADMIT))
    with pytest.raises(Denied, match="EXHAUSTED"):
        list(flow.follows(doc, lambda name: flow.REJECT if name.startswith("review-") else flow.ADMIT))
    with pytest.raises(Denied, match="NOT_AUTHORIZED"):
        scope.child(doc, {**auth, "manifest_sha256":doc["source_sha256"]}, [], doc["fixed_inputs"],
                    stage_id="qwen-e0", input_sha256="0"*64, plan_sha256="1"*64)
    doc["limits"]["reviewer_calls"] += 1
    with pytest.raises(Denied, match="INVALID_BUDGET"):
        scope.validate_budget(doc)


@pytest.mark.parametrize(("reject", "variant"), [
    (False, None), (True, None), ("veto", None),
    (False, "V05"), (False, "V06"), (False, "V07"), (False, "V08"),
])
def test_reviewed_supply_and_reopening(tmp_path, monkeypatch, reject, variant):
    from hashlib import sha256
    from importlib import import_module
    SyntheticSupervisor = import_module(
        "fases.05_experimentos.Evaluacion_factorial.tests.factorial_exterior_simulation"
    ).SyntheticSupervisor
    from scripts import pgx_publish_reserved_operation as app
    from src.tfg_phase0.development_review_authority import review_request
    from src.tfg_phase0.pgx_derived_ledger import PROFILES
    from src.tfg_phase0.pgx_operational_registry import SessionIssuer
    from src.tfg_phase0 import pgx_observer_dispatch as confirmations

    doc, auth = candidate()
    paired = variant is not None
    if paired and variant != "V05":
        doc["variant"] = variant
        doc["fixed_inputs"]["refinement_modules"] = digest(scope.DIALOGUE_MODULES[variant])
    labels = {"V05":"D1-O0-V0", "V06":"D1-O1-V0", "V07":"D1-O0-V1", "V08":"D1-O1-V1"}
    sid = doc["session_id"]
    state, inbox = tmp_path/"state", tmp_path/"inbox"
    for folder in ("operations","bindings","grants","inbox","questions","state"):
        path = tmp_path / folder
        path.mkdir()
        path.chmod(0o700 if folder == "state" else 0o2750)

    def write(path, value):
        path.write_text(json.dumps(value))
        path.chmod(0o600)

    manifest, budget = observer_delivery(doc, auth)
    write(inbox/"observer.manifest.json", manifest)
    write(inbox/"observer.budget.json", budget)
    write(tmp_path/"permission",auth)
    write(tmp_path/"document",doc)
    config = {name:str(tmp_path/name) for name in ("document","permission","state","operations","bindings","packets")}
    config.update(approved_manifest=digest(doc), approved_permission=digest(auth),
                  custody_sha256=doc["fixed_inputs"]["custody_receipt"], packet_uid=os.geteuid())
    supervisor_state = tmp_path / "supervisor"
    supervisor_state.mkdir(mode=0o700)
    spec = dict(config=config, contract="atlas-custodian-reviewed-session/v1", issuer_sha256="a"*64,
                inputs=str(inbox), observer=dict(sha256=manifest["sha256"], grants=str(tmp_path/"grants"),
                envelopes=str(tmp_path/"questions")), review_client=dict(
                    state=str(supervisor_state), outbox=str(tmp_path/"out"), supervisor_uid=os.geteuid()))
    supervisor = SyntheticSupervisor(tmp_path/"out")
    if paired:
        # Los directorios de prueba tienen el UID local. Verificar por separado a qué rol se pide cada acta.
        spec["observer"].update(answer_receipts=str(tmp_path/"runner"), release_cache=str(tmp_path/"observer"))
        runners = tmp_path / "runner" / sid
        observers = tmp_path / "observer" / manifest["parent_sha256"]
        for folder in (runners, observers):
            folder.mkdir(mode=0o700, parents=True)
        read_role = confirmations._role_receipt

        def local_role(folder, name, uid):
            assert uid == {runners:994, observers:995}[folder]
            return read_role(folder, name, os.geteuid())

        monkeypatch.setattr(confirmations, "_role_receipt", local_role)
    dispatched = []
    monkeypatch.setattr(app, "publish", lambda config, **kw:dispatched.append(config["slot"]))
    history, statuses, deliveries = [], {}, {}
    turns = []
    def question():
        return dict(round=len(turns)+1, clarifications=[],
                    question=("¿Ves bancos?", "¿Hay árboles?", "¿Ves una fuente?")[len(turns)])

    def save(name, suffix, **payload):
        body = dict(permission_sha256=digest(auth),slot=name,**payload)
        write(inbox/f"{name}.{suffix}.json", {**body,"sha256":digest(body)})
        return body

    def load(name, suffix):
        return json.loads((state/f"{name}.{suffix}.json").read_bytes())

    def stage(row):
        slot = row["id"]
        request = dict(question=question() if len(turns)<3 else None, query_id="test",
                       description="Veo una plaza.", prior_turns=list(turns))
        extra = {}
        kind = row["kind"]
        if kind == "observer" and len(turns) != 1:
            # Q1 y Q3 se derivan de la revisión. Q2 conserva la entrega anterior de custodia.
            assert not (inbox / f"{slot}.input.json").exists()
            deliveries[slot+".input"] = dict(request=request)
            return
        if kind == "review":
            dq = deliveries[row["requires"][0]]
            operation = dict(operation_id=str(uuid4()), session_id=sid, stage="question", round=len(turns),
                             input_sha256=digest(request))
            result = dict(main_question=question()["question"], clarifications=[], panel_sha256="8"*64)
            terminal = dict(**operation, status="SUCCEEDED", released=True, result=result,
                            telemetry=dict(supervisor_terminal=dq, pgx_authority_sha256=digest(auth)))
            record = dict(operation=operation, terminal=terminal, status="SUCCEEDED")
            projection = dict(**result, native_terminal_sha256=dq["terminal_sha256"])
            context = dict(projection=projection, reviewer=flow.REVIEWER, admission_policy=flow.VERSION,
                           description_initial=request["description"], images=[],
                           previous_turns=list(turns),ground_truth_used=False,operation_id=operation["operation_id"],
                           round_sha256=digest(projection))
            if paired:
                from backend.atlas_api.dialogue_sessions import QUESTION_REVIEW
                context.update(contract_version=QUESTION_REVIEW, description_accumulated=request["description"])
            grant = dict(contract_version="atlas-dq53-operator-approval-v1", plan_sha256=digest(slot),
                         operation_sha256=digest(["review", slot]), approved=True, maximum_launches=1,
                         mode="real", expires_at=auth["expires_at"])
            extra.update(record=record, scope=context, review_approval=grant,
                         review_approval_sha256=sha256(app.canonical_bytes(grant) + b"\n").hexdigest())
            request = review_request(record, context, PROFILE)
            profile, memory = "independent-review", None
        else:
            profile, _, memory = PROFILES[kind]
        material = dict(profile=profile, input_sha256=digest(request), plan_sha256=digest(slot))
        if memory:
            material.update(native_operation_sha256=digest(row),native_approval_sha256="2"*64,mount_sha256="3"*64)
        deliveries[slot+".input"] = save(slot,"input",history_sha256=digest(history),material=material,
                                                envelope={},request=request,**extra)

    def release(_):
        row = list(flow.follows(doc,statuses.get))[-1]
        slot = row["id"]
        issued, reserved = load(slot,"issued"),load(slot,"reserved")
        proof = None
        extra = {}
        if row["kind"] == "review":
            delivery = deliveries[slot+".input"]
            ready = json.loads((inbox/f"{slot}.ready.json").read_bytes())
            assert ready["request"] == delivery["request"] and ready["reservation_sha256"] == reserved["sha256"]
            key, target = supervisor.register_fixture(delivery["record"],delivery["scope"],PROFILE,
                                                    "P" if reject else "B","Test de liberación")
            receipt = supervisor.statuses[sid,key]
            with pytest.raises(Denied, match="PGX_REVIEW_DIVERGENT"):
                flow.reviewed_evidence(supervisor, delivery, history, doc["fixed_inputs"],
                                       reservation_sha256=reserved["sha256"])
            receipt["reservation_sha256"] = reserved["sha256"]
            receipt["sha256"] = digest({k:v for k,v in receipt.items() if k != "sha256"})
            write(supervisor_state / (key + ".terminal.json"), receipt)
            if paired:
                from scripts.pgx_publish_question_review import publish
                from src.tfg_phase0.development_dialogue_profile import TEXT, VERSION, bind_session

                sessions = tmp_path / "sessions"
                sessions.mkdir(mode=0o700, exist_ok=True)
                op = delivery["record"]["operation"]
                folder = tmp_path / "operations" / op["operation_id"]
                folder.mkdir(mode=0o700)
                ready = folder / "question-review.json"
                scope_path = folder / "question-review.request.json"
                write(scope_path, delivery["scope"])
                snapshot = dict(id=sid, mode="witness", source="supervised", status="awaiting_question_review",
                                pending=dict(stage="question", ready_file=str(ready)), question_policy=VERSION,
                                visual_profile="B_adaptive", visual_minimum=0, reserve_size=50, flexible_units_only=True,
                                round=op["round"], description="Veo una plaza.", turns=list(turns),
                                queries=[dict(text="Veo una plaza.") for _ in range(op["round"]+1)],
                                panels=[dict(round=op["round"], images=[])], workers=[delivery["record"]])
                write(sessions / f"{sid}.json", bind_session(snapshot, units=TEXT, seal=PROFILE))
                with pytest.raises(ValueError, match="canal"):
                    publish(sessions, sid, target)
                binding = dict(review_client=supervisor, profile_sha256=PROFILE,
                               authority_sha256=delivery["request"]["authority_sha256"])
                with pytest.raises(ValueError, match="garantías"):
                    publish(sessions, sid, **{**binding, "profile_sha256": "0"*64})
                with pytest.raises(ValueError, match="autorización"):
                    publish(sessions, sid, **{**binding, "authority_sha256": "f"*64})
                supervisor.statuses[sid,key] = dict(status="PENDING", operation_sha256=key)
                assert publish(sessions, sid, **binding) is None and not ready.exists()
                supervisor.statuses[sid,key] = receipt
                admitted = publish(sessions, sid, **binding)
                assert admitted["level"] == "B" and ready.exists()
                assert publish(sessions, sid, **binding) == admitted
                with pytest.raises(ValueError, match="cierres"):
                    publish(sessions, sid, target, **binding)
            for failure in ("FAILED", "STOPPED_MEMORY", "CANCELLED", "TIMED_OUT"):
                closed = {k:v for k,v in receipt.items() if k not in ("sha256","output_sha256")}
                closed["status"] = failure
                supervisor.statuses[sid,key] = {**closed, "sha256":digest(closed)}
                veto = flow.reviewed_evidence(supervisor, delivery, history, doc["fixed_inputs"],
                                              reservation_sha256=reserved["sha256"])
                assert veto["status"] == flow.VETO and veto["output_sha256"] == digest(closed)
            supervisor.statuses[sid,key] = receipt
            evidence = flow.reviewed_evidence(supervisor,delivery,history,doc["fixed_inputs"])
            original = target.read_bytes()
            target.write_bytes(original+b" ")
            with pytest.raises(Denied):
                flow.reviewed_evidence(supervisor,delivery,history,doc["fixed_inputs"])
            target.write_bytes(original)
        else:
            output = digest(question()) if row["kind"] == "dq_pilot" else digest(slot)
            if row["kind"] == "observer":
                from src.tfg_phase0.factorial_observer import UNKNOWN
                from src.tfg_phase0.pgx_observer_session import operation_sha256

                envelope = json.loads((tmp_path/"questions"/f"{sid}-{slot}.json").read_bytes())
                assert envelope["request"] == deliveries[slot+".input"]["request"]
                supplied = json.loads((inbox / f"{slot}.input.json").read_bytes())
                assert supplied["history_sha256"] == digest(history)
                assert supplied["material"] == issued["material"]
                assert supplied["material"]["input_sha256"] == digest(envelope["request"])
                assert supplied["request"] == envelope["request"]
                if len(turns) != 1:
                    assert set(supplied) == {"permission_sha256", "slot", "history_sha256", "request", "material", "sha256"}
                answer = ("Hay dos bancos.", UNKNOWN, "No veo una fuente.")[len(turns)]
                turns.append(dict(**question(), answer=answer))
                output = digest(turns[-1])
                extra["observer_result"] = dict(
                    observer_sha256=manifest["sha256"], session_id=sid, operation_sha256=operation_sha256(envelope),
                    receipt_sha256=digest([slot,1]), request_sha256=digest(envelope["request"]),
                    answer=answer, cached=False, elapsed_seconds=0, prompt_version=manifest["protocol"],
                    model=None if answer == UNKNOWN else manifest["model"])
            evidence = dict(status=flow.ADMIT,output_sha256=output,validated_decision_sha256=digest(row),
                            native_terminal_sha256=digest([slot,1]), release_sha256=digest([slot,2]))
            if paired and row["kind"] == "observer":
                from src.tfg_phase0.factorial_observer import private_write
                result = extra["observer_result"]
                runner = private_write(runners/f"Q{slot[-1]}.json", dict(
                    source=manifest["protocol"], session_id=sid, variant=labels[variant], request=envelope["request"],
                    request_sha256=result["request_sha256"], pgx_envelope_sha256=digest(envelope),
                    result=result, exchange_seconds=1.5))
                key = result["operation_sha256"]
                released = private_write(observers/(key+".released.json"), dict(
                    operation_sha256=key, observer_sha256=manifest["sha256"],
                    response_sha256=digest({k:v for k,v in result.items() if k != "cached"})))
                evidence.update(validated_decision_sha256=runner["sha256"], release_sha256=released["sha256"])
            if issued["dispatch"]:
                proof = dict(operation_sha256=issued["dispatch"]["approval"]["operation_sha256"],status="SUCCEEDED",
                             reservation_sha256=reserved["sha256"],output_sha256=output,
                             terminal_sha256=evidence["native_terminal_sha256"], release_sha256=evidence["release_sha256"])
                proof["sha256"] = digest(proof)
                deliveries[slot] = proof
                write(supervisor_state / (proof["operation_sha256"] + ".terminal.json"), proof)
        if reject == "veto" and slot == "qwen-e0":
            evidence["status"] = flow.VETO
        if (row["kind"] != "review" or reject) and not (paired and row["kind"] == "observer"):
            save(slot,"verified",issued_sha256=issued["sha256"],reservation_sha256=reserved["sha256"],
                 evidence=evidence,dispatch_receipt=proof,**extra)
        statuses[slot] = evidence["status"]
        history.append(dict(operation=issued["operation"],terminal=scope.terminal(issued["operation"],**evidence)))
        if evidence["status"] == flow.VETO or slot == "handoff" or (reject and slot == "review-a3-q1"):
            return
        stage(list(flow.follows(doc,statuses.get))[-1])
        if row["kind"] in {"review", "observer"}:
            raise InterruptedError

    original = SessionIssuer.supply
    def run(wait):
        monkeypatch.setattr(SessionIssuer,"supply",lambda self,send:original(self,send,wait=wait))
        with pytest.raises(InterruptedError):
            app.supply(spec,custodian_uid=os.geteuid(),expected_sha256=digest(spec))
    def stop(_):
        raise InterruptedError

    run(stop)
    ticket = tmp_path/"grants"/(manifest["parent_sha256"]+".budget.json")
    assert json.loads(ticket.read_bytes()) == budget and not list(state.glob("*.reserved.json"))
    stage(doc["stage_order"][0])
    if reject == "veto":
        monkeypatch.setattr(SessionIssuer,"supply",lambda self,send:original(self,send,wait=release))
        for _ in range(2):
            assert app.supply(spec,custodian_uid=os.geteuid(),expected_sha256=digest(spec)) == {
                "status":flow.VETO, "slot":"qwen-e0"}
        assert dispatched == ["qwen-e0"]
        return
    run(release)
    assert not list((tmp_path/"questions").iterdir())
    supervisor_state.chmod(0o750)
    with pytest.raises(Denied, match="UNTRUSTED_STATE"):
        app.supply(spec, custodian_uid=os.geteuid(), expected_sha256=digest(spec))
    supervisor_state.chmod(0o700)
    assert not list((tmp_path/"questions").iterdir())
    run(stop)
    if not reject:
        # La reserva no convierte en válida una sustitución posterior, ni siquiera resellada.
        source = inbox / "observer-q1.input.json"
        prior_bytes = source.read_bytes()
        item = json.loads(prior_bytes)
        item["request"]["description"] = "Una descripción distinta."
        item["sha256"] = digest({k:v for k,v in item.items() if k != "sha256"})
        write(source, item)
        with pytest.raises(Denied, match="PGX_QUESTION_SCOPE_DIVERGENT"):
            run(stop)
        source.write_bytes(prior_bytes)
    run(stop)
    assert len(dispatched) == len(set(dispatched)) == (4 if reject else 3)
    commitment = state/"observer.commitment.json"
    assert not commitment.exists()
    assert len(list((tmp_path/"questions").iterdir())) == int(not reject)
    assert (state/"dq-a2-q1.reserved.json").exists() == reject
    if reject:
        # Al agotar Q1 quedan tres rechazos liberados, sin permiso de observación.
        run(release)
        for _ in range(2):
            assert app.supply(spec, custodian_uid=os.geteuid(), expected_sha256=digest(spec)) == {
                "status": "PGX_QUESTION_ATTEMPTS_EXHAUSTED", "slot": "review-a3-q1"}
            stop = json.loads((inbox / "terminal-veto.json").read_bytes())
            assert stop.pop("sha256") == digest(stop)
            assert stop == dict(status=flow.VETO, slot="review-a3-q1", session_id=sid,
                                permission_sha256=digest(auth))
            assert not list((tmp_path/"questions").iterdir()) and not commitment.exists()
            assert len(dispatched) == len(set(dispatched)) == 5
        return
    for index in range(1, 4):
        if index > 1:
            run(release)  # Se interrumpe tras la revisión y antes de publicar la pregunta.
        run(release)  # El cierre del observador sigue pendiente de conciliación.
        name = f"observer-q{index}"
        path = inbox / f"{name}.verified.json"
        assert len(turns) == index
        if paired:
            assert not path.exists()
            if index == 1:
                marker, = observers.glob("*.released.json")
                raw = marker.read_bytes()
                marker.unlink()
                run(stop)
                assert not (state / f"{name}.terminal.json").exists()
                forged = dict(json.loads(raw), response_sha256="7"*64)
                forged["sha256"] = digest({k:v for k,v in forged.items() if k != "sha256"})
                write(marker, forged)
                with pytest.raises(Denied, match="PGX_OBSERVER_RECEIPT_DIVERGENT"):
                    run(stop)
                marker.write_bytes(raw)
                saved = runners / "Q1.json"
                original_receipt = saved.read_bytes()
                other = json.loads(original_receipt)
                other["variant"] = labels["V05" if variant != "V05" else "V06"]
                other["sha256"] = digest({k:v for k,v in other.items() if k != "sha256"})
                write(saved, other)
                with pytest.raises(Denied, match="PGX_OBSERVER_RECEIPT_DIVERGENT"):
                    run(stop)
                assert not (state / f"{name}.terminal.json").exists()
                saved.write_bytes(original_receipt)
            continue
        verified = json.loads(path.read_bytes())
        if index == 1:
            wrong = dict(verified, observer_result=dict(verified["observer_result"], answer="Otro texto."))
            wrong["sha256"] = digest({k:v for k,v in wrong.items() if k != "sha256"})
            write(path, wrong)
            with pytest.raises(Denied, match="OBSERVER_RECEIPT_DIVERGENT"):
                app.supply(spec, custodian_uid=os.geteuid(), expected_sha256=digest(spec))
            write(path, verified)
    monkeypatch.setattr(SessionIssuer,"supply",lambda self,send:original(self,send,wait=release))
    for _ in range(2):
        assert app.supply(spec, custodian_uid=os.geteuid(), expected_sha256=digest(spec)) == {
            "status":"SETTLED", "slots":21}
    assert len(dispatched) == len(set(dispatched)) == 11
    assert len(list((tmp_path/"questions").iterdir())) == 3
    assert len(list(state.glob("*.reserved.json"))) == 21
    if paired:
        exchanges = []
        for n in (1, 2, 3):
            envelope = json.loads((tmp_path/"questions"/f"{sid}-observer-q{n}.json").read_bytes())
            receipt = json.loads((runners/f"Q{n}.json").read_bytes())
            grant_path = tmp_path/"grants"/(receipt["result"]["operation_sha256"]+".json")
            exchanges.append(dict(envelope=envelope, receipt=receipt, grant=json.loads(grant_path.read_bytes())))
        expected = dict(permission_sha256=digest(auth), expected_sha256=digest(dict(
            observer_sha256=manifest["sha256"], variant=labels[variant], exchanges=exchanges)))
        original_seal = commitment.read_bytes()
        assert json.loads(original_seal) == dict(**expected, sha256=digest(expected))
        assert not commitment.stat().st_mode & 0o077
        # La caducidad y el tiempo del ejecutor no forman parte del texto de respuesta.
        # Incluso resellados tienen que corresponder a la reserva y al terminal externos.
        for artifact, replacement in ((grant_path, dict(expires_at="2099-01-01T00:00:00+00:00")),
                                      (runners/"Q1.json", dict(exchange_seconds=9.0))):
            raw = artifact.read_bytes()
            altered = dict(json.loads(raw), **replacement)
            altered.pop("sha256")
            write(artifact, dict(**altered, sha256=digest(altered)))
            with pytest.raises(Denied, match="PGX_OBSERVER_RECEIPT_DIVERGENT"):
                app.supply(spec, custodian_uid=os.geteuid(), expected_sha256=digest(spec))
            artifact.write_bytes(raw)
            assert commitment.read_bytes() == original_seal and len(dispatched) == 11
    else:
        assert not commitment.exists()
    # El informe del emisor prueba cuántas posiciones se consumieron de verdad.
    from importlib import import_module
    from types import SimpleNamespace
    pkg = "fases.04_integracion_ia.Infraestructura."
    session = import_module(pkg + "sesion_exterior_pgx")
    install = import_module(pkg + "instalar_supervisor_operativo")
    test_install = SimpleNamespace(require=install.require, digest=install.digest,
                                   protected=lambda p, directory: install.protected(p,uid=os.geteuid(),directory=directory),
                                   read_root_json=lambda p: json.loads(p.read_bytes()))
    write(tmp_path/"scope.json",doc)
    write(tmp_path/"permission.json",auth)
    write(tmp_path/"issuer.log",dict(status="SETTLED", slots=21))
    slots = [r["id"] for r in doc["stage_order"] if (state/(r["id"]+".terminal.json")).exists()]
    observed = dict(closed=slots, reservations=[], actors=dict(runner=0,operator=0,issuer=0),
                    runner_metrics=dict(rankings=4,turns=3,panels=3,stop_code="MAX_ROUNDS",receipts=[
                        dict(round=k,cached=False,generated=True,sha256=digest([k])) for k in (1,2,3)]))
    quota = dict(attempt=3,quota=3,released=3)
    session.check_dialogue_close(test_install,tmp_path,observed,quota)
    for mutation in (dict(reservations=["dq-a2-q1"]), dict(closed=slots[:-1]),
                     dict(runner_metrics=dict(observed["runner_metrics"],panels=2))):
        with pytest.raises(ValueError):
            session.check_dialogue_close(test_install,tmp_path,dict(observed,**mutation),quota)
    with pytest.raises(ValueError):
        session.check_dialogue_close(test_install,tmp_path,observed,dict(quota,released=2))
    write(state/"dq-a2-q1.issued.json",{})
    with pytest.raises(ValueError):
        session.check_dialogue_close(test_install,tmp_path,observed,quota)


def test_close_matches_all_legal_three_question_routes():
    from importlib import import_module
    from itertools import product
    pkg = "fases.04_integracion_ia.Infraestructura."
    session = import_module(pkg + "sesion_exterior_pgx")
    install = import_module(pkg + "instalar_supervisor_operativo")
    doc, _ = candidate()
    # Antes de la admisión cabe rechazo de DQ, veto único de memoria o rechazo del revisor.
    attempts = [v for k in range(3) for v in product(("dq","memory","review"),repeat=k)
                if v.count("memory") <= 1]
    lengths = set()
    for orders in product(attempts, repeat=3):
        def status(slot):
            if slot.startswith(("dq-","review-")):
                order = orders[int(slot[-1])-1]
                pos = int(slot[-4])-1
                if pos < len(order):
                    if order[pos] == "memory":
                        return flow.MEMORY
                    if slot.startswith(order[pos]+"-"):
                        return flow.REJECT
            return flow.ADMIT
        route = [row["id"] for row in flow.follows(doc,status)]
        assert session.completed_route(install,{s:status(s) for s in route}) == route
        lengths.add(len(route))
    assert len(attempts)**3 == 1728 and lengths == set(range(21,34))
    good = {s["id"]:flow.ADMIT for s in flow.follows(doc,lambda _:flow.ADMIT)}
    for changes in ({"dq-a1-q1":flow.VETO}, {"review-a1-q2":flow.REJECT}, {"handoff":flow.VETO},
                    {"dq-a2-q2":flow.ADMIT}, {"dq-a1-q1":flow.MEMORY, "dq-a2-q1":flow.MEMORY}):
        with pytest.raises(ValueError):
            session.completed_route(install,{**good,**changes})



@pytest.mark.parametrize("outcome", ["SUCCEEDED", "FAILED", "STOPPED_MEMORY", "TIMED_OUT"])
def test_registered_review_is_read_only_and_requires_two_independent_releases(tmp_path, monkeypatch, outcome):
    """Prueba de transporte local con archivos artificiales, sin cuenta ni inferencias."""
    from hashlib import sha256
    from tempfile import TemporaryDirectory
    from threading import Thread

    from scripts import personal_review_runtime as cpu, pgx_review_producer as producer
    from src.tfg_phase0 import pgx_observer_dispatch as publisher
    from src.tfg_phase0 import pgx_supervisor_dispatch as dispatch
    from src.tfg_phase0.development_review_authority import publish_released_review, review_request, fetch
    from src.tfg_phase0.pgx_operational_registry import OperationalRegistry
    from src.tfg_phase0.pgx_supervisor_client import ReviewClosures, SupervisorClient

    uid = os.geteuid()
    state, outbox, lease, work, ops, static = (tmp_path / name for name in
        ("state", "out", "lease", "work", "ops", "static"))
    for folder in (state, outbox, lease, work, ops, static):
        folder.mkdir()
        folder.chmod(0o2750 if folder in (outbox, ops) else 0o700)

    def store(path, body):
        raw = json.dumps(body).encode()
        path.write_bytes(raw)
        path.chmod(0o600)
        return sha256(raw).hexdigest()

    sid, authority, custody = str(uuid4()), digest("test-approval"), digest("test-custody")
    scope_dq = dict(contract=dispatch.CONTRACT, session_id=sid, profile="dq-question",
                    native_operation_sha256=digest(1), native_approval_sha256=digest(2),
                    plan_sha256=digest(3), mount_sha256=digest(4), custody_sha256=custody,
                    timeout_seconds=300)
    generation = digest(scope_dq)
    approval = dict(operation_sha256=generation, authority_sha256=authority, approved=True,
                    maximum_launches=1, expires_at=datetime.now(timezone.utc).isoformat())
    source = ops if flow.purpose.CAMPAIGN else static
    pin = store(source / (generation + ".json"), dict(scope=scope_dq, approval=approval))
    seal = store(static / "registry.json", dict(contract="atlas-pgx-dispatch-registry/v1",
                                                operations={} if flow.purpose.CAMPAIGN else {generation: pin}))
    aggregate = authority
    if flow.purpose.CAMPAIGN:
        entries = {str(uuid4()): digest(["test", i]) for i in range(399)}
        entries[sid] = authority
        aggregate = digest(entries)
        store(ops / (aggregate + ".campaign.json"), entries)
    registry = OperationalRegistry(dispatch.Registry(static, publisher_uid=uid, registry_sha256=seal),
                                   ops, publisher_uid=uid, authority_sha256=aggregate)
    server = dispatch.Dispatcher(registry, state, {}, custody_only=False, custody_sha256=custody)
    dq = dict(status="SUCCEEDED", operation_sha256=generation, output_sha256=digest(5),
              terminal_sha256=digest(6), release_sha256=digest(7), reservation_sha256=digest(8))
    dq["sha256"] = digest(dq)
    origin_file = state / (generation + ".terminal.json")
    store(origin_file, dq)
    op = dict(session_id=sid, operation_id=str(uuid4()), stage="question", round=0, input_sha256=digest(9))
    result = dict(main_question="¿Ves bancos?", clarifications=[], panel_sha256=digest(10))
    record = dict(operation=op, status="SUCCEEDED", terminal=dict(**op, status="SUCCEEDED",
                  released=True, result=result, telemetry=dict(supervisor_terminal=dq, pgx_authority_sha256=authority)))
    question = dict(**result, native_terminal_sha256=dq["terminal_sha256"])
    context = dict(projection=question, round_sha256=digest(question), previous_turns=[],
                   description_initial="Veo una plaza.", images=[],
                   operation_id=op["operation_id"], reviewer=flow.REVIEWER, admission_policy=flow.VERSION,
                   ground_truth_used=False)
    request = review_request(record, context, PROFILE)
    key = digest(request)
    query = dict(session_id=sid, operation_sha256=key, action="status")
    worker = tmp_path / "worker.py"
    worker.write_bytes(b"# fixture")
    worker.chmod(0o600)
    (work / "input").mkdir()
    store(work / "input/panel.jpg", {})
    store(work / "input/dialogue.json", dict(description=context["description_initial"], turns=[],
                                              question=question["main_question"], image_refs=[]))
    monkeypatch.setattr(cpu, "model_directory", lambda **kwargs: tmp_path)
    monkeypatch.setattr(cpu, "verified_assets", lambda _: {"model": digest("fixture")})
    monkeypatch.setattr(cpu.StageLease, "for_host", lambda: cpu.StageLease(lease))
    if flow.purpose.CAMPAIGN:
        monkeypatch.setattr(cpu.StageLease, "for_provisioned_host", lambda path: cpu.StageLease(lease))
    expected, files, _ = cpu.prepare_review(work, session="dq-iterative-" + sid,
                                            scope_hash=digest(context), worker=worker)
    plan = cpu.build_plan(expected, files=files, image_id=cpu.IMAGE)
    native = plan["operation_sha256"]
    issued = dict(sha256=digest(13), material={"profile":"independent-review"}, dispatch=None,
                  operation=dict(budget=flow.REVIEW, session_id=sid, input_sha256=key,
                                 native_plan_sha256=digest(plan), authorization_sha256=authority))
    reservation = dict(issued_sha256=issued["sha256"], sha256=digest(14))
    ready = dict(request=request, budget=flow.REVIEW, reservation_sha256=reservation["sha256"],
                 issued_sha256=issued["sha256"])
    for _ in range(2):
        flow.register_review(ops, issued, reservation, request, dq, custody)
        assert server.handle(query)["status"] == "PENDING"
    assert question["main_question"] not in (ops / (key + ".review.json")).read_text()
    # El lanzador de sistema carece de los módulos del revisor.
    with monkeypatch.context() as patch:
        import sys
        patch.setitem(sys.modules, flow.__name__, None)
        with pytest.raises(Denied, match="PGX_REVIEW_STATUS_ONLY"):
            registry.get({**query, "action":"preflight"})
    for change in ({"action":"preflight"}, {"action":"submit"}, {"action":"cancel"}, {"action":"recover"},
                   {"session_id":str(uuid4())}):
        with pytest.raises(Denied):
            server.handle({**query, **change})
    native_state = work / "state" / native
    grant = dict(contract_version="atlas-dq53-operator-approval-v1", plan_sha256=digest(plan),
                 operation_sha256=native, approved=True, maximum_launches=1, mode="real",
                 expires_at=(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat())
    auth_sha = sha256(cpu.custody.native_bytes(grant)).hexdigest()
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    inbox.chmod(0o2750)
    slot = "review-a1-q1"
    delivery = dict(permission_sha256=authority, slot=slot, record=record, scope=context,
                    material=dict(input_sha256=key, plan_sha256=digest(plan)),
                    review_approval=grant, review_approval_sha256=auth_sha)
    store(inbox / f"{slot}.input.json", dict(**delivery, sha256=digest(delivery)))
    marker = inbox / f"{slot}.ready.json"
    store(marker, ready)
    args = dict(inbox=inbox, slot=slot, work=work, worker=worker, outbox=outbox,
                profile=PROFILE, approval_sha256=auth_sha, live=lambda: None,
                deadline=datetime.now(timezone.utc)+timedelta(minutes=11))
    if flow.purpose.CAMPAIGN:
        args["session_id"] = sid
        with pytest.raises(Denied):
            producer.consume_reserved_review(server, **dict(args, session_id=str(uuid4())))
    for changed in (dict(approved=False), dict(maximum_launches=2), dict(maximum_launches=True),
                    dict(mode="historical"), dict(plan_sha256=digest("other")),
                    dict(expires_at=(args["deadline"]+timedelta(seconds=1)).isoformat())):
        wrong = dict(grant, **changed)
        with pytest.raises(Denied):
            flow.review_approval(dict(delivery, review_approval=wrong, review_approval_sha256=sha256(
                cpu.custody.native_bytes(wrong)).hexdigest()), args["deadline"])
    revoked = ops / (authority + ".revoked")
    revoked.touch()
    with pytest.raises(Denied, match="REVOKED"):
        producer.consume_reserved_review(server, **args)
    revoked.unlink()
    assert not (work / "approval.json").exists()
    with monkeypatch.context() as patch:
        deposit = cpu.custody.publish
        def stop_after_grant(path, payload):
            assert path == work / "approval.json"
            deposit(path, payload)
            raise InterruptedError
        patch.setattr(cpu.custody, "publish", stop_after_grant)
        with pytest.raises(InterruptedError):
            producer.consume_reserved_review(server, **args)
    assert not (work / "review-start.json").exists()
    assert cpu.fingerprint(work / "approval.json") == auth_sha
    before_grant = (work / "approval.json").stat().st_ino
    native_state.mkdir(parents=True)
    claim = dict(operation_sha256=native, authorization_sha256=auth_sha)
    store(native_state / "intent.json", dict(lease=claim, plan=plan))
    post = dict(lease_operation_sha256=native, cuda_pids=[], policy_compliant=True,
                exclusive_lease_verified=True, resource_release_verified=True, worker_close_verified=True,
                policy_sha256=plan["policy_sha256"], timed_out=outcome == "TIMED_OUT", dq_post_exit=dict(cgroup_state="removed"),
                process=dict(exit_code=0, running=False, oom_killed=False, execution_id="cpu-test"))
    terminal = dict(operation_sha256=native, status=outcome, postflight_sha256=digest(post),
                    result=dict(reviewer=flow.REVIEWER, raw="B | Prueba", code="B", basis="Prueba", seconds=0)
                    if outcome == "SUCCEEDED" else None)
    store(native_state / "decision.json", dict(postflight=post, terminal=terminal))
    release = dict(lease=claim, terminal_sha256=digest(terminal), postflight_sha256=digest(post),
                   cgroup_state="removed", execution_id="cpu-test")
    released = lease / (native + ".release.json")
    store(released, {**release, "cgroup_state":"active"})
    with pytest.raises(Denied):
        publish_released_review(server, outbox, lease, work, ready, wall_seconds=4)
    assert not list(outbox.iterdir())
    store(released, release)
    for wrong in (dict(ready, reservation_sha256=digest(15)), dict(ready, budget={}), dict(ready, issued_sha256=digest(16))):
        with pytest.raises(Denied):
            publish_released_review(server, outbox, lease, work, wrong, wall_seconds=4)
    # Entrada del emisor. El productor solo puede conciliar la intención preexistente.
    store(marker, dict(ready, reservation_sha256=digest(15)))
    calls = []

    def reconcile(*args, approval_pin):
        calls.append(args[-1])
        assert args[1] == expected and args[2] == files and approval_pin == auth_sha
        return terminal, release

    monkeypatch.setattr(cpu, "review_once", reconcile)
    with pytest.raises(Denied):
        producer.consume_reserved_review(server, **args)
    store(marker, ready)
    revoked.touch()
    with pytest.raises(Denied, match="REVOKED"):
        producer.consume_reserved_review(server, **args)
    revoked.unlink()
    assert not calls
    original = publisher.fixed_file

    def interrupt(path, data):
        if path.name == key + ".terminal.json":
            raise InterruptedError
        original(path, data)

    with monkeypatch.context() as patch:
        patch.setattr(publisher, "fixed_file", interrupt)
        with pytest.raises(InterruptedError):
            producer.consume_reserved_review(server, **args)
    assert server.handle(query)["status"] == "PENDING" and calls == [1]
    assert (outbox / (key + ".json")).exists() == (outcome == "SUCCEEDED")
    revoked.touch()
    before = producer.consume_reserved_review(server, **args)
    assert server.handle(query) == producer.consume_reserved_review(server, **args) == before
    assert (work / "approval.json").stat().st_ino == before_grant
    reader = ReviewClosures(state=state, outbox=outbox, supervisor_uid=uid, session_id=sid,
                            descriptor=registry.get(query), authority=authority, custody=custody, key=key)
    assert reader.call(**query) == before
    assert reader.call(**dict(query, operation_sha256=generation)) == dq
    for changed in (dict(action="submit"), dict(action="recover"), dict(action="cancel"),
                    dict(session_id=str(uuid4())), dict(operation_sha256=digest("unrelated"))):
        with pytest.raises(Denied, match="STATUS_ONLY"):
            reader.call(**dict(query, **changed))
    with pytest.raises(Denied, match="REVIEW_DIVERGENT"):
        reader.read_released(dq, session_id=sid, operation_sha256=generation)
    assert calls == [1] and before["status"] == outcome and not list(state.glob("*.reserved.json"))
    if outcome != "SUCCEEDED":
        assert "output_sha256" not in before and not list(outbox.iterdir())
        return
    assert fetch(reader, record, context, PROFILE)["runtime"]["review"] == before
    with pytest.raises(Denied):
        publish_released_review(server, outbox, lease, work, ready, wall_seconds=181)
    store(origin_file, {**dq, "release_sha256":digest(17)})
    with pytest.raises(Denied):
        server.handle(query)
    store(origin_file, dq)
    if uid == 0:
        return  # El cliente exige un supervisor sin privilegios.

    # Transporte de prueba. El servicio de producción prohíbe compartir UID con el runner.
    from socketserver import StreamRequestHandler

    class TestTransport(StreamRequestHandler):
        def handle(self):
            try:
                reply = server.handle(dispatch.decode(self.rfile.readline(dispatch.LIMIT)))
            except Denied as exc:
                reply = {"error": str(exc)}
            self.wfile.write(dispatch.canonical_bytes(reply) + b"\n")

    with TemporaryDirectory() as temporary:
        endpoint = Path(temporary) / "review.sock"
        with pytest.raises(Denied, match="INVALID_PEER"):
            dispatch.serve(endpoint, uid, server)
        with dispatch.BoundedServer(str(endpoint), TestTransport) as transport:
            endpoint.chmod(0o660)
            thread = Thread(target=transport.serve_forever, args=(0.05,), daemon=True)
            thread.start()
            try:
                client = SupervisorClient(endpoint, outbox, supervisor_uid=uid, timeout_seconds=4)
                assert fetch(client, record, context, PROFILE)["runtime"]["review"] == before
                with pytest.raises(Denied, match="STATUS_ONLY"):
                    client.call("submit", session_id=sid, operation_sha256=key)
            finally:
                transport.shutdown()
                thread.join(timeout=5)
            assert not thread.is_alive()


def test_cpu_producer_binds_approval_to_inputs_and_one_attempt(tmp_path, monkeypatch):
    from hashlib import sha256
    from types import SimpleNamespace
    from scripts import personal_review_runtime as cpu
    from src.tfg_phase0.development_review_authority import review_request

    sid, authority, custody = str(uuid4()), digest("authority"), digest("custody")
    dq = dict(status="SUCCEEDED", operation_sha256=digest(1), output_sha256=digest(2),
              terminal_sha256=digest(3), release_sha256=digest(4), reservation_sha256=digest(5))
    dq["sha256"] = digest(dq)
    op = dict(session_id=sid, operation_id=str(uuid4()), stage="question", round=0, input_sha256=digest(6))
    result = dict(main_question="¿Hay bancos?", clarifications=[], panel_sha256=digest(7))
    question = dict(**result, native_terminal_sha256=dq["terminal_sha256"])
    context = dict(projection=question, round_sha256=digest(question), previous_turns=[],
                   description_initial="Veo una plaza.", images=[],
                   operation_id=op["operation_id"], reviewer=flow.REVIEWER, admission_policy=flow.VERSION,
                   ground_truth_used=False)
    record = dict(operation=op, status="SUCCEEDED", terminal=dict(**op, status="SUCCEEDED", released=True,
                  result=result, telemetry=dict(supervisor_terminal=dq, pgx_authority_sha256=authority)))
    request = review_request(record, context, PROFILE)
    work = tmp_path / "cpu"
    image = dict(image_ref="I1", sha256=digest(100), logical_path="fixture.jpg")
    for fields in (dict(images=None), dict(images=[image, image]), dict(description_initial="  "),
                   dict(images=[dict(image, sha256="")])):
        with pytest.raises(ValueError, match="Contexto"):
            review_request(record, {**context, **fields}, PROFILE)
    assert review_request(record, {**context, "images":[image]}, PROFILE) != request
    work.mkdir(mode=0o700)
    (work / "input").mkdir()
    worker = tmp_path / "fixture.py"
    worker.write_bytes(b"# fixture")
    panel = work / "input/panel.jpg"
    panel.write_bytes(b"fixture")
    dialogue_path = work / "input/dialogue.json"
    dialogue = dict(description=context["description_initial"], turns=[],
                    question=question["main_question"], image_refs=[])
    dialogue_path.write_text(json.dumps(dialogue))
    for artifact in (worker, panel, work / "input/dialogue.json"):
        artifact.chmod(0o600)
    monkeypatch.setattr(cpu, "model_directory", lambda **kwargs: tmp_path)
    monkeypatch.setattr(cpu, "verified_assets", lambda _: {"model": digest("fixture")})
    expected, files, _ = cpu.prepare_review(work, session="dq-iterative-" + sid,
                                            scope_hash=digest(context), worker=worker)
    plan = cpu.build_plan(expected, files=files, image_id=cpu.IMAGE)
    descriptor = dict(contract=flow.REVIEW_STATUS, request=request, generation_sha256=dq["operation_sha256"],
                      custody_sha256=custody, plan_sha256=digest(plan),
                      issued_sha256=digest(8), reservation_sha256=digest(9))
    ready = dict(request=request, budget=flow.REVIEW, issued_sha256=digest(8), reservation_sha256=digest(9))
    raw = cpu.custody.native_bytes(dict(contract_version="atlas-dq53-operator-approval-v1",
        operation_sha256=plan["operation_sha256"], plan_sha256=digest(plan), mode="real",
        expires_at=(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(), maximum_launches=1, approved=True))
    grant = work / "approval.json"
    attempts = []
    def status(action, *, session_id, operation_sha256):
        assert action == "status" and session_id == sid
        if operation_sha256 == dq["operation_sha256"]:
            return dq
        assert operation_sha256 == digest(request)
        return dict(operation_sha256=operation_sha256, status="PENDING")

    pin = sha256(raw).hexdigest()
    def once(*args, approval_pin):
        attempts.append(args[-1])
        assert args[1] == expected and args[2] == files and approval_pin == pin
        return {"status": "STOPPED_MEMORY"}, {}

    monkeypatch.setattr(cpu, "review_once", once)
    args = dict(record=record, scope=context, profile=PROFILE, worker=worker, ready=ready, descriptor=descriptor,
                client=SimpleNamespace(call=status), authority_sha256=authority, custody_sha256=custody,
                approval_sha256=pin, live=lambda: None)
    with pytest.raises(FileNotFoundError):
        cpu.review_reserved(work, **args)
    assert not grant.exists()
    grant.write_bytes(raw)
    grant.chmod(0o600)
    for wrong in (dict(approval_sha256=digest(10)), dict(authority_sha256=digest(11)),
                  dict(custody_sha256=digest(12)), dict(ready=dict(ready, reservation_sha256=digest(13))),
                  dict(descriptor=dict(descriptor, generation_sha256=digest(14)))):
        with pytest.raises(Denied):
            cpu.review_reserved(work, **{**args, **wrong})
    for changed in (dict(question="¿Hay árboles?"), dict(turns=[{}]), dict(image_refs=["imagen-ajena"]),
                    dict(description="Otro lugar"), dict(extra=True)):
        dialogue_path.write_text(json.dumps({**dialogue, **changed}))
        with pytest.raises(Denied, match="PGX_REVIEW_DIVERGENT"):
            cpu.verify_review_dialogue(work, context)
    dialogue_path.write_text(json.dumps(dialogue))
    assert cpu.verify_review_dialogue(work, context) == files["dialogue"]
    panel.write_bytes(b"changed")
    with pytest.raises(Denied):
        cpu.review_reserved(work, **args)
    panel.write_bytes(b"fixture")
    assert not attempts
    assert cpu.review_reserved(work, **args)[0]["status"] == "STOPPED_MEMORY"
    assert attempts == [1] and grant.read_bytes() == raw


@pytest.mark.parametrize("change", ["disabled", "expires", "publisher", "runner", "partition",
                                    "quota", "duration", "manifest", "budget", "omitted", "success"])
def test_custodian_budget_conforms_to_exact_reviewed_authority(tmp_path, change):
    from src.tfg_phase0.pgx_observer_dispatch import publish_development_budget
    doc, auth = candidate()
    manifest, budget = observer_delivery(doc, auth)
    inbox, grants = tmp_path / "in", tmp_path / "out"
    for folder in (inbox, grants):
        folder.mkdir()
        folder.chmod(0o2750)
    if change == "disabled":
        budget["additional_spend_allowed"] = True
    if change == "expires":
        budget["expires_at"] = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    if change == "publisher":
        manifest["grant_publisher_uid"] += 1
    if change == "runner":
        manifest["runner_uid"] = 995
    if change == "partition":
        manifest["partition"] = "independent_evaluation"
    if change == "quota":
        budget["maximum_calls"] += 1
    if change == "duration":
        manifest["timeout_seconds"] = 120
    for name, body in (("manifest", manifest), ("budget", budget)):
        body.pop("sha256")
        body["sha256"] = digest(body)
        doc["fixed_inputs"]["observer_" + name] = digest("otro") if change == name else body["sha256"]
        if change != "omitted":
            path = inbox / ("observer." + name + ".json")
            path.write_text(json.dumps(body))
            path.chmod(0o600)
    def publish():
        return publish_development_budget(inbox, grants, fixed=doc["fixed_inputs"], timeout=120,
            observer_sha256=manifest["sha256"], deadline=datetime.fromisoformat(auth["expires_at"]))
    if change != "success":
        with pytest.raises(Denied, match="BUDGET_UNVERIFIED"):
            publish()
        assert not list(grants.iterdir())
        return
    assert publish() == manifest
    target, = grants.iterdir()
    assert target.name == manifest["parent_sha256"] + ".budget.json" and json.loads(target.read_bytes()) == budget
    first = target.stat().st_ino
    assert publish() == manifest and target.stat().st_ino == first


def test_review_producer_waits_for_custody_and_reuses_closures(tmp_path, monkeypatch):
    from hashlib import sha256
    from types import SimpleNamespace
    from scripts import pgx_review_producer as cpu

    doc, permission = candidate()
    session = doc["session_id"]
    authority = digest(permission)
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    inbox.chmod(0o2750)
    registry = SimpleNamespace(publisher_uid=os.geteuid(), authority_sha256=authority, root=tmp_path)
    dispatcher = SimpleNamespace(registry=registry, custody_sha256=doc["fixed_inputs"]["custody_receipt"])
    args = dict(document=doc, permission=permission, work_root=tmp_path, worker=tmp_path/"worker",
                outbox=tmp_path, inbox=inbox)
    slots = ["review-a1-q1", "review-a2-q1", "review-a1-q2", "review-a1-q3"]
    consumed = {}

    def touch(slot, body):
        data = dict(permission_sha256=authority, slot=slot, **body)
        raw = dict(data, sha256=digest(data))
        (inbox / f"{slot}.input.json").write_text(json.dumps(raw))
        marker = dict(reservation_sha256=digest(slot), issued_sha256=digest([slot]))
        (inbox / f"{slot}.ready.json").write_text(json.dumps(marker))

    def publish(interval):
        assert 0 < interval <= 2
        if len(consumed) == len(slots):
            touch("handoff", {})
            return
        slot = slots[len(consumed)]
        path = tmp_path / slot
        path.mkdir(mode=0o700)
        content = json.dumps(dict(expires_at=permission["expires_at"], slot=slot)).encode()
        (path/"approval.json").write_bytes(content)
        touch(slot, dict(record=dict(operation=dict(session_id=session)),
                         review_approval_sha256=sha256(content).hexdigest()))

    def consume(server, **kw):
        assert server is dispatcher and kw["profile"] == PROFILE
        kw["live"]()
        slot = kw["slot"]
        assert kw["work"] == tmp_path / slot
        previous = consumed.setdefault(slot, kw["approval_sha256"])
        assert kw["approval_sha256"] == previous
        return dict(status="SUCCEEDED")

    monkeypatch.setattr(cpu, "consume_reserved_review", consume)
    with pytest.raises(Denied, match="AUTHORITY_DIVERGENT"):
        cpu.consume_session(dispatcher, **dict(args, permission=dict(permission, approved=False)), wait=publish)
    with pytest.raises(InterruptedError):
        def interrupt(_):
            raise InterruptedError
        cpu.consume_session(dispatcher, **args, wait=interrupt)
    assert not consumed
    publish(1)
    first = tmp_path / slots[0] / "approval.json"
    original = first.read_bytes()
    first.write_bytes(original + b" ")
    with pytest.raises(Denied, match="REVIEW_DIVERGENT"):
        cpu.consume_session(dispatcher, **args, wait=publish)
    assert not consumed
    first.write_bytes(original)
    for _ in range(2):
        assert cpu.consume_session(dispatcher, **args, wait=publish) == {"status": "REVIEWS_CLOSED", "reviews": 4}
        assert list(consumed) == slots
    (tmp_path / (authority + ".revoked")).touch()
    with pytest.raises(Denied, match="REVOKED"):
        cpu.consume_session(dispatcher, **args, wait=publish)


def test_text_chain_binds_every_round_to_released_answers(monkeypatch):
    from types import SimpleNamespace
    from hashlib import sha256
    from scripts.prepare_pgx_text_scope import reviewed_text_history
    from src.tfg_phase0 import refinement_pipeline as pipeline
    from src.tfg_phase0.development_dialogue_profile import bind_session, VERSION, TEXT

    doc, auth = candidate()
    text = "Veo una plaza."
    monkeypatch.setattr(pipeline, "PGX_DEVELOPMENT_TEXT_SHA256", sha256(text.encode()).hexdigest())
    state = dict(query_id=doc["session_id"], original=dict(literal=text), events=[])
    check = dict(id=doc["session_id"], description=text, text_state=state, visual_profile="B_adaptive",
                 visual_minimum=0, reserve_size=50, flexible_units_only=True, question_policy=VERSION,
                 interactive_modules=dict(dialogue=True, osm=False, vlm=False), round=0,
                 queries=[], rankings=[], turns=[], text_proposals=[])
    bind_session(check, units=TEXT, seal=PROFILE)
    history, statuses = [], {}
    ledger = SimpleNamespace(document=doc, approval=auth, _history=lambda _:history)
    rounds = []
    for row in flow.follows(doc, statuses.get):
        name = row["id"]
        output = digest(name)
        if row["kind"] == "qwen":
            request = dict(authority_sha256=digest(auth), operation=dict(
                session_id=doc["session_id"], round=check["round"], input_sha256=digest(name)))
            assert reviewed_text_history(check, request, ledger) == history
            rounds.append(check["round"])
            if check["round"]:
                for key in ("turns", "rankings", "queries", "text_proposals"):
                    before = check[key][0].copy()
                    check[key][0].update(answer="Distinto", state_sha256=digest(False))
                    with pytest.raises(Denied):
                        reviewed_text_history(check, request, ledger)
                    check[key][0] = before
                with pytest.raises(Denied):
                    reviewed_text_history(check, dict(request, authority_sha256=digest(4)), ledger)
            event = dict(proposal=name, review=digest(name))
            state["events"].append(event)
            check["text_proposals"].append(event.copy())
            output = digest(state)
            check["queries"].append(dict(state_sha256=output))
        elif row["kind"] == "ct2l":
            check["rankings"].append(dict(stage=name))
            output = digest(check["rankings"][-1])
        elif row["kind"] == "observer":
            check["round"] += 1
            turn = dict(question="¿Hay árboles?", round=check["round"], clarifications=[], answer="No lo veo.")
            check["turns"].append(turn)
            output = digest(turn)
        op = scope.child(doc, auth, history, doc["fixed_inputs"], stage_id=name,
                         input_sha256=digest(name), plan_sha256=digest(row))
        statuses[name] = flow.ADMIT
        outcome = scope.terminal(op, status=flow.ADMIT, output_sha256=output, validated_decision_sha256=digest(1),
                                 native_terminal_sha256=digest([name,1]), release_sha256=digest([name,2]))
        history.append(dict(operation=op, terminal=outcome))
    assert rounds == [0, 1, 2, 3]


def test_productor_cierra_tras_veto_validado_sin_otra_espera(tmp_path):
    from threading import Lock
    from types import SimpleNamespace
    from scripts import pgx_review_producer as producer, pgx_publish_reserved_operation as app
    from backend.atlas_api.factorial_adapter import check_issuer_veto
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful

    doc, permission = candidate()
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    inbox.chmod(0o2750)
    registry = SimpleNamespace(publisher_uid=os.geteuid(), authority_sha256=digest(permission), root=tmp_path)
    dispatcher = SimpleNamespace(registry=registry, custody_sha256=doc["fixed_inputs"]["custody_receipt"])
    bindings = tmp_path / "bindings"
    bindings.mkdir(mode=0o750)
    runner = SimpleNamespace(bindings=bindings, publisher_uid=os.geteuid(), session_authorities=None,
                             authority_for=lambda sid: digest(permission))
    state = {"status": "awaiting_authorization"}
    store = SimpleNamespace(lock=Lock(), load=lambda sid: state)
    check_issuer_veto(runner, doc["session_id"], store)

    def consume():
        return producer.consume_session(dispatcher, document=doc, permission=permission, work_root=tmp_path,
                    worker=tmp_path/"worker", outbox=tmp_path, inbox=inbox, wait=lambda _:pytest.fail("bloqueo"))

    for _ in range(2):
        app.publish_veto(inbox, doc, permission, "qwen-e0")
        assert consume() == dict(status="TERMINAL_VETO", slot="qwen-e0", reviews=0)
        app.publish_veto(bindings, doc, permission, "qwen-e0")
        with pytest.raises(CampaignUnsuccessful, match="PGX_TERMINAL_VETO") as closed:
            check_issuer_veto(runner, doc["session_id"], store)
        assert closed.value.diagnostic == {"session_id": doc["session_id"], "slot": "qwen-e0"}
    with pytest.raises(Denied):
        check_issuer_veto(runner, str(uuid4()), store)
    state["status"] = "text"
    check_issuer_veto(runner, doc["session_id"], store)
    path = inbox / "terminal-veto.json"
    original = json.loads(path.read_bytes())
    for k, v in (("slot", "inexistente"), ("permission_sha256", "0"*64), ("session_id", str(uuid4())),
                 ("status", "SUCCEEDED")):
        fields = {**original, k:v}
        del fields["sha256"]
        path.write_text(json.dumps({**fields,"sha256":digest(fields)}))
        with pytest.raises(Denied, match="TERMINAL_VETO"):
            consume()
    path.write_text(json.dumps(original))
    (inbox/"handoff.ready.json").touch()
    with pytest.raises(Denied, match="TERMINAL_VETO"):
        consume()
