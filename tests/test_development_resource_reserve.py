"""Simulación aislada sin GPU, inferencias, contenedores ni permisos reales."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from threading import Event, RLock
import json

import pytest

from scripts import personal_dq_fallback as recovery
from src.tfg_phase0 import dq_semantic_targets as context, qwen_literal_preservation as q
from src.tfg_phase0.dialogue_text_blocks import digest
from backend.atlas_api.dialogue_workers import StageStopped


def scene(text):
    return dict(original=text, history=[], panel={"images":[{"rank":1, "sha256":"a"*64}]},
                ranking={"results":[]}, ct2l_terminal_sha256="b"*64)


@pytest.mark.parametrize("text", ["No veo un edificio.", "Quizá veo un edificio.", "Veo una puerta. Veo otra puerta.",
                                  "Veo parte de un edificio.", "Veo un banco. Rectifico, es un muro."])
def test_empty_or_unsafe(text):
    assert recovery.reserve_question(context, scene(text), []) is None


def test_recheck_unknown_and_known():
    payload = scene("Veo un edificio.")
    first = recovery.reserve_question(context, payload, [])
    assert first["question"] == "¿Cuántas plantas tiene el edificio?"
    assert first["level"] == "B" and not first["checks"]["discriminative"]
    for answer in ["No sé.", "Tiene cuatro plantas."]:
        payload["history"] = [{"question":first["question"], "answer":answer}]
        follow = recovery.reserve_question(context, payload, [])
        assert follow is None or follow["property"] != "plantas"
    assert recovery.reserve_question(context, scene("Veo un edificio."), [first["question"]]) != first


def simulator(tmp_path, monkeypatch, code):
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts import personal_dq_cpu as cpu, personal_review_runtime
    from src.tfg_phase0 import dq_iterative_context
    # El controlador de desarrollo carga el contexto autocontenido sellado.
    for attr in ("ObservationLedger", "eligible_targets", "target_issue", "_AREA_SURFACES"):
        monkeypatch.setattr(dq_iterative_context, attr, getattr(context, attr), raising=False)
    monkeypatch.setattr(personal_review_runtime, "infer", lambda *a, **k: pytest.fail("Carga de revisor"))
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path/"owner.json")
    monkeypatch.setattr(StageLease, "for_host", lambda: lease)
    now = datetime.now(timezone.utc)
    payload = scene("Veo un edificio.")
    operation = dict(stage="question", session_id="s", operation_id="op", round=0)
    scope = dict(development_question_fallback=dict(id="s",description=payload["original"],development_only=True),
                 campaign_authorized=False, ground_truth_used=False, last_new_stage=(now+timedelta(minutes=1)).isoformat(),
                 development_literal_reserve="observable-templates/v1", development_semantic_targets="dq-preselected-target-v2")
    (tmp_path/"scope.json").write_text(json.dumps(scope))
    expected = dict(stage="E0",operation_id="op", input=dict(pgx_session_id="s",ct2l_terminal_sha256="b"*64))
    expected.update(component="dq_pilot", ground_truth_used=False)
    expected["input"]["request_sha256"] = "c"*64
    expected["input"]["request"] = dict(question_recovery=dict(version=cpu.POLICY))
    key = digest(expected)
    plan = dict(operation_sha256=key,execution_variant=cpu.dq.PROFILE, maximum_launches=1, retries=0)
    slot = tmp_path/"question-work/s/dq-q1-slot1"
    slot.mkdir(parents=True)
    if code == "GB10_UNSAFE":
        packet = slot/"packets"/key
        packet.mkdir(parents=True)
        (packet/"pending.json").write_text(json.dumps({"expected":expected,"plan":plan}))
    terminal = {**operation,"status":code,"result":{},"released":True,"telemetry":{"gb10_unsafe":{"unclaimed":key}}}
    if code != "GB10_UNSAFE":
        terminal["telemetry"] = {}
    session = dict(id="s",description=payload["original"],round=0,turns=[],question_maximum_attempts=3,
                   panels=[{"round":0, "ranking_sha256":digest(payload["ranking"]), **payload["panel"]}],
                   rankings=[{"ranking":payload["ranking"]}],
                   workers=[dict(operation=operation,status=code,terminal=terminal)])
    class Supervised:
        def generate_question(self, session, event, payload):
            if code == "SUCCEEDED":
                return "literal revisado", []
            raise StageStopped(code)
    class Controller(recovery.DevelopmentQuestionFallback, Supervised):
        root = tmp_path/"expanded/sessions"
        lock = RLock()
        def sync_cancellation(self, session):
            pass
    return Controller(), session, payload, key, cpu


@pytest.mark.parametrize("code", ["STOPPED_MEMORY","GB10_UNSAFE","FAILED","TIMED_OUT","SUCCEEDED"])
def test_release_or_preflight(tmp_path, monkeypatch, code):
    store, state, payload, _, cpu = simulator(tmp_path, monkeypatch, code)
    def verified(*args):
        assert args[-1] == (code,)
        return {"device":cpu.dq.PROFILE, "status":code}
    monkeypatch.setattr(cpu, "_generator_release", verified)
    monkeypatch.setattr(recovery, "reconcile_after_veto", lambda *args: {"mode":"worker_closed"})
    main, clarifications = store.generate_question(state, Event(), payload)
    if code == "SUCCEEDED":
        assert main == "literal revisado" and "development_fallbacks" not in state
    else:
        assert main == "¿Cuántas plantas tiene el edificio?" and not clarifications
        proof = state["development_fallbacks"]["0"]
        assert proof["model_calls"] == 0 and proof["origin"] == "deterministic_fallback"
        assert proof["cause"] == ("memory" if code in {"STOPPED_MEMORY","GB10_UNSAFE"} else "technical")


@pytest.mark.parametrize("tamper", ["claim","execution","release","owner","turn","unreleased","cancel","operation","review","result","profile","retry"])
def test_fail_closed(tmp_path, monkeypatch, tamper):
    store, state, payload, key, _ = simulator(tmp_path, monkeypatch, "GB10_UNSAFE")
    event = Event()
    if tamper in {"claim","execution","release"}:
        (tmp_path/f"{key}.{tamper}.json").touch()
    if tamper == "owner":
        (tmp_path/"owner.json").touch()
    if tamper == "turn":
        state["turns"].append({})
    if tamper == "unreleased":
        state["workers"][0]["terminal"]["released"] = False
    if tamper == "operation":
        state["workers"][0]["terminal"]["operation_id"] = "other"
    if tamper == "review":
        state["workers"][0]["question_review"] = {"status":"REJECTED"}
    if tamper == "result":
        state["workers"][0]["terminal"]["result"] = {"unreviewed": True}
    if tamper in {"profile","retry"}:
        path = tmp_path/"question-work/s/dq-q1-slot1/packets"/key/"pending.json"
        data = json.loads(path.read_bytes())
        data["plan"].update({"execution_variant":"other"} if tamper=="profile" else {"retries":1})
        path.write_text(json.dumps(data))
    if tamper == "cancel":
        event.set()
    with pytest.raises(StageStopped):
        store.generate_question(state, event, payload)
    assert "development_fallbacks" not in state


def test_text_and_quantity():
    for value in ("dos", "2"):
        source = f"A mi derecha veo una calle estrecha con {value} plátanos de sombra."
        assert "2 plane trees" in q.reinforce("test", source)
        assert not q.compare(source, ["To my right I see a narrow street with two plane trees."])
        assert {"deictic","quantity_or_unit"} <= {r["kind"] for r in q.compare(
            source, ["I see a narrow street with plane trees on the right."])}
    assert list(q._quantities("doce", "es")) == list(q._quantities("12", "en"))


def test_quantity_one_preserves_partitives_and_avoids_impersonal_subjects():
    from src.tfg_phase0.qwen_literal_preservation import _quantities
    assert list(_quantities("uno de sus lados", "es")) == list(_quantities("one of its sides", "en")) == [("1","count")]
    assert not list(_quantities("from which one can observe", "en"))
    assert not list(_quantities("on one side", "en"))
    assert list(_quantities("one of the two trees", "en")) == [("1","count"),("2","count")]
    assert list(_quantities("one floor", "en")) == [("1","floor")]
    assert list(_quantities("where one can see two trees", "en")) == [("2","count")]


def test_bounded_nominal_questions_and_spatial_counts():
    from src.tfg_phase0.dq_observation_ledger import ObservationLedger
    from src.tfg_phase0.dq_semantic_targets import eligible_targets, target_issue
    def issues(text, entity, attribute, questions):
        ledger = ObservationLedger(text)
        panel = [dict(image_ref="I1", sha256="a"*64)]
        t, = [t for t in eligible_targets(ledger,panel) if t.entity==entity and t.attribute==attribute]
        return [target_issue(ledger,t,q) for q in questions]
    # Repetir el deíctico del relato no acota el área de recuento.
    assert all(issues("Hay arbustos y árboles alrededor.", "arbusto:plural", "cantidad", [
        "¿Cuántos arbustos hay alrededor?", "¿Cuántos arbustos hay alrededor del edificio?",
        "¿Cuántos arbustos se ven alrededor?"]))
    assert issues("Hay arbustos y árboles.", "arbusto:plural", "cantidad", [
        "¿Cuántos arbustos hay alrededor?"])[0]
    for text, entity, prop, pattern in [
        ("Hay un edificio alto enfrente.", "edificio", "color", "Cómo es el color del edificio"),
        ("Se ve un sendero más pequeño.", "sendero", "anchura", "Cuál es la anchura aparente del sendero"),
    ]:
        valid, *invalid = issues(text,entity,prop,["¿"+pattern+extra+"?" for extra in ("", " de piedra", " y su forma", " a la derecha")])
        assert valid is None and all(invalid)


@pytest.mark.parametrize("tamper", ["none","cgroup","terminal","lease","execution","native","review","cuda","running","loads","calls","oom","missing","mismatch","noack",
                                   "missing_final","symlink","hash","final_cuda","final_process","final_foreign",
                                   "final_owner","final_key","final_worker","final_resources"])
def test_memory_release_evidence_without_mocking_generator_release(tmp_path, monkeypatch, tamper):
    store, state, payload, key, cpu = simulator(tmp_path,monkeypatch,"STOPPED_MEMORY")
    slot = tmp_path/"question-work/s/dq-q1-slot1"
    monkeypatch.setattr(cpu.dq.host, "CGROUPS",tmp_path)
    expected=dict(stage="E0",operation_id="op",component="dq_pilot",ground_truth_used=False,
                  input=dict(pgx_session_id="s",ct2l_terminal_sha256="b"*64,request_sha256="c"*64,
                             request=dict(question_recovery=dict(version=cpu.POLICY))))
    assert digest(expected)==key
    packet=slot/"packets"/key
    packet.mkdir(parents=True)
    (packet/"pending.json").write_text(json.dumps(dict(expected=expected,plan=dict(execution_variant=cpu.dq.PROFILE))))
    process=dict(execution_id="x", terminated=True, running=tamper=="running", restarting=False,oom_killed=tamper=="oom")
    post=dict(process=process,lease_operation_sha256=key,cuda_pids=[1] if tamper=="cuda" else [],
              exclusive_lease_verified=True,host_snapshot=dict(foreign_cuda_processes=[]),
              resource_release_verified=False,worker_close_verified=False,stop_reason="host_resource_guard")
    native=dict(status="STOPPED_MEMORY",operation_sha256=key,process=process,release=dict(cuda_released=True),
                evidence=dict(postflight_sha256=digest(post)))
    folder=slot/"native-state"/key
    folder.mkdir(parents=True)
    (folder/"decision.json").write_text(json.dumps(dict(terminal=native,postflight=post)))
    (packet/"execution").mkdir()
    if tamper!="missing":
        failure=dict(request_sha256=("b" if tamper=="mismatch" else "c")*64,stage="resource_guard",
                     status="failed",code="MEMORY_PRESSURE_BLOCKED",retry_permitted=tamper=="noack",
                     model_loads=int(tamper=="loads"),generate_calls=int(tamper=="calls"))
        (packet/"execution/failure.json").write_text(json.dumps(failure))
    state["workers"][0]["terminal"]["telemetry"]["supervisor_terminal"]=dict(native)
    final=dict(post, resource_release_verified=tamper!="final_resources", worker_close_verified=tamper!="final_worker")
    if tamper=="final_cuda": final["cuda_pids"]=[1]
    if tamper=="final_foreign": final["host_snapshot"]={"foreign_cuda_processes":[1]}
    if tamper=="final_process": final["process"]=dict(process,execution_id="other")
    if tamper=="final_owner": final["exclusive_lease_verified"]=False
    if tamper=="final_key": final["lease_operation_sha256"]="0"*64
    recovery_file=folder/"recovery-release.json"
    if tamper=="symlink":
        (folder/"other").write_text(json.dumps(final))
        recovery_file.symlink_to(folder/"other")
    elif tamper!="missing_final":
        recovery_file.write_text(json.dumps(final))
    release=dict(terminal_sha256=digest(native),lease=dict(operation_sha256=key,lease_id="a"),
                 execution_id="x",cgroup_state="removed",postflight_sha256="b"*64 if tamper=="hash" else digest(final))
    execution=dict(lease_id="a",execution_id="x",cgroup_path="/group")
    if tamper=="cgroup": (tmp_path/"group").mkdir()
    if tamper=="terminal": release["terminal_sha256"]="0"*64
    if tamper=="lease": execution["lease_id"]="b"
    if tamper=="execution": execution["execution_id"]="other"
    if tamper=="native": native["status"]="SUCCEEDED"
    if tamper=="review": (slot/"review-request.json").touch()
    (slot/"native.json").write_text(json.dumps(native))
    (tmp_path/(key+".release.json")).write_text(json.dumps(release))
    (tmp_path/(key+".execution.json")).write_text(json.dumps(execution))
    if tamper=="none":
        main,_=store.generate_question(state,Event(),payload)
        assert main=="¿Cuántas plantas tiene el edificio?"
        proof=state["development_fallbacks"]["0"]["released_attempts"][0]
        assert proof["status"]=="STOPPED_MEMORY"
        assert proof["reconciliation"]["postflight_sha256"]==digest(post)
        assert proof["reconciliation"]["final_postflight_sha256"]==digest(final)
    else:
        with pytest.raises(StageStopped):
            store.generate_question(state,Event(),payload)
        assert not state.get("development_fallbacks")


def test_quantity_with_place_requires_confirmed_container():
    from src.tfg_phase0.dq_observation_ledger import ObservationLedger
    from src.tfg_phase0.dq_semantic_targets import eligible_targets, target_issue
    ledger=ObservationLedger("Estoy en una plaza con bancos y una estatua.")
    target,=[t for t in eligible_targets(ledger,[dict(image_ref="I1",sha256="b"*64)])
             if t.entity=="banco:plural" and t.attribute=="cantidad"]
    assert target_issue(ledger, target, "¿Cuántos bancos hay en la plaza?") == "unsupported_modifier"
    for predicate in ("ves", "se ven", "se distinguen"):
        literal=f"¿Cuántos bancos {predicate} en la plaza?"
        assert target_issue(ledger,target,literal) is None
        for wrong in ("la calle","el edificio","la plaza y en la calle","la plaza cercana","la imagen"):
            assert target_issue(ledger,target,literal.replace("la plaza",wrong))
        ledger.entities["banco:plural"].containers.clear()
        assert target_issue(ledger,target,literal)
        ledger.entities["banco:plural"].containers.add("plaza")


def test_neutral_spatial_question_requires_same_observation_and_no_assumption():
    from src.tfg_phase0.dq_observation_ledger import ObservationLedger
    from src.tfg_phase0.dq_semantic_targets import eligible_targets, target_issue
    ledger=ObservationLedger("Estoy cerca de una zona de agua, con un camino que la bordea y varios bancos desde los que se puede observar.")
    target,=[t for t in eligible_targets(ledger,[dict(image_ref="I1",sha256="b"*64)])
             if t.entity=="banco:plural" and t.attribute=="disposición"]
    literal="¿Cómo están dispuestos los bancos en relación con el camino?"
    assert target_issue(ledger,target,literal) is None
    for extra in ("el camino de tierra","el puente","los bancos","el camino a tu izquierda"):
        assert target_issue(ledger,target,literal.replace("el camino",extra))
    ledger.entities["camino"].spans.clear()
    assert target_issue(ledger,target,literal)


def test_adjacent_is_not_at_and_count_stays_attached():
    def kinds(es,en):return {x["kind"] for x in q.compare(es,[en])}
    assert "adjacency" in kinds("Estoy junto a un cruce de calles.", "I am at a street intersection.")
    assert "adjacency" not in kinds("Estoy junto a un cruce de calles.", "I am next to a street intersection.")
    assert "binding" not in kinds("Hay un edificio enfrente.", "There is a building in front.")
    assert "attribution" in kinds("dos árboles y tres bancos","2 benches and 3 trees")
    assert "attribution" not in kinds("dos árboles y tres bancos","2 trees and 3 benches")


@pytest.mark.parametrize("damage", ["none", "rewrite", "orphan", "change", "symlink", "lease", "cancel"])
def test_resume_template_after_interrupted_session_write(tmp_path, monkeypatch, damage):
    store, state, payload, key, _ = simulator(tmp_path, monkeypatch, "GB10_UNSAFE")
    expected = store.generate_question(state, Event(), payload)
    path = tmp_path / "question-work/s/respaldo-q1/decision.json"
    initial = path.stat()
    if damage == "rewrite":
        path.write_text("{}")
    elif damage == "orphan":
        path.unlink()
    elif damage == "change":
        state["development_fallbacks"]["0"]["level"] = "A"
    elif damage == "symlink":
        path.rename(tmp_path / "copy")
        path.symlink_to(tmp_path / "copy")
    elif damage == "lease":
        (tmp_path / "owner.json").touch()
    event = Event()
    if damage == "cancel":
        event.set()
    if damage != "none":
        with pytest.raises(StageStopped):
            store.generate_question(state, event, payload)
        return
    # El proceso cayó después de publicar el comprobante y antes de guardar el turno.
    del state["development_fallbacks"]
    assert store.generate_question(state, event, payload) == expected
    assert path.stat().st_ino == initial.st_ino and path.stat().st_mtime_ns == initial.st_mtime_ns
    assert json.loads(path.read_bytes()) == json.loads(json.dumps(state["development_fallbacks"]["0"]))
    assert len(state["workers"]) == 1
