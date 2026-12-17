"""Contratos de las entregas del operador. No publican órdenes de host ni consultan la cuenta."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call
from uuid import uuid4

import pytest

from scripts import pgx_development_session as entry
from scripts import pgx_session_supply as flow
from src.tfg_phase0.factorial_observer import ObserverFailure
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest


@pytest.mark.parametrize("seconds", [600, 540, 3600])
def test_visual_preflight_ends_before_launch_margin(tmp_path, monkeypatch, seconds):
    from scripts import pgx_native_qwen as qwen

    start = datetime(2026, 12, 17, 10, 26, 9, tzinfo=timezone.utc)
    scope = {"profile": "vlm-batch", "timeout_seconds": 480}
    key = digest(scope)
    record = {"scope": scope, "approval": {"authority_sha256": "a" * 64,
              "expires_at": (start + timedelta(seconds=seconds)).isoformat()}}
    issued = {"dispatch": record}
    issued["sha256"] = digest(issued)
    reservation = {"reserved_at": start.isoformat(), "issued_sha256": issued["sha256"]}
    reservation["sha256"] = digest(reservation)
    files = {tmp_path / "settings.json": {"derived_operations": str(tmp_path),
             "derivation_authority_sha256": "a" * 64},
             tmp_path / (key + ".launch.json"): {"issued": issued, "reservation": reservation}}

    def read(path, uid, **kwargs):
        assert uid == 0
        return json.dumps(files[path]).encode()

    monkeypatch.setattr(qwen, "bounded_file", read)
    settings = tmp_path / "settings.json"
    deadline = qwen.visual_preflight_deadline(key, record, settings_path=settings)
    assert deadline == start + timedelta(seconds=min(600, seconds) - 480 - 15)
    reservation["reserved_at"] = (start + timedelta(seconds=30)).isoformat()
    with pytest.raises(Denied, match="PGX_DERIVATION_RESERVATION_DIVERGENT"):
        qwen.visual_preflight_deadline(key, record, settings_path=settings)


@pytest.mark.parametrize("event", ["stable", "always_blocked", "claim", "cancel", "different_error"])
def test_pgx_stability_reobserves_only_before_claim(tmp_path, event):
    from threading import Event
    from backend.atlas_api.dialogue_passive_window import StabilityVeto
    from scripts import pgx_native_qwen as qwen

    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json")
    key = "a" * 64
    plan = {"operation_sha256": key}
    permit = {"authorization": {"expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()},
              "approved_sha256": "b" * 64}
    cancel = Event()
    observed = []
    worker = SimpleNamespace(preflight=Mock(return_value="ok"))
    native = worker.preflight
    supervisor = SimpleNamespace(worker=worker, lease=lease, run=Mock(side_effect=lambda *a, **k: worker.preflight(plan)))

    def observe(check, *, cancelled, expires, save):
        observed.append(expires)
        if event == "different_error":
            raise ValueError("other")
        if event == "claim":
            (tmp_path / (key + ".claim.json")).touch()
        if event == "cancel":
            cancelled.set()
        if event == "stable" and len(observed) == 3:
            return check()
        save({"verdict": "blocked"})
        raise StabilityVeto("PSI", window_invalidated=len(observed) == 1, window_wait_elapsed=len(observed) > 1)

    port = SimpleNamespace(output=tmp_path / "output")
    adapter = SimpleNamespace(stability_monitor=SimpleNamespace(lease=lease, preflight=observe, track_operation=Mock()),
                              _operation=Mock(return_value=(supervisor, port, {}, plan, permit)), _result=Mock())
    if event == "stable":
        qwen.Adapter.run(adapter, key, {}, cancel)
        native.assert_called_once_with(plan)
        adapter._result.assert_called_once()
    else:
        exception, match = (ValueError, "^other$") if event == "different_error" else (Denied, "^PGX_STABILITY_VETO$")
        with pytest.raises(exception, match=match):
            qwen.Adapter.run(adapter, key, {}, cancel)
        native.assert_not_called()
        adapter._result.assert_not_called()
    supervisor.run.assert_called_once()
    assert len(observed) == (3 if event in ("stable", "always_blocked") else 1)
    assert all(t.isoformat() == permit["authorization"]["expires_at"] for t in observed)
    assert worker.preflight is native


def test_v05_draft_links_three_profiles_without_issuing(tmp_path):
    source = Path(__file__).parents[4] / "config/development_centre_trajectory_scope_v2.json"
    template = json.loads(source.read_bytes())
    original = deepcopy(template)
    fixed = {name:digest(name) for name in ("observer_manifest", "observer_budget", "closed_photo_pool",
             "photo_exclusion", "custody_receipt", "scene_seal", "namespace", "catalogue")}
    values = dict(issuer=digest("custodian"), mounts=digest("profiles"), release=digest("code"),
                  assets=dict(dq_runtime={"test":True}), work=tmp_path, fixed=fixed)
    sid = str(uuid4())
    doc = entry.draft(template, sid, **values)
    assert template == original
    assert doc["status"] == "DRAFT" and not doc["campaign_authorized"]
    assert doc["operation_types"]["panel"]["photos_min"] == 0
    assert doc["operation_types"]["panel"]["photos_max"] == 10
    assert doc["limits"]["retries"] == 0 and doc["limits"]["observer_calls"] == 3
    assert doc["fixed_inputs"]["operator_work"] == digest(str(tmp_path))
    for key in ("issuer", "mounts", "release"):
        new = entry.draft(template, sid, **{**values,key:digest("changed")})
        assert new["fixed_inputs"]["native_scope"] != doc["fixed_inputs"]["native_scope"]
    with pytest.raises(Denied):
        entry.draft(template, sid, **{**values, "fixed":{**fixed, "unregistered":"x"*64}})
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("reason,tries", [("OBSERVER_BUDGET_UNVERIFIED",2),
                                           ("OBSERVER_BUDGET_EXHAUSTED",1),
                                           ("OBSERVER_GENERATION_FAILED",1)])
def test_v05_quota_failure_never_submits_answers(monkeypatch, reason, tries):
    monkeypatch.setattr("time.sleep", lambda _:None)
    client = Mock()
    client._call.side_effect = ObserverFailure(reason)
    with pytest.raises(ObserverFailure, match=reason):
        entry.check_observer(client)
    assert client._call.call_args_list == [call({"action":"preflight"})]*tries
    client.respond.assert_not_called()


def panel_record():
    ranking = dict(gallery_id="Madrid", results=[dict(candidate_id=str(i),rank=i) for i in range(1,11)])
    sid = str(uuid4())
    payload = dict(gallery_id="Madrid", session_id=sid, round=0, ranking_sha256=digest(ranking),
                   candidates=ranking["results"], visual_profile="B_adaptive",minimum_images=0,
                   visual_token_budget=flow.BUDGET)
    rows = [dict(**row,visual_status="unavailable",image_ref=None,missing_reason="NO_ELIGIBLE_LOCAL_IMAGE",
                 association=None) for row in ranking["results"]]
    result = dict(images=[],profile="B_adaptive",ranking_sha256=digest(ranking),minimum_images=0,
                  candidates=rows,image_count=0,candidate_count=10)
    op = dict(session_id=sid,round=0,stage="panel",source="supervised",operation_id=str(uuid4()),
              input_sha256=digest(payload))
    terminal = dict(**op,result=result,released=True,status="SUCCEEDED")
    state = dict(id=sid, rankings=[dict(ranking=ranking)],panels=[dict(result,round=0)],
                 workers=[dict(operation=op,terminal=terminal,status="SUCCEEDED")])
    history = [dict(operation=dict(slot_id="ct2l-e0"),
                    terminal=dict(status=flow.ADMIT,output_sha256=digest(state["rankings"][0])))]
    return state, history, payload


def test_panel_requires_released_ranking_and_stage():
    state, history, payload = panel_record()
    assert flow.checked_panel(state,history,0) == (payload, state["workers"][0]["terminal"])
    with pytest.raises(flow.PendingEvidence):
        flow.checked_panel(dict(state,panels=[],status="panel"),history,0)
    state["workers"][0]["terminal"]["released"] = False
    with pytest.raises(Denied,match=flow.PANEL):
        flow.checked_panel(state,history,0)
    state["workers"][0]["terminal"]["released"] = True
    history[0]["terminal"]["output_sha256"] = digest("foreign")
    with pytest.raises(Denied,match=flow.PANEL):
        flow.checked_panel(state,history,0)


def test_outdoor_pixel_binding_is_idempotent_and_rejects_substitution(tmp_path):
    folder = tmp_path / "operations/panels" / digest("panel")
    folder.mkdir(parents=True,mode=0o700)
    media = folder / "I2.jpg"
    media.write_bytes(b"test")
    pin = sha256(media.read_bytes()).hexdigest()
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    source = digest("source")
    owner = dict(sessions=str(tmp_path/"sessions"),runner_uid=os.geteuid(),assets=dict(views={pin:source}))
    image = dict(rank=2,logical_path=media.name,source="mapillary",sha256=pin,source_sha256=source,size_bytes=4)
    panel = dict(media_directory=str(folder),images=[image])
    for _ in range(2):
        flow.panel_images(owner,panel,inbox,"panel-q1")
    assert (inbox/"panel-q1.I2.jpg").read_bytes() == b"test"
    for change in (dict(rank=1),dict(logical_path="../I2.jpg"),dict(source_sha256=digest("other")),dict(size_bytes=3)):
        with pytest.raises(Denied,match=flow.PANEL):
            flow.panel_images(owner,dict(panel,images=[{**image,**change}]),inbox,"panel-q1")
    media.write_bytes(b"fake")
    with pytest.raises(Denied,match=flow.PANEL):
        flow.panel_images(owner,panel,inbox,"panel-q1")
    assert len(list(inbox.iterdir())) == 1


def example_dialogue():
    def closed(slot, pin):
        return dict(operation=dict(slot_id=slot),terminal=dict(status=flow.ADMIT,output_sha256=pin))
    results = [dict(candidate_id=str(n),rank=n+1,score=0.1) for n in range(1671)]
    native = dict(ranking=results,ground_truth_used=False)
    ranking = dict(results=results,candidate_count=1671,gallery_id="Madrid",native_ranking=native)
    queries = [dict(text=f"text {n}",state_sha256=digest(n)) for n in range(4)]
    states = [dict(query=q,round=k,reserve=results[:50],ranking=ranking) for k,q in enumerate(queries)]
    turns = [dict(round=k,answer="No puedo confirmarlo.",question=f"¿Ves {k} bancos?",clarifications=[])
             for k in range(1,4)]
    history = []
    panels = []
    for k,item in enumerate(states):
        if k:
            panel = dict(images=[],round=k-1)
            panels.append(panel)
            history.append(closed(f"panel-q{k}",digest(dict(images=[]))))
            history.append(closed(f"observer-q{k}",digest(turns[k-1])))
        history.extend((closed(f"qwen-e{k}",queries[k]["state_sha256"]),closed(f"ct2l-e{k}",digest(item))))
    rows = [dict(row,ct2l_rank=row["rank"]) for row in results[:10]]
    final = dict(text="text 3",round=3,final=True,gallery_id="Madrid",results=rows)
    sid = str(uuid4())
    origin = dict(session_id=sid,ground_truth_used=False,dialogue_enabled=True,stop_code="MAX_ROUNDS",
                  catalog_size=1671,reserve_size=50,gallery_id="Madrid")
    source = dict(ground_truth_used=False,results=results)
    transfer = dict(original_description="calle",final_stage="E3",reviewed_text_blocks=3,
                    human_questions=[t["question"] for t in turns],human_answers=[t["answer"] for t in turns],
                    cartographic_description="text 3",reserve_top_n=[r["candidate_id"] for r in results[:50]],
                    original_ct2l_ranking=source,last_valid_ranking=source)
    handoff = dict(provenance=origin,refinement_result=transfer)
    state = dict(id=sid,status="completed",stop_code="MAX_ROUNDS",round=3,queries=queries,
                 rankings=states,reserve_size=50,turns=turns,panels=panels,final_ranking=final,
                 refinement=dict(visible_top10=[str(n) for n in range(10)]), refinement_handoff=handoff,
                 description="calle",text_state=3)
    state["interactive_modules"] = entry.DIALOGUE_MODULES["V05"]
    return state, history


def test_closure_requires_three_turns_and_four_whole_rankings():
    state, history = example_dialogue()
    turns, panels, final = state["turns"], state["panels"], state["final_ranking"]
    rows = final["results"]
    handoff = state["refinement_handoff"]
    transfer = handoff["refinement_result"]
    results = transfer["last_valid_ranking"]["results"]
    output = flow.completed_handoff(state,history)
    assert output["top10"] == rows and output["top50"] == results[:50]
    for change in (dict(dialogue_continuation={}),dict(round=2),dict(turns=turns[:2]),
                   dict(prefix_reuse={}),dict(panels=[dict(panels[0],images=[1]),*panels[1:]]),
                   dict(final_ranking=dict(final,results=[dict(rows[0],score=0.99),*rows[1:]])),
                   dict(final_ranking=dict(final,results=results[1:11])),dict(stop_code="EARLY")):
        with pytest.raises(Denied,match=flow.END):
            flow.completed_handoff({**state,**change},history)
    for change in (dict(human_answers=[]),dict(reviewed_text_blocks=1),dict(last_valid_ranking={}),
                   dict(original_ct2l_ranking={}),dict(reserve_top_n=[]),dict(final_stage="E0")):
        modified = dict(handoff,refinement_result={**transfer,**change})
        with pytest.raises(Denied,match=flow.END):
            flow.completed_handoff(dict(state,refinement_handoff=modified),history)
    turns[1]["answer"] = "Una respuesta distinta."
    with pytest.raises(Denied,match=flow.END):
        flow.completed_handoff(state,history)


def await_refinement(state, stage, *, osm=None):
    from backend.atlas_api.dialogue_workers import operation_for

    payload = {"handoff": state["refinement_handoff"]}
    if stage == "vlm":
        payload["osm"] = osm
    op = operation_for(state["id"], stage, state["round"], "supervised", payload)
    from src.tfg_phase0.pgx_native_session import visual_operation_id
    inputs = dict(handoff_sha256=digest(payload["handoff"]))
    if stage == "vlm":
        inputs.update(batch_sha256=digest(["batch",op["operation_id"]]),parent_operation_id=op["operation_id"],
                      operation_input_sha256=op["input_sha256"])
    key = op["operation_id"] if stage == "osm" else visual_operation_id(inputs["batch_sha256"])
    native = dict(input=inputs, input_sha256=digest(inputs), operation_id=key, mode="real",stage=f'E{state["round"]}',
                  session_id="dq-iterative-"+state["id"],component="qwen" if stage=="osm" else "qwen3_vl_final")
    if stage == "osm":
        native.update(f53_independent_runtime={},f53_static_cache={})
    plan = dict(operation_sha256=digest(native),image_id=None)
    scope = dict(contract="atlas-pgx-protected-dispatch-request/v1",
                 operation=dict(op, operation_id=key),
                 handoff_sha256=digest(payload["handoff"]),
                 native_binding=dict(operation_sha256=digest(native),plan_sha256=digest(plan)))
    state.update(status="awaiting_authorization",pending=dict(stage=stage),
                 workers=[*(state["workers"] if osm is not None else []),
                          dict(status="awaiting_authorization",operation=op,approval_scope=scope)])
    for key in ("final_ranking","refinement","stop_code"):
        state.pop(key,None)
    return dict(expected=native,plan=plan)


@pytest.mark.parametrize("variant,stage", [("V06","osm"), ("V07","vlm"), ("V08","osm")])
def test_reviewed_e3_handoff_is_bound_to_the_next_request(tmp_path,variant,stage):
    from scripts.prepare_pgx_text_scope import check_development_trajectory
    from scripts.pgx_publish_reserved_operation import native_scope
    from src.tfg_phase0.pgx_trajectory_scope import validate_budget

    state,history = example_dialogue()
    state["interactive_modules"] = entry.DIALOGUE_MODULES[variant]
    template = json.loads((Path(__file__).parents[4] / "config/development_centre_trajectory_scope_v2.json").read_bytes())
    fixed = {name:digest(name) for name in ("observer_manifest", "observer_budget", "closed_photo_pool",
             "photo_exclusion", "custody_receipt", "scene_seal", "namespace", "catalogue")}
    doc = entry.draft(template,state["id"],variant=variant,issuer=digest("issuer"),mounts=digest("mounts"),
                      release=digest("code"),assets=dict(dq_runtime={}), work=tmp_path,fixed=fixed)
    assert doc["status"] == "DRAFT" and doc["campaign_authorized"] is False
    assert validate_budget(doc)["observer"] == 3 and doc["limits"]["retries"] == 0
    assert native_scope(doc,digest("issuer"),digest("mounts"))["stages"] == ["qwen-text","ct2l-text","dq-question"]
    for index in range(4):
        check_development_trajectory(state, doc, index, "wrong branch")
    for other in ("V05","V06","V07","V08"):
        if other != variant:
            with pytest.raises(Denied):
                validate_budget(dict(doc,variant=other))
            with pytest.raises(Denied):
                check_development_trajectory(dict(state,interactive_modules=entry.DIALOGUE_MODULES[other]),doc,0,"swap")
    with pytest.raises(Denied,match=flow.END):
        flow.completed_handoff(state,history,variant)
    await_refinement(state,stage)
    result = flow.completed_handoff(state,history,variant)
    scope = state["workers"][-1]["approval_scope"]
    assert result["variant"] == variant and result["pending_refinement"] == stage
    assert result["request_sha256"] == digest(scope) and "top10" not in result
    assert result["top50"] == state["rankings"][-1]["reserve"] and result["turns_sha256"] == digest(state["turns"])
    for change in (dict(prefix_reuse={}),dict(final_ranking={"final":True}),dict(turns=state["turns"][:-1]),
                   dict(pending=dict(stage="text")),dict(interactive_modules=entry.DIALOGUE_MODULES["V05"])):
        with pytest.raises(Denied,match=flow.END):
            flow.completed_handoff(dict(state,**change),history,variant)
    for change in (dict(round=0),dict(session_id=str(uuid4())),dict(input_sha256=digest("swap")),
                   dict(stage="vlm" if stage=="osm" else "osm")):
        with pytest.raises(Denied,match=flow.END):
            changed = dict(scope,operation=dict(scope["operation"],**change))
            flow.completed_handoff(dict(state,workers=[dict(state["workers"][0],approval_scope=changed)]),history,variant)


@pytest.mark.parametrize("number", range(1,9))
def test_development_channels_check_every_needed_profile_before_admission(number):
    variant = f"V{number:02d}"
    osm,vlm = (number-1) & 1, (number-1) & 2
    profiles = (["f53-extraction"] if osm else []) + (["vlm-batch"] if vlm else [])
    channels = dict(refinement_profiles=profiles,refinement_packets="/packets")
    entry.require_refiners(channels,variant)
    for profile in profiles:
        with pytest.raises(Denied,match="NOT_QUALIFIED"):
            entry.require_refiners(dict(channels,refinement_profiles=list(set(profiles)-{profile})),variant)
    if vlm:
        with pytest.raises(Denied,match="NOT_QUALIFIED"):
            entry.require_refiners(dict(channels,refinement_packets="relative"),variant)


def test_literal_profile_covers_the_two_regions_before_omitting_the_model_port(monkeypatch):
    assets = Mock(return_value={"inventory":"checked"})
    monkeypatch.setattr(entry,"literal_osm_assets",assets)
    profile = object()
    for variant in ("V02","V06"):
        entry.require_refiners({},variant,literal_profile=profile)
        with pytest.raises(Denied,match="NOT_QUALIFIED"):
            entry.require_refiners({},variant)
    assert assets.call_args_list == [call(profile),call(profile)]
    assets.side_effect = ValueError("Huella de una región divergente")
    with pytest.raises(ValueError,match="Huella"):
        entry.require_refiners(dict(refinement_profiles=["f53-extraction"]),"V02",literal_profile=profile)


def test_lot_uses_only_bound_metadata_and_a_protected_port(tmp_path,monkeypatch):
    from backend.atlas_api import dialogue_refinement_native as native
    from scripts import qwen_vl_gb10_supervised as cuda

    pin = "520b2e05079402e9468a8701d03d1154d14b2599593afb6effa7fb60c1bff070"
    index = tmp_path / "model.safetensors.index.json"
    index.write_text("{}")
    monkeypatch.setattr(entry,"file_sha",lambda path: pin if path == index else pytest.fail("peso no autorizado"))
    assets = {"python":digest("interpreter")}
    installed = Mock(return_value=assets)
    monkeypatch.setattr(cuda,"independent_helper",lambda:SimpleNamespace(installed_assets=installed))
    rt = dict(python="/mock/bin/python",artifact_lock="/mock/lock",decoder_seal="/mock/seal",
              decoder_seal_sha256=digest("seal"))
    binding = dict(checkpoint=str(tmp_path),runtime=rt,max_views=4,index_sha256=pin,assets_sha256=digest(assets))
    channels = dict(refinement_profiles=["vlm-batch"],refinement_packets=str(tmp_path))
    for variant in ("V03","V07"):
        with pytest.raises(Denied,match="NOT_QUALIFIED"):
            entry.require_refiners(channels,variant,literal_profile=object())
        entry.require_refiners(dict(channels,vlm_assets=binding),variant,literal_profile=object())
    assert installed.call_args_list == [call(rt),call(rt)]
    for patch in (dict(runtime=dict(rt,python="relative")),dict(checkpoint="relative"),
                  dict(index_sha256=digest("another")),dict(max_views=True),dict(max_views=0),dict(max_views=5),
                  dict(assets_sha256=digest("unrecognized")),dict(extra=True)):
        with pytest.raises(Denied,match="NOT_QUALIFIED"):
            entry.verified_visual_assets(dict(binding,**patch))
    port = SimpleNamespace(refinement_profiles=["vlm-batch"],refinement_packets=tmp_path,refinement=Mock())
    workers = SimpleNamespace(root=tmp_path,ports={},protected_dispatch=True,lease=None,approval=None,
                              acquisition=SimpleNamespace(client=None),protected_refinement_dispatch=port.refinement)
    factory = Mock(return_value=SimpleNamespace(cuda_visual_batch=Mock()))
    monkeypatch.setattr(native,"NativeRefinement",factory)
    entry.attach_visual_batch(workers,object(),port,binding)
    refiner = workers.ports["vlm"].__self__
    assert not refiner.allow_network and refiner.joint_visual_worker and refiner.max_visual_views == 4
    options = factory.call_args.kwargs
    assert options["strict_worker_status"] and options["visual_explicit_cuda_close"]
    assert options["visual_profile"] == "gb10_ats_joint" and options["visual_checkpoint"] == tmp_path
    assert options["visual_independent_runtime"] == rt
    for patch in (dict(protected_dispatch=False),dict(lease=object()),dict(approval=object()),
                  dict(acquisition=SimpleNamespace(client=object())),dict(protected_refinement_dispatch=Mock())):
        with pytest.raises(Denied,match="NOT_QUALIFIED"):
            entry.attach_visual_batch(SimpleNamespace(**{**vars(workers),**patch}),object(),port,binding)
    assert factory.call_count == 1 and not port.refinement.mock_calls


def test_literal_port_binds_the_input_before_running_geometry(tmp_path,monkeypatch):
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from backend.atlas_api.dialogue_workers import operation_for
    from threading import Event

    workers = SimpleNamespace(root=tmp_path,ports={},protected_dispatch=True,lease=None,approval=None,
                              acquisition=SimpleNamespace(client=None))
    run = Mock()
    monkeypatch.setattr(ExpansionRefinement,"run",run)
    entry.attach_literal_osm(workers,object())
    payload = dict(handoff=dict(provenance=dict(refinement_text_policy=flow.LITERAL_POLICY)))
    op = operation_for(str(uuid4()), "osm",0,"supervised",payload)
    workers.ports["osm"](op,payload,Event())
    for change in (dict(input_sha256=digest("wrong")),dict(stage="vlm"),dict(source="simulation")):
        with pytest.raises(Denied):
            workers.ports["osm"](dict(op,**change),payload,Event())
    payload["handoff"]["provenance"].clear()
    with pytest.raises(Denied):
        workers.ports["osm"](dict(op,input_sha256=digest(payload)),payload,Event())
    assert run.call_count == 1


def simulated_batch(folder, batch):
    """Una vista de prueba con un veredicto favorable sobre el segundo candidato."""
    from backend.atlas_api.dialogue_refinement_native import NativeRefinement
    from src.tfg_phase0.pgx_native_session import visual_operation_id

    for name in ("bindings", "out", "proof"):
        (folder/name).mkdir(mode=0o700)

    def simulate(parent, views, claims, directory, cancelled, *, handoff_sha256):
        (cid, photo), = views.items()
        fixture, _ = NativeRefinement.visual_fixture(cid, photo, claims)
        key, grant = digest("dispatch"), digest("visual")
        seal = digest([parent["operation_id"], "gb10_ats_joint", [fixture["fixture_id"]]])
        inputs = dict(parent_operation_id=parent["operation_id"], profile="gb10_ats_joint", batch_sha256=seal,
                      operation_input_sha256=parent["input_sha256"], views=["00"], explicit_cuda_close=True,
                      handoff_sha256=handoff_sha256)
        op = dict(parent, operation_id=visual_operation_id(seal))
        expected = dict(input=inputs, ground_truth_used=False, operation_id=op["operation_id"])
        plan = dict(operation_sha256=digest(expected), image_id=None)
        binding = dict(operation_sha256=digest(expected), plan_sha256=digest(plan))
        batch.update(pending=dict(expected=expected, plan=plan),scope=dict(
            contract="atlas-pgx-protected-dispatch-request/v1", operation=op, handoff_sha256=handoff_sha256,
            native_binding=binding))
        flow.put(folder/"bindings"/(op["operation_id"]+".json"), flow.signed(dict(
            operation=op, authority_sha256=grant, operation_sha256=key, native_binding=binding)))
        replies = {cid:dict(record=dict(quality_decision="ACCEPT"), records=[
            dict(claim_id=claim["claim_id"], status="valid", verdict="supported") for claim in claims])}
        file = folder/"out"/(key+".json")
        flow.put(file, dict(views=replies, resources={}, session_id=parent["session_id"], operation_sha256=key,
                           native_terminal_sha256=digest("done"), release_sha256=digest("release")))
        proof = flow.signed(dict(operation_sha256=key, status="SUCCEEDED", reservation_sha256=digest("reserved"),
                                 terminal_sha256=digest("done"), release_sha256=digest("release"),
                                 output_sha256=sha256(file.read_bytes()).hexdigest()))
        flow.put(folder/"proof"/(key+".terminal.json"), proof)
        return replies, dict(operation_sha256=digest(expected), status="SUCCEEDED", terminal_sha256=digest("done"),
                             release_sha256=digest("release"), protected_dispatch=True, supervisor_terminal=proof,
                             pgx_authority_sha256=grant)
    return simulate


def delivery_records():
    from importlib import import_module
    package = "fases.04_integracion_ia.Infraestructura."
    install = import_module(package + "instalar_supervisor_operativo")
    reader = SimpleNamespace(require=install.require, digest=install.digest,
                             read_root_json=lambda p: json.loads(p.read_bytes()))
    return import_module(package + "sesion_exterior_pgx"), reader


@pytest.mark.parametrize("variant,coverage", [
    ("V02", None), ("V03", None), ("V04", None), ("V06", None), ("V07", None), ("V08", None),
    ("V03", "missing"), ("V03", "released"), ("V07", "released"), ("V08", "released"),
])
def test_local_literal_osm_end_to_end_before_visual_dispatch(tmp_path, variant, coverage, monkeypatch):
    """Prueba opcional de geometría con XML público, orden sintético y cero inferencias."""
    from threading import Event, RLock
    from backend.atlas_api.dialogue_catalogs import ExpansionSessions
    from backend.atlas_api.dialogue_workers import operation_for, SequentialWorkers
    from src.tfg_phase0.expansion_profile import ExpansionProfile, MADRID_PROFILE_SHA256, OSM_PHASE

    if not (entry.ROOT / OSM_PHASE).is_dir():
        pytest.skip("Cartografía local de octubre sin materializar")
    profile = ExpansionProfile(entry.ROOT,entry.ROOT/"fases/03_catalogo/perfil-madrid-20261014.json",
                               MADRID_PROFILE_SHA256)
    assets = entry.literal_osm_assets(profile)
    from importlib import import_module
    session = import_module("fases.04_integracion_ia.Infraestructura.sesion_exterior_pgx")
    assert digest(assets) == session.LITERAL_MADRID
    ids = sorted(profile.ids,key=digest)
    assert len({profile.candidate_regions[k] for k in ids[:50]}) == 2
    rows = [dict(candidate_id=k,rank=i+1,cosine_similarity=0.6-0.00015*i) for i,k in enumerate(ids)]
    dialogue = variant in entry.DIALOGUE_MODULES
    state,history = example_dialogue() if dialogue else example_control(variant,None)
    if dialogue:
        state["interactive_modules"] = entry.DIALOGUE_MODULES[variant]
    state.pop("refinement")
    state.pop("final_ranking")
    text = "Estoy aquí." if variant in ("V03","V07") else "Estoy dentro de un parque."
    if coverage:
        from shapely.geometry import shape

        text = ("Estoy dentro de un parque. " if state["interactive_modules"]["osm"] else "") + "Veo una fuente ornamental."
        for row in rows[:50]:
            point = shape(profile.cells[row["candidate_id"]]).representative_point()
            row.update(latitude=point.y, longitude=point.x)
    state.update(workers=[],description=text,refinement_text_policy=flow.LITERAL_POLICY)
    sealed = {row["operation"]["slot_id"]:row["terminal"] for row in history}
    for index, latest in enumerate(state["rankings"]):
        latest["reserve"] = rows[:50]
        latest["ranking"].update(results=rows,native_ranking=dict(ranking=rows,ground_truth_used=False))
        sealed[f"ct2l-e{index}"]["output_sha256"] = digest(latest)
    transcript = ["[DESCRIPCIÓN ORIGINAL]", text]
    for index, turn in enumerate(state["turns"],1):
        turn.update(question="¿Dónde te encuentras?",answer="Estoy aquí.")
        transcript.extend([f"[TURNO {index} — PREGUNTA]",turn["question"],
                           f"[TURNO {index} — RESPUESTA LITERAL]",turn["answer"]])
        sealed[f"observer-q{index}"]["output_sha256"] = digest(turn)
    handoff = state["refinement_handoff"]
    handoff["provenance"].update(catalog_identity=profile.area["catalog_identity"],refinement_text_policy=flow.LITERAL_POLICY)
    ranking = dict(results=rows,ground_truth_used=False)
    handoff["refinement_result"].update(original_description=text,accumulated_description="\n".join(transcript),
        human_questions=[t["question"] for t in state["turns"]],human_answers=[t["answer"] for t in state["turns"]],
        contract_version="refinement_result/v1",last_valid_ranking=ranking,original_ct2l_ranking=ranking,
        reserve_top_n=ids[:50])
    workers = SequentialWorkers("supervised",{},None)
    workers.root, workers.protected_dispatch = tmp_path,True
    workers.lease = workers.approval = None
    workers.acquisition = SimpleNamespace(client=None)
    batch = {}
    if coverage:
        from src.tfg_phase0.interactive_mapillary import InteractiveMapillary
        from src.tfg_phase0.interactive_photo_cache import InteractivePhotoCache
        from src.tfg_phase0.private_photo_exclusion import CONTRACT, PhotoExclusion

        policy = dict(contract=CONTRACT, asset_ids=[], sequence_ids=[], source_urls=[], sha256=[], fingerprints=[])
        exclusion = tmp_path / "exclusion.json"
        exclusion.write_text(json.dumps(policy))

        def pool(state, runner, profile, directory):
            cache = InteractivePhotoCache(directory / "empty")
            exclusions = PhotoExclusion.load(exclusion, digest(policy))
            acquisition = InteractiveMapillary(None, cache, {}, profile.cells, exclusions=exclusions)
            if coverage == "released":
                acquire = acquisition.acquire

                def select(items, **kwargs):
                    _, report = acquire(items, **kwargs)
                    cid = items[1]["candidate_id"]
                    report["candidates"][1].update(available=True, availability_reason="available")
                    dummy = directory / "synthetic.bin"
                    dummy.write_bytes(b"synthetic fixture")
                    meta = dict(image_id="1", sequence_id="A", latitude=items[1]["lat"],
                                longitude=items[1]["lon"], camera_type="perspective")
                    return {cid:dict(candidate_id=cid, classification="camera_inside_candidate",
                                     provenance=meta, global_record_id="1", path=str(dummy),
                                     rank=2, surface_distance_m=0)}, report

                acquisition.acquire = select
            return acquisition, 1

        workers.acquisition, _ = pool(state, None, profile, tmp_path)
        monkeypatch.setattr(flow, "visual_pool", pool)
    if state["interactive_modules"]["osm"]:
        entry.attach_literal_osm(workers,profile)
    if state["interactive_modules"]["vlm"]:
        from backend.atlas_api.dialogue_refinement import ExpansionRefinement
        inference = SimpleNamespace(cuda_visual_batch=Mock(side_effect=AssertionError("Lote inesperado")))
        if coverage == "released":
            inference.cuda_visual_batch = Mock(side_effect=simulated_batch(tmp_path, batch))
        refiner = ExpansionRefinement(profile,tmp_path,inference,workers.acquisition,allow_network=False)
        workers.ports["vlm"] = refiner.run

    def invoke(session,event,stage,payload):
        op = operation_for(session["id"],stage,session["round"],"supervised",payload)
        terminal = workers.execute(op,payload,event)
        session["workers"].append(dict(operation=op,status=terminal["status"],terminal=terminal))
        return workers.validate(op,terminal)

    store = SimpleNamespace(refinement_handoff=handoff,execute=invoke,lock=RLock(),spatial_consensus=lambda row:None,
                            transition=lambda data,status,stop:data.update(status=status,stop_code=stop))
    store.build_final_ranking = lambda stage,items:ExpansionSessions.build_final_ranking(store,stage,items)
    ExpansionSessions.finish_ranking(store,state,Event(),state["stop_code"])
    check = flow.completed_handoff if dialogue else flow.control_handoff
    if coverage == "released":
        state["workers"][-1]["approval_scope"] = batch["scope"]
    snapshot = json.loads(json.dumps(state))
    result = check(snapshot, history, variant, runner={} if coverage else None)
    if state["interactive_modules"]["osm"]:
        assert result["osm_assets_sha256"] == digest(assets) and result["osm_model_calls"] == 0
        assert result["osm_output_sha256"] == digest(state["refinement"]["osm"])
        assert result["osm_order"] != ids[:50] and set(result["osm_order"]) == set(ids[:50])
    if coverage == "released":
        assert result["pending_refinement"] == "vlm" and "top10" not in result
        path = tmp_path / "bindings"
        supervisor = dict(outbox=str(tmp_path/"out"), state=str(tmp_path/"proof"), supervisor_uid=os.geteuid())

        def finish():
            return flow.released_visual(snapshot, result, batch["pending"], runner={}, supervisor=supervisor,
                                        bindings=path, authority=digest("text"))

        final = finish()
        assert final == finish() and final["vlm_batches"] == final["vlm_views"] == 1
        assert final["top10"] == snapshot["final_ranking"]["results"]
        previous = result.get("osm_order", ids[:50])
        assert final["top10"][0]["candidate_id"] == previous[1]
        assert final["top10"][0]["ct2l_rank"] == 1 + ids.index(previous[1])
        if dialogue:
            assert final["turns_sha256"] == digest(state["turns"]) and len(state["turns"]) == 3
        # Conservar los contadores de la pasada inicial y tomar la parada del último proceso.
        session, reader = delivery_records()
        (tmp_path/"state").mkdir()
        fixed = dict(refinement_modules=digest(state["interactive_modules"])) if dialogue else {}
        flow.put(tmp_path/"scope.json", dict(variant=variant, session_id=state["id"], fixed_inputs=fixed))
        flow.put(tmp_path/"state/top10.json", final)
        flow.put(tmp_path/"state/refinement.proposal.json", {})
        counts = dict(rankings=len(state["rankings"]), panels=len(state["panels"]), turns=len(state["turns"]),
                      receipts=[dict(sha256=digest(t)) for t in state["turns"]])
        actors = dict(issuer=0, runner=0, operator=0)
        primary = dict(closed=["handoff"], reservations=[], actors=actors, runner_metrics=counts)
        visual = dict(closed=["vlm-e3" if dialogue else "vlm-e0"], reservations=[], actors=dict(actors, ranking=0),
                      runner_metrics=dict(counts,stop_code=state["stop_code"]))
        def verify(record):
            return session.verify_delivery(reader, tmp_path, variant, primary, record)
        assert verify(visual)["runner_metrics"]["stop_code"] == ("MAX_ROUNDS" if dialogue else "DIALOGUE_DISABLED")
        for invalid in (None, dict(visual, reservations=visual["closed"]), dict(visual, closed=["vlm-e1"]),
                        dict(visual, runner_metrics=dict(counts,receipts=[{"sha256":digest("changed")}]))):
            with pytest.raises(ValueError):
                verify(invalid)
        inference.cuda_visual_batch.assert_called_once()
        (tmp_path/"out"/(digest("dispatch")+".json")).write_bytes(b"{}")
        with pytest.raises(Denied):
            finish()
        return
    if state["interactive_modules"]["vlm"]:
        inference.cuda_visual_batch.assert_not_called()
        reason = "no_quality_admitted_view" if coverage else "no_admitted_visual_claim"
        assert result["vlm_fallback"] == reason and result["vlm_model_calls"] == 0
        assert result["vlm_output_sha256"] == digest(state["refinement"]["vlm"])
        if coverage:
            with pytest.raises(Denied):
                check(snapshot, history, variant)
            for record in (snapshot["workers"][-1]["terminal"]["result"], snapshot["refinement"]["vlm"]):
                record["evidence"]["photography"]["downloads"] = 1
            with pytest.raises(Denied):
                check(snapshot, history, variant, runner={})
    assert [row["candidate_id"] for row in result["top10"]] == result.get("osm_order",ids[:50])[:10]


def text_scope(variant):
    template = json.loads((Path(__file__).parents[4] / "config/development_centre_trajectory_scope_v2.json").read_bytes())
    return entry.draft_control(template, str(uuid4()), variant=variant, issuer=digest("issuer"),
            mounts=digest("mounts"), release=digest("release"), assets={"qwen":{}, "ct2l":{}},
            fixed={name:digest(name) for name in ("custody_receipt","scene_seal","namespace","catalogue")})


@pytest.mark.parametrize("variant", ["V01","V02","V03","V04"])
def test_e0_scope_rejects_dialogue_reuse_and_swapped_refiners(variant):
    from scripts.pgx_publish_reserved_operation import native_scope
    from scripts.prepare_pgx_text_scope import check_development_trajectory
    from src.tfg_phase0.pgx_trajectory_scope import validate_budget

    doc = text_scope(variant)
    assert validate_budget(doc) == dict(qwen=1, ct2l=1, handoff=1)
    assert doc["limits"]["observer_calls"] == 0 and not doc["campaign_authorized"]
    scope = native_scope(doc,digest("issuer"),digest("mounts"))
    assert scope["stages"] == ["qwen-text","ct2l-text"] and scope["maximum_launches"] == 1
    assert digest(scope) == doc["fixed_inputs"]["native_scope"]
    for field in ("limits", "operation_types", "stage_order", "fixed_inputs", "variant"):
        changed = deepcopy(doc)
        if field == "limits":
            changed[field]["observer_calls"] = 1
        elif field == "stage_order":
            changed[field][1]["requires"] = []
        elif field == "operation_types":
            changed[field]["ct2l"]["reserve"] = 10
        elif field == "fixed_inputs":
            changed[field]["observer_budget"] = digest("observer")
        else:
            changed[field] = "V05"
        with pytest.raises(Denied):
            validate_budget(changed)
    modules = entry.CONTROL_MODULES[variant]
    check = dict(interactive_modules=modules, turns=[], panels=[])
    check_development_trajectory(check,doc,0,"divergence")
    for difference in (dict(prefix_reuse={}),dict(turns=[{}]),dict(panels=[{}]),
                       dict(interactive_modules=dict(modules,osm=not modules["osm"])),
                       dict(interactive_modules=dict(modules,vlm=not modules["vlm"])),
                       dict(interactive_modules=dict(modules,dialogue=True))):
        with pytest.raises(Denied):
            check_development_trajectory({**check,**difference},doc,0,"divergence")
    with pytest.raises(Denied):
        check_development_trajectory(check,doc,1,"divergence")


def test_e0_control_stops_before_loading_or_reading_responses():
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter

    store = Mock()
    args = dict(campaign_sha=digest("campaign"), text_control=True)
    for extra in (dict(responses=Path("answers")),dict(observer=Mock()),dict(reuse_prefixes=True)):
        with pytest.raises(ValueError):
            FactorialSessionAdapter(store,Mock(),**args,**extra)
    adapter = FactorialSessionAdapter(store,Mock(),**args)
    with pytest.raises(ValueError,match="sin diálogo"):
        adapter.execute({"modules":dict(qwen=True,ct2l=True,dialogue=True)},"texto")
    assert not store.mock_calls


@pytest.mark.parametrize("variant,stage", [("V06","osm"),("V07","vlm"),("V08","osm")])
def test_reviewed_adapter_reopens_without_starting_refinement(variant,stage):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter, session_id_for

    modules = entry.DIALOGUE_MODULES[variant]
    row = dict(location_id="fixture",variant=next(k for k,v in entry.runtime.VARIANT_LABELS.items() if v==variant),
               description_sha256=sha256("Estoy junto a una plaza.".encode()).hexdigest(),
               modules=dict(qwen=True,ct2l=True,**modules))
    campaign = digest("development")
    sid = session_id_for(campaign,row)
    observer = Mock()
    store = Mock()
    store.load.return_value = dict(id=sid,status="awaiting_authorization",pending=dict(stage=stage))
    options = dict(campaign_sha=campaign,observer=observer,answer_receipts=Path("answers"),window=Mock(),
                   wait_for_permissions=True,stop_before_refinement=True)
    with pytest.raises(ValueError,match="traspaso E3"):
        FactorialSessionAdapter(store,Mock(),**options)
    adapter = FactorialSessionAdapter(store,Mock(),observer_binding=Mock(),**options)
    adapter._check_session = Mock()
    for _ in range(2):
        with pytest.raises(entry.CampaignPaused) as waiting:
            adapter.resume(row,"Estoy junto a una plaza.")
        assert waiting.value.detail == dict(session_id=sid,status="awaiting_authorization",stage=stage)
    store.start.assert_not_called()
    store.resume_waiting.assert_not_called()
    assert not observer.mock_calls


def example_control(variant, stage):
    sid = str(uuid4())
    items = [dict(candidate_id=str(i),rank=i+1) for i in range(1671)]
    ids = [row["candidate_id"] for row in items[:50]]
    text = {"events":[]}
    query = dict(text="street",state_sha256=digest(text))
    ranking = dict(round=0,query=query,reserve=items[:50],ranking=dict(candidate_count=1671,
        native_ranking=dict(ranking=items,ground_truth_used=False),gallery_id="Madrid",results=items))
    history = [dict(operation=dict(slot_id=slot),terminal=dict(status=flow.ADMIT,output_sha256=digest(obj)))
               for slot,obj in (("qwen-e0",text),("ct2l-e0",ranking))]
    handoff = dict(provenance=dict(session_id=sid,ground_truth_used=False,dialogue_enabled=False,stop_code="DIALOGUE_DISABLED",
                                   catalog_size=1671,reserve_size=50,gallery_id="Madrid"),
                   refinement_result=dict(original_description="calle",cartographic_description="street",final_stage="E0",
                         human_answers=[],human_questions=[],reserve_top_n=ids,reviewed_text_blocks=text,
                         original_ct2l_ranking=dict(results=items,ground_truth_used=False),
                         last_valid_ranking=dict(results=items,ground_truth_used=False)))
    state = dict(id=sid,description="calle",turns=[],panels=[],round=0,queries=[query],rankings=[ranking],
                 interactive_modules=entry.CONTROL_MODULES[variant],text_state=text,reserve_size=50,
                 refinement_handoff=handoff)
    if stage is None:
        final = dict(text=query["text"],round=0,final=True,gallery_id="Madrid",
                     results=[dict(row,ct2l_rank=row["rank"]) for row in items[:10]])
        state.update(status="completed",stop_code="DIALOGUE_DISABLED",final_ranking=final,refinement=dict(visible_top10=ids[:10]))
    else:
        await_refinement(state, stage)
    return state, history


@pytest.mark.parametrize("variant,stage", [("V01",None),("V02","osm"),("V03","vlm"),("V04","osm")])
def test_e0_handoff_distinguishes_final_ranking_from_pending_refinement(variant,stage):
    state,history = example_control(variant,stage)
    result = flow.control_handoff(state,history,variant)
    if stage is None:
        assert result["top10"] == state["final_ranking"]["results"] and "pending_refinement" not in result
        state["final_ranking"]["results"].reverse()
    else:
        assert result["pending_refinement"] == stage and "top10" not in result
        state["workers"][-1]["approval_scope"]["handoff_sha256"] = digest("substitution")
    assert result["top50"] == state["rankings"][0]["reserve"]
    with pytest.raises(Denied,match=flow.END):
        flow.control_handoff(state,history,variant)


def literal_example(data, monkeypatch):
    from backend.atlas_api.dialogue_workers import operation_for

    handoff = data["refinement_handoff"]
    data["refinement_text_policy"] = handoff["provenance"]["refinement_text_policy"] = flow.LITERAL_POLICY
    op = operation_for(data["id"], "osm", data["round"], "supervised", dict(handoff=handoff))
    reserve = data["rankings"][-1]["reserve"]
    order = [row["candidate_id"] for row in reversed(reserve)]
    scores = {cid:dict(osm_score=1/(i+1)) for i,cid in enumerate(order)}
    result = dict(candidate_order=order, scores=scores, fallback=None, evidence=dict(source_policy=flow.LITERAL_POLICY))
    terminal = dict(op, status="SUCCEEDED", released=True, result=deepcopy(result), telemetry=dict(f53_model_calls=0))
    data["workers"] = [dict(operation=op, status="SUCCEEDED",terminal=terminal)]
    monkeypatch.setattr(flow, "replay_literal_osm", lambda state, operation: (result, digest("assets")))
    if data["interactive_modules"]["vlm"]:
        return await_refinement(data, "vlm", osm=result)
    data["final_ranking"]["results"] = [
        dict(row,rank=i,ct2l_rank=row["rank"],osm_score=scores[row["candidate_id"]]["osm_score"])
        for i,row in enumerate(list(reversed(reserve))[:10],1)]
    data["refinement"].update(modules=data["interactive_modules"], osm=deepcopy(result), vlm=None,
                              visible_top10=order[:10], final_order=order)


@pytest.mark.parametrize("variant", ["V02","V04","V06","V08"])
def test_literal_transfer_denies_substitution_and_inference(monkeypatch,variant):
    dialogue = variant in entry.DIALOGUE_MODULES
    state,history = example_dialogue() if dialogue else example_control(variant,None)
    check = flow.completed_handoff if dialogue else flow.control_handoff
    state["interactive_modules"] = (entry.DIALOGUE_MODULES if dialogue else entry.CONTROL_MODULES)[variant]
    literal_example(state,monkeypatch)
    expected = check(state,history,variant)
    assert expected["osm_model_calls"] == 0 and expected["osm_assets_sha256"] == digest("assets")
    assert len(expected["osm_order"]) == 50 and expected["osm_order"][0] == expected["top50"][-1]["candidate_id"]
    for change in ("release","call","bool","authority","rank","score","operation","duplicate","destination"):
        altered = deepcopy(state)
        worker = altered["workers"][0]
        terminal = worker["terminal"]
        if change == "release":
            terminal["released"] = False
        elif change in ("call","bool"):
            terminal["telemetry"]["f53_model_calls"] = 1 if change=="call" else False
        elif change == "authority":
            terminal["telemetry"]["pgx_authority_sha256"] = digest("unsigned")
        elif change == "rank":
            terminal["result"]["candidate_order"].reverse()
        elif change == "score":
            terminal["result"]["scores"][expected["osm_order"][0]]["osm_score"] = 4
        elif change == "operation":
            worker["operation"]["input_sha256"] = terminal["input_sha256"] = digest("different")
        elif change == "duplicate":
            altered["workers"].insert(0,deepcopy(worker))
        elif "pending_refinement" in expected:
            assert expected["pending_refinement"] == "vlm"
            row = altered["workers"][-1]
            wrong = digest(dict(handoff=altered["refinement_handoff"],osm=None))
            row["operation"]["input_sha256"] = row["approval_scope"]["operation"]["input_sha256"] = wrong
        else:
            assert len(expected["top10"]) == 10
            altered["final_ranking"]["results"][0]["ct2l_rank"] = -1
        with pytest.raises(Denied,match=flow.END):
            check(altered,history,variant)


def visual_without_claim(data, monkeypatch):
    from backend.atlas_api.dialogue_workers import operation_for

    modules = data["interactive_modules"]
    handoff = data["refinement_handoff"]
    data["refinement_text_policy"] = handoff["provenance"]["refinement_text_policy"] = flow.LITERAL_POLICY
    rows = {r["candidate_id"]:r for r in data["rankings"][-1]["reserve"]}
    data["workers"] = []
    osm = None
    if modules["osm"]:
        literal_example(data,monkeypatch)
        data["workers"].pop()
        data.pop("pending")
        osm = data["workers"][0]["terminal"]["result"]
    op = operation_for(data["id"], "vlm", data["round"], "supervised", dict(handoff=handoff,osm=osm))
    order = list(rows) if osm is None else list(osm["candidate_order"])
    expected = dict(candidate_order=order, scores={k:dict(visual_score=0) for k in order},
                    fallback="no_admitted_visual_claim", evidence=dict(physical_results={},photography={},quality={},
                    plan=dict(claims=[],physical=dict(tasks=[]))))
    result = deepcopy(expected)
    terminal = dict(op, status="SUCCEEDED", released=True, result=result, telemetry=dict(visual_workers=[]))
    data["workers"].append(dict(status="SUCCEEDED",operation=op,terminal=terminal))
    data["refinement"] = dict(modules=modules,osm=osm,vlm=result,execution_states=dict(vlm="fallback"),
                              final_order=order,visible_top10=order[:10])
    top = [dict(rows[cid],rank=i,ct2l_rank=rows[cid]["rank"],visual_score=0) for i,cid in enumerate(order[:10],1)]
    if osm:
        for row in top:
            row["osm_score"] = osm["scores"][row["candidate_id"]]["osm_score"]
    latest = data["rankings"][-1]
    data.update(status="completed",stop_code=handoff["provenance"]["stop_code"],
                final_ranking=dict(text=latest["query"]["text"],round=data["round"],final=True,
                                   gallery_id=latest["ranking"]["gallery_id"],results=top))
    monkeypatch.setattr(flow, "replay_visual", lambda state, operation, payload: deepcopy(expected))


@pytest.mark.parametrize("variant", ["V03","V04","V07","V08"])
def test_visual_omission_requires_an_empty_plan_and_exact_previous_order(monkeypatch,variant):
    dialogue = variant in entry.DIALOGUE_MODULES
    state,history = example_dialogue() if dialogue else example_control(variant,None)
    check = flow.completed_handoff if dialogue else flow.control_handoff
    state["interactive_modules"] = (entry.DIALOGUE_MODULES if dialogue else entry.CONTROL_MODULES)[variant]
    visual_without_claim(state,monkeypatch)
    expected = check(state,history,variant)
    assert expected["vlm_model_calls"] == 0 and expected["vlm_fallback"] == "no_admitted_visual_claim"
    order = expected.get("osm_order", [row["candidate_id"] for row in expected["top50"]])
    assert [row["candidate_id"] for row in expected["top10"]] == order[:10] and "pending_refinement" not in expected
    for change in ("release","call","approval","receipt","view","claim","quality","technical","score",
                   "order","prior","rank","duplicate","operation","pending","task"):
        altered = deepcopy(state)
        worker = altered["workers"][-1]
        terminal = worker["terminal"]
        result = terminal["result"]
        evidence = result["evidence"]
        if change == "release":
            terminal["released"] = False
        elif change == "call":
            terminal["telemetry"]["visual_workers"].append(dict(status="SUCCEEDED"))
        elif change == "approval":
            worker["approval_scope"] = {}
        elif change == "receipt":
            terminal["telemetry"]["supervisor_terminal"] = {}
        elif change == "view":
            evidence["photography"]["candidates"] = [dict(availability_reason="acquisition_error")]
        elif change == "claim":
            evidence["plan"]["claims"].append(dict(id="claim"))
        elif change == "quality":
            result["fallback"] = "no_quality_admitted_view"
            evidence["plan"]["claims"].append(dict(id="claim"))
            evidence["photography"]["candidates"] = [dict(available=False)]
        elif change == "technical":
            altered["refinement"]["execution_states"]["vlm"] = "technical_failure"
        elif change == "score":
            result["scores"][order[-1]]["visual_score"] = 1
        elif change == "order":
            result["candidate_order"][-2:] = reversed(result["candidate_order"][-2:])
        elif change == "prior":
            altered["refinement"]["final_order"][-2:] = reversed(order[-2:])
        elif change == "rank":
            altered["final_ranking"]["results"][0]["visual_score"] = 100
        elif change == "duplicate":
            altered["workers"].append(deepcopy(worker))
        elif change == "operation":
            worker["operation"]["input_sha256"] = terminal["input_sha256"] = digest("other")
        elif change == "pending":
            altered["pending"] = {"stage":"vlm"}
        else:
            evidence["plan"]["physical"]["tasks"].append(dict(task_id="task"))
        with pytest.raises(Denied,match=flow.END):
            check(altered,history,variant)


def local_issuer(tmp_path, doc, materialize, verify, *, auth=None):
    from src.tfg_phase0.pgx_derived_ledger import DerivedLedger
    from src.tfg_phase0.pgx_operational_registry import SessionIssuer

    doc["status"] = "SEALED_FOR_APPROVAL"
    auth = auth or dict(approved=True, manifest_sha256=digest(doc), session_id=doc["session_id"],
                authority_sha256=digest("issuer"), expires_at=(datetime.now(timezone.utc)+timedelta(hours=2)).isoformat())
    state, registry = tmp_path/"state", tmp_path/"registry"
    state.mkdir(mode=0o700,exist_ok=True)
    registry.mkdir(exist_ok=True)
    registry.chmod(0o2750)
    ledger = DerivedLedger(state,doc,auth,approved_manifest=digest(doc),approved_permission=digest(auth),
                           custody_sha256=doc["fixed_inputs"]["custody_receipt"],
                           materialize=materialize,verify_result=verify)
    return SessionIssuer(ledger,registry,permission_sha256=digest(auth),issuer_sha256=auth["authority_sha256"])


def synthetic_material(kind):
    from src.tfg_phase0.pgx_derived_ledger import PROFILES

    data = dict(profile=PROFILES[kind][0],input_sha256=digest(["input",kind]),plan_sha256=digest(["plan",kind]))
    if PROFILES[kind][-1]:
        data.update(native_operation_sha256=digest(kind),native_approval_sha256=digest([kind,1]),
                    mount_sha256=digest([kind,2]))
    return data


def synthetic_release(issued, output):
    slot = issued["operation"]["slot_id"]
    terminal, release = digest([slot,"terminal"]),digest([slot,"release"])
    decision = dict(status=flow.ADMIT,output_sha256=output,native_terminal_sha256=terminal,
                    release_sha256=release,validated_decision_sha256=digest([slot,"checked"]))
    if not issued["dispatch"]:
        return decision,None
    receipt = dict(status="SUCCEEDED",operation_sha256=issued["dispatch"]["approval"]["operation_sha256"],
                   output_sha256=digest([slot,"native"]),terminal_sha256=terminal,release_sha256=release,
                   reservation_sha256=digest([slot,"reserved"]))
    return decision,flow.signed(receipt)


@pytest.mark.parametrize("variant,stage,literal",[
    ("V01",None,False),("V02","osm",False),("V03","vlm",False),("V04","osm",False),
    ("V05",None,False),("V06","osm",False),("V07","vlm",False),("V08","osm",False),
    ("V02",None,True),("V04","vlm",True),("V06",None,True),("V08","vlm",True),
    ("V03",None,True),("V04",None,True),("V07",None,True),("V08",None,True)])
def test_local_session_reopens_after_reserved_handoff(tmp_path,monkeypatch,variant,stage,literal):
    """Solo se sustituyen los resultados físicos y la lectura del directorio del ejecutor."""
    dialogue = variant in entry.DIALOGUE_MODULES
    if dialogue:
        data,parents = example_dialogue()
        data["interactive_modules"] = entry.DIALOGUE_MODULES[variant]
        template = json.loads((Path(__file__).parents[4] / "config/development_centre_trajectory_scope_v2.json").read_bytes())
        fixed = {name:digest(name) for name in ("observer_manifest", "observer_budget", "closed_photo_pool",
                 "photo_exclusion", "custody_receipt", "scene_seal", "namespace", "catalogue")}
        doc = entry.draft(template,data["id"],variant=variant,issuer=digest("issuer"),mounts=digest("mounts"),
                          release=digest("code"),assets=dict(dq_runtime={}), work=tmp_path,fixed=fixed)
    else:
        data,parents = example_control(variant,stage)
        doc = text_scope(variant)
        doc["session_id"] = data["id"]
    if literal and stage is None and data["interactive_modules"]["vlm"]:
        visual_without_claim(data,monkeypatch)
    elif literal:
        pending = literal_example(data,monkeypatch)
    elif stage:
        pending = await_refinement(data,stage)
    from scripts.pgx_publish_reserved_operation import native_scope
    doc["fixed_inputs"]["native_scope"] = digest(native_scope(doc,digest("issuer"),digest("mounts")))
    monkeypatch.setattr(flow,"checkpoint",lambda runner,ledger:data)
    inbox = tmp_path/"inbox"
    inbox.mkdir(mode=0o700)
    closure = doc["stage_order"][-1]
    calls = []

    def materialize(row,history,fixed):
        if row["kind"] != "handoff":
            if row["kind"] == "review":
                return dict(profile="independent-review",input_sha256=digest(row), plan_sha256=digest(row))
            # Cada etapa de la sesión tiene una identidad nativa distinta.
            return dict(synthetic_material(row["kind"]),plan_sha256=digest(row))
        item,_ = flow.cpu_entry(row,history,issuer.ledger,dict(runner_uid=os.geteuid()),inbox)
        flow.put(inbox/"handoff.input.json",item)
        return item["material"]

    def verify(issued, reserved):
        slot = issued["operation"]["slot_id"]
        if slot != "handoff":
            if slot.startswith(("review-", "dq-")):
                return synthetic_release(issued,digest(["synthetic",slot]))
            parent, = [p for p in parents if p["operation"]["slot_id"] == slot]
            return synthetic_release(issued,parent["terminal"]["output_sha256"])
        item = json.loads((inbox/"handoff.input.json").read_bytes())
        return flow.finish_cpu(issued,reserved,item,closure,issuer.ledger._history(slot),issuer.ledger,
                               dict(runner_uid=os.geteuid()),inbox)

    def publish(slot,issued,reserved):
        calls.append(slot)
        if slot == "handoff":
            assert issued["dispatch"] is None
            flow.put(inbox/"handoff.ready.json",dict(reservation_sha256=reserved["sha256"],
                                                     issued_sha256=issued["sha256"]))
            raise InterruptedError

    issuer = local_issuer(tmp_path,doc,materialize,verify)
    with pytest.raises(InterruptedError):
        issuer.supply(publish)
    expected_calls = 21 if dialogue else 3
    assert len(calls) == len(set(calls)) == expected_calls
    assert calls[:2] == ["qwen-e0","ct2l-e0"] and calls[-1] == "handoff"
    assert not (tmp_path/"state/handoff.cpu.json").exists()
    if stage:
        with pytest.raises(Denied,match=flow.END):
            flow.next_refinement(issuer.ledger,{})
    for _ in range(2):
        issuer = local_issuer(tmp_path,doc,materialize,verify,auth=issuer.ledger.approval)
        assert issuer.supply(lambda *args:pytest.fail("segunda publicación")) == dict(status="SETTLED",slots=expected_calls)
    output = "top10.json" if stage is None else ("e3.json" if dialogue else "e0.json")
    assert [name for name in ("e0.json","e3.json","top10.json") if (tmp_path/"state"/name).exists()] == [output]
    result = json.loads((tmp_path/"state"/output).read_bytes())
    proof = json.loads((tmp_path/"state/handoff.cpu.json").read_bytes())
    check = flow.completed_handoff if dialogue else flow.control_handoff
    assert result == check(data,parents,variant) and proof["output_sha256"] == digest(result)
    if not stage:
        session, reader = delivery_records()
        flow.put(tmp_path/"scope.json", doc)
        primary = dict(closed=calls, reservations=[], actors=dict(issuer=0, runner=0, operator=0), runner_metrics={})
        assert session.verify_delivery(reader, tmp_path, variant, primary, None) == primary
    if not dialogue:
        assert not any(path.name.startswith("observer") for path in tmp_path.rglob("*"))
    if literal and not stage:
        assert flow.next_refinement(issuer.ledger,{}) is None
        if data["interactive_modules"]["vlm"]:
            assert result["vlm_model_calls"] == 0 and "top10" in result
            data["workers"][-1]["terminal"]["telemetry"]["visual_workers"].append({})
            with pytest.raises(Denied,match=flow.END):
                flow.next_refinement(issuer.ledger,{})
        assert not (tmp_path/"state/refinement.proposal.json").exists()
    if stage:
        from backend.atlas_api import dialogue_pgx as pgx
        from threading import Event

        root = tmp_path/"submissions"
        client = Mock()
        port = pgx.PGXWorkerPort(client,tmp_path/"tickets",root,publisher_uid=os.geteuid()+1,
                                authority_sha256=digest(issuer.ledger.approval),project=None,
                                refinement_profiles=["f53-extraction","vlm-batch"],refinement_packets=tmp_path/"protected")
        port.capture_requests = True
        def no_ticket(folder, name, owner):
            raise FileNotFoundError(2,"sin ticket",folder/name)
        monkeypatch.setattr(pgx,"published_document",no_ticket)
        request = data["workers"][-1]["approval_scope"]
        for _ in range(2):
            with pytest.raises(pgx.StagePending) as wait:
                port.refinement(request["operation"],pending["expected"],pending["plan"],Event())
            assert wait.value.approval_scope == request
        assert not client.mock_calls
        runner = dict(requests=str(root/"requests"),runner_uid=os.geteuid())
        proposal = flow.next_refinement(issuer.ledger,runner)
        assert proposal["status"] == "SEALED_FOR_APPROVAL" and "approved" not in proposal
        assert proposal["limits"]["operations"] == 1
        assert proposal["stage_order"][0]["id"] == ("f53" if stage == "osm" else "vlm")+("-e3" if dialogue else "-e0")
        assert flow.next_refinement(issuer.ledger,runner) == proposal
        saved = root/"requests"/(request["operation"]["operation_id"]+".json")
        raw = saved.read_bytes()
        for change in (dict(authority_sha256=digest("wrong")),dict(payload=dict(pending,plan=dict(pending["plan"],image_id="other")))):
            saved.write_text(json.dumps(dict(json.loads(raw),**change)))
            with pytest.raises(Denied):
                flow.next_refinement(issuer.ledger,runner)
        saved.write_bytes(raw)
        (tmp_path/"state"/output).write_text("{}")
        with pytest.raises(Denied,match=flow.END):
            flow.next_refinement(issuer.ledger,runner)


@pytest.mark.parametrize("variant", ["V03","V04","V07","V08"])
def test_resume_visual_waits_for_matching_distinct_permission(tmp_path,monkeypatch,variant):
    from threading import RLock
    from backend.atlas_api import dialogue_pgx as pgx
    from backend.atlas_api.dialogue_workers import StageStopped

    dialogue = variant in entry.DIALOGUE_MODULES
    modules = (entry.DIALOGUE_MODULES if dialogue else entry.CONTROL_MODULES)[variant]
    state,_ = example_dialogue() if dialogue else example_control(variant,None)
    state["interactive_modules"] = modules
    pending = literal_example(state,monkeypatch) if modules["osm"] else await_refinement(state,"vlm")
    worker = state["workers"][-1]
    scope = worker["approval_scope"]
    request = scope["operation"]
    label = next(k for k,v in entry.runtime.VARIANT_LABELS.items() if v==variant)
    job = dict(variant=label,modules=dict(qwen=True,ct2l=True,**modules))
    marker = tmp_path/"pending-refinement.json"
    detail = dict(session_id=state["id"], status="awaiting_authorization", stage="vlm")
    flow.put(marker,detail)
    client = Mock()
    store = Mock(lock=RLock())
    store.load.return_value = state
    store.resume_waiting.return_value = True
    adapter = Mock(store=store, stop_before_refinement=True)
    adapter.window.admits_stage.return_value = True
    port = pgx.PGXWorkerPort(client,tmp_path/"tickets",tmp_path/"submissions",publisher_uid=os.geteuid()+1,
                            authority_sha256=digest("textual"),project=None,
                            refinement_profiles=["vlm-batch"],refinement_packets=tmp_path/"protected")
    port._capture(request,pending)
    filename = request["operation_id"]+".json"
    captured = port.submissions/"requests"/filename
    raw = captured.read_bytes()
    state["pending"]["ready_file"] = str(port.bindings/filename)
    def reopen():
        return entry.resume_visual(adapter,port,job,state["description"],state["id"],marker)
    def no_ticket(folder,name,owner):
        raise FileNotFoundError(2,"sin ticket",folder/name)
    monkeypatch.setattr(pgx,"published_document",no_ticket)
    for _ in range(2):
        with pytest.raises(entry.CampaignPaused) as waiting:
            reopen()
        assert waiting.value.detail == detail
    ticket = dict(operation=request,operation_sha256=digest("dispatch"),
                  authority_sha256=digest("visual"),native_binding=scope["native_binding"])
    def publish(**changes):
        monkeypatch.setattr(pgx,"published_document",lambda *args:flow.signed(dict(ticket,**changes)))
    publish(authority_sha256=port.authority_sha256)
    with pytest.raises(Denied):
        reopen()
    publish(native_binding=dict(ticket["native_binding"],plan_sha256=digest("otro")))
    with pytest.raises(StageStopped):
        reopen()
    publish()
    for cause in ("parent","plan","request","authority"):
        altered = json.loads(raw)
        if cause=="parent":
            altered["payload"]["expected"]["input"]["parent_operation_id"]=str(uuid4())
        elif cause=="plan":
            altered["payload"]["plan"]["image_id"]="other"
        elif cause=="request":
            altered["operation"]["session_id"]=str(uuid4())
        else:
            altered["authority_sha256"]=ticket["authority_sha256"]
        captured.write_text(json.dumps(altered))
        with pytest.raises(Denied):
            reopen()
    captured.write_bytes(raw)
    adapter.window.admits_stage.return_value=False
    with pytest.raises(Denied):
        reopen()
    adapter.window.admits_stage.return_value=True
    store.resume_waiting.assert_not_called()
    adapter.resume.assert_not_called()
    assert reopen() is adapter.resume.return_value
    store.resume_waiting.assert_called_once_with(state)
    state.update(status="stopped",stop_code="WORKER_INTERRUPTED")
    state.pop("pending")
    worker["status"]="interrupted"
    store.protected_dispatch_to_resume.return_value = None
    with pytest.raises(Denied):
        reopen()
    store.protected_dispatch_to_resume.return_value = worker
    assert reopen() is adapter.resume.return_value
    assert store.resume_waiting.call_count == 1
    assert adapter.resume.call_args_list == [call(job,state["description"])]*2
    assert not adapter.observer.mock_calls and not client.mock_calls
    adapter.execute.assert_not_called()
    store.start.assert_not_called()


def test_integrated_review_plan_matches_operator_and_public_question(tmp_path,monkeypatch):
    """El clasificador se detiene antes del arranque. Ni pesos, ni Docker, ni observador."""
    from scripts import personal_review_runtime as cpu
    from src.tfg_phase0 import pgx_reviewed_trajectory as reviewed

    state,_,_ = panel_record()
    sid = state["id"]
    root,inbox,work = tmp_path/"job",tmp_path/"inbox",tmp_path/"work"
    for folder in (root,inbox,work):
        folder.mkdir(mode=0o700)
    panel = state["workers"][0]["terminal"]["result"]
    panel["media_directory"] = str(root/"operations/panels"/digest("empty"))
    state["panels"][0] = dict(panel,round=0)
    state.update(status="awaiting_question_review",round=0,description="Veo una plaza.",
                 queries=[dict(text="I see a square.")],turns=[])
    profile = digest("exterior")
    assets = dict(worker=cpu.fingerprint(Path(cpu.__file__).with_name("personal_review_worker.py")),
                  model=digest("inert"))
    runner = dict(sessions=str(root/"sessions"),runner_uid=os.geteuid(),assets=dict(review_files=assets,views={}))
    fixed = {name:digest(name) for name in ("observer_manifest", "observer_budget", "closed_photo_pool",
             "photo_exclusion", "custody_receipt", "scene_seal", "namespace", "catalogue")}
    path = Path(__file__).parents[4] / "config/development_centre_trajectory_scope_v2.json"
    document = entry.draft(json.loads(path.read_bytes()),sid,issuer=digest("issuer"),mounts=digest("mounts"),
                           release=profile,assets=dict(dq_runtime={},**runner["assets"]),work=work,fixed=fixed)
    monkeypatch.setattr(flow,"checkpoint",lambda runner,ledger:state)
    slot = "review-a1-q1"
    deliveries = {}
    public = dict(round=1,question="¿Hay bancos?",clarifications=[])

    def materialize(stage,history,fixed):
        if stage["kind"] == "panel":
            delivery,_ = flow.cpu_entry(stage,history,issuer.ledger,runner,inbox)
        elif stage["kind"] == "review":
            delivery = flow.review_delivery(stage,history,issuer.ledger,runner,inbox)
        else:
            return synthetic_material(stage["kind"])
        deliveries[stage["id"]] = delivery
        return delivery["material"]

    def verify(issued,reserved):
        name = issued["operation"]["slot_id"]
        if name == "panel-q1":
            return flow.finish_cpu(issued,reserved,deliveries[name],document["stage_order"][2],
                                   issuer.ledger._history(name),issuer.ledger,runner,inbox)
        if name == "ct2l-e0":
            return synthetic_release(issued,digest(state["rankings"][0]))
        if name == "qwen-e0":
            return synthetic_release(issued,digest("text"))
        assert name == "dq-a1-q1"
        result,dq = synthetic_release(issued,digest(public))
        op = dict(session_id=sid,operation_id=str(uuid4()),stage="question",round=0,
                  input_sha256=issued["operation"]["input_sha256"])
        data = dict(main_question=public["question"],clarifications=[],panel_sha256=digest(panel))
        projection = dict(**data,native_terminal_sha256=dq["terminal_sha256"])
        scope = dict(projection=projection,round_sha256=digest(projection),previous_turns=[],images=[],
                     description_initial=state["description"],description_accumulated=state["queries"][0]["text"],
                     operation_id=op["operation_id"],reviewer=reviewed.REVIEWER,admission_policy=reviewed.VERSION,
                     ground_truth_used=False)
        directory = root/"operations"/op["operation_id"]
        directory.mkdir(mode=0o700,parents=True)
        flow.put(directory/"question-review.request.json",scope)
        state["workers"].append(dict(operation=op,status="SUCCEEDED",terminal=dict(**op,status="SUCCEEDED",
             result=data,released=True,telemetry=dict(supervisor_terminal=dq,pgx_authority_sha256=issuer.permission))))
        return result,dq

    def publish(name,issued,reserved):
        if name == "panel-q1":
            flow.put(inbox/(name+".ready.json"),dict(reservation_sha256=reserved["sha256"],
                                                    issued_sha256=issued["sha256"]))
        elif name == slot:
            raise InterruptedError

    issuer = local_issuer(tmp_path,document,materialize,verify)
    with pytest.raises(InterruptedError):
        issuer.supply(publish)
    delivery = deliveries[slot]
    monkeypatch.setattr(cpu,"model_directory",lambda:tmp_path)
    monkeypatch.setattr(cpu,"verified_assets",lambda _:dict(model=assets["model"]))
    for _ in range(2):
        folder = flow.prepare_review(inbox,slot,work,os.geteuid(),delivery,profile)
        assert not (folder/"execution").exists()
        scope = delivery["scope"]
        expected,files,_ = cpu.prepare_review(folder,session="dq-iterative-"+sid,scope_hash=digest(scope),
                                               worker=Path(cpu.__file__).with_name("personal_review_worker.py"))
        plan = cpu.build_plan(expected,files=files,image_id=cpu.IMAGE)
        assert files["dialogue"] == cpu.verify_review_dialogue(folder,scope)
        assert digest(plan) == delivery["material"]["plan_sha256"]
        grant = json.loads(reviewed.review_approval(delivery,flow.expiry(issuer.ledger.approval["expires_at"])))
        assert grant["operation_sha256"] == digest(expected) and grant["maximum_launches"] == 1
        assert json.loads((folder/"input/dialogue.json").read_bytes()) == dict(
            description=state["description"],turns=[],question=public["question"],image_refs=[])
    assert not list(inbox.glob("observer*")) and not (folder/"approval.json").exists()


def test_qwen_inventory_is_reconstructed_before_issuing(tmp_path, monkeypatch):
    from scripts import qwen_gb10_supervised_text as text
    from scripts.prepare_pgx_text_scope import text_asset_identity

    runtime = {"python": "/runtime/bin/python"}
    expected = dict(checkpoint="/model", text_independent_runtime=runtime,
                    text_prefill_mlp_tokens=256, explicit_cuda_close=True, cartographic_fidelity={})
    files = {"pgx_cuda_context_close.py": digest("original"), "tokenizer.json": digest("tokenizer")}
    declared = text_asset_identity(expected, files)
    loaded = {"parameters.json": {"assets": {"qwen": declared}}, "qwen.json": runtime}
    monkeypatch.setattr(entry, "load", lambda directory, name: loaded[name])
    monkeypatch.setattr(entry, "os", SimpleNamespace(getuid=lambda: 0, geteuid=lambda: 0))
    reader = Mock(return_value=files)
    monkeypatch.setattr(text, "text_assets", reader)
    assert entry.check_text_assets(tmp_path) == dict(assets_sha256=digest(declared), model_calls=0)
    reader.assert_called_once_with(expected)
    files["pgx_cuda_context_close.py"] = digest("changed")
    with pytest.raises(Denied, match="PGX_DERIVATION_INPUT_DIVERGENT"):
        entry.check_text_assets(tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("reason", ["divergent", "pending", "issued", "other"])
def test_pre_dispatch_denial_closes_only_unissued_e0(tmp_path, reason):
    from scripts import pgx_publish_reserved_operation as publisher

    sid = str(uuid4())
    inbox, bindings = tmp_path / "inbox", tmp_path / "bindings"
    inbox.mkdir()
    bindings.mkdir()
    stage = dict(id="qwen-e0")
    doc = dict(session_id=sid, stage_order=[stage])
    grant = dict(session_id=sid, manifest_sha256=digest(doc), approved=True)
    issued = tmp_path / "qwen-e0.issued.json"
    if reason == "issued":
        issued.touch()
    ledger = SimpleNamespace(document=doc, approval=grant, _files=lambda slot: iter([issued]))
    error = Denied("PGX_DERIVATION_INPUT_DIVERGENT")
    if reason == "pending":
        error = publisher.PendingEvidence()
    if reason == "other":
        error = Denied("PGX_MISSING_PARENTS")
    deliver = Mock(side_effect=error)
    with pytest.raises(type(error)) as caught:
        publisher.initial_delivery(deliver, stage, ledger, inbox, bindings)
    assert caught.value is error
    deliver.assert_called_once_with(stage, ())
    if reason == "divergent":
        marker = dict(status="TERMINAL_VETO", slot=stage["id"], session_id=sid, permission_sha256=digest(grant))
        assert json.loads((inbox / "terminal-veto.json").read_bytes()) == {**marker, "sha256": digest(marker)}
        assert (bindings / f"{sid}.terminal-veto.json").read_bytes() == (inbox / "terminal-veto.json").read_bytes()
        assert not issued.exists()
    else:
        assert not list(inbox.iterdir()) and not list(bindings.iterdir())


def test_native_catalog_rejects_stale_code_before_another_reservation(tmp_path):
    """Una vista de otra revisión falla aunque tenga los mismos bytes."""
    from importlib import import_module

    infra = "fases.04_integracion_ia.Infraestructura."
    installer = import_module(infra + "instalar_supervisor_operativo")
    session = import_module(infra + "sesion_exterior_pgx")
    base, tree = tmp_path / "base", tmp_path / "current"
    files = {"scripts/main.py": b"main", "src/helper.py": b"helper"}
    entrypoint = "scripts/main.py"
    bindings = [dict(source=str(tree / name), target=str(base / name), type="file") for name in files]
    profile = dict(bindings=bindings, entry=str(base / entrypoint), entry_sha256=sha256(files[entrypoint]).hexdigest())

    def check():
        session.verify_code_sources(installer, base, tree, files, {"qwen-text": profile})

    check()
    stale = tmp_path / "previous/src/helper.py"
    stale.parent.mkdir(parents=True)
    stale.write_bytes(files["src/helper.py"])
    bindings[1]["source"] = str(stale)
    with pytest.raises(ValueError, match="otra revisión"):
        check()
    bindings[1]["source"] = str(tree / "src/helper.py")
    profile["entry_sha256"] = sha256(b"changed").hexdigest()
    with pytest.raises(ValueError, match="Entrada nativa"):
        check()
    bindings.pop(0)
    with pytest.raises(ValueError, match="Falta la entrada"):
        check()


@pytest.mark.parametrize("relative", ["../secreto", "/otro/archivo", "libs/../../archivo", ""])
def test_visual_decoder_refuses_paths_outside_the_seal(tmp_path, monkeypatch, relative):
    from importlib import import_module

    session = import_module("fases.04_integracion_ia.Infraestructura.sesion_exterior_pgx")
    wheel = {"installed_files": {relative: digest("x")}}
    data = {"contract":"atlas-f53-independent-decoder-seal/v1", "wheels":{"a":wheel}}
    monkeypatch.setattr(session, "input_bytes", lambda item: json.dumps(data).encode())
    with pytest.raises(ValueError):
        session.decoder_readers(str(tmp_path/"venv/bin/python"), "seal", digest(data))


@pytest.mark.parametrize("variant", [f"V{k:02d}" for k in range(1,9)])
def test_osm_projection_limited_to_literal_roles(tmp_path,monkeypatch,variant):
    from importlib import import_module

    session = import_module("fases.04_integracion_ia.Infraestructura.sesion_exterior_pgx")
    base, tree, project, home = (tmp_path / name for name in ("base","release","project","home"))
    gallery = [dict(type="file",source=str(project/f"data/processed/{k}"),target=str(base/f"data/processed/{k}"))
               for k in range(29)]
    pins = {f"data/processed/cartografia/{k}": digest(k) for k in range(11)}
    monkeypatch.setattr(session,"LITERAL_MADRID",digest(pins))
    data = dict(gallery=gallery,variant=variant,private={},clip=str(tmp_path/"clip"),
                runtime={"issuer":[],"supervisor":[],"operator":[]})
    osm = variant in ("V02","V04","V06","V08")
    if osm:
        with pytest.raises(ValueError):
            session.literal_sources(base,data)
        data["literal_osm"] = pins
        assert session.literal_sources(base,data) == {
            k:dict(source=str(project/k),sha256=h) for k,h in pins.items()}
        for cause in ("pin","target","source","duplicate","traversal","missing"):
            other = deepcopy(data)
            row = other["gallery"][0]
            if cause == "pin":
                other["literal_osm"][next(iter(pins))] = digest("otro")
            if cause == "target":
                row["target"] = str(base/"data/raw/0")
            if cause == "source":
                row["source"] = str(tmp_path/"otro/data/processed/0")
            if cause == "duplicate":
                other["gallery"][1] = row
            if cause == "traversal":
                row["target"] = str(base/"data/processed/../processed/0")
            if cause == "missing":
                other["gallery"].pop()
            with pytest.raises(ValueError):
                session.literal_sources(base,other)
    else:
        with pytest.raises(ValueError):
            session.literal_sources(base,dict(data,literal_osm=pins))
    issuer = SimpleNamespace(digest=digest)
    doc = dict(variant=variant,fixed_inputs={})
    if variant in entry.DIALOGUE_MODULES and variant != "V05":
        doc["fixed_inputs"]["refinement_modules"] = digest(entry.DIALOGUE_MODULES[variant])
    assert session.matches_modules(issuer,doc,variant)
    assert not session.matches_modules(issuer,dict(doc,fixed_inputs={"refinement_modules":digest("otra")}),variant)
    assert not session.matches_modules(issuer,dict(doc,variant="V03" if variant!="V03" else "V01"),variant)
    visual = variant in ("V03","V04","V07","V08")
    if visual:
        model = tmp_path/"modelo"
        rt = dict(python=str(tmp_path/"venv/bin/python"),artifact_lock=str(tmp_path/"python.lock"),
                  decoder_seal=str(tmp_path/"decoder.json"),decoder_seal_sha256=session.VISUAL_ENV["decoder_seal"])
        empty = sha256(b"").hexdigest()
        def sealed(item):
            assert item == {"source":rt["decoder_seal"], "sha256":rt["decoder_seal_sha256"]}
            return json.dumps({"contract":"atlas-f53-independent-decoder-seal/v1",
                              "wheels":{"a":{"installed_files":{"a/py.typed":empty, "a/__init__.py":empty}}}}).encode()
        monkeypatch.setattr(session,"input_bytes",sealed)
        qwen = dict(python=rt["python"],bindings=[
            dict(type="file",source=str(p),target=str(p)) for p in (rt["python"],rt["artifact_lock"],
                    rt["decoder_seal"],tmp_path/"venv/pyvenv.cfg")])
        data.update(mounts={"profiles":{"qwen-text":qwen},"packets":str(tmp_path/"protected")},
                    vlm_assets=dict(checkpoint=str(model),runtime=rt))
        assert session.visual_channels(data) == dict(refinement_profiles=["vlm-batch"],
            refinement_packets=str(tmp_path/"protected"),vlm_assets=data["vlm_assets"])
        with pytest.raises(ValueError):
            session.visual_readers(dict(qwen,bindings=qwen["bindings"][:-1]),data["vlm_assets"])
        with pytest.raises(ValueError):
            session.visual_readers(dict(qwen,python="/usr/bin/python3"),data["vlm_assets"])
    else:
        assert session.visual_channels(data) == {}
    for role in session.ACTORS:
        argv = session.role(base,tree,data,home,role,["script.py"])
        mounted = [a for a in argv if "/runner/osm/" in a]
        expected = [f"--property=BindReadOnlyPaths={home}/runner/osm/{pin}:{base}/{name}"
                    for name,pin in sorted(pins.items())]
        assert mounted == (expected if osm and role in {"draft","issuer","runner"} else [])
        files = [a for a in argv if a.startswith("--property=BindReadOnlyPaths=")]
        extra = 1 if role == "runner" else 0
        if role in {"draft","issuer","runner"}:
            extra += 29 + (11 if osm else 0)
        if visual and role in {"draft","issuer","runner"}:
            extra += 16
            assert sum(f"/runner/{empty}:" in a and "site-packages/a/" in a for a in files) == 2
            assert len([a for a in files if str(model) in a]) == 10
            assert all(not a.endswith(".safetensors") for a in files)
            for k in ("pyvenv.cfg","decoder_seal"):
                assert sum(f"/runner/{session.VISUAL_ENV[k]}:" in a for a in files) == 1
        assert len(files) == 6 + extra
        assert any("InaccessiblePaths=/srv/atlas-tfg/atlas-observer" in a for a in argv) == (
            role != "issuer" or variant in entry.CONTROL_MODULES)
    assert not any("/runner/osm/" in item for item in session.bindings(base,tree,data,"supervisor"))


def test_session_mounts_require_retirement_and_restore_after_restart_failure(tmp_path, monkeypatch):
    """Los dos ajustes son inseparables. No se toca el gestor de servicios real."""
    from contextlib import nullcontext
    from importlib import import_module

    infra = "fases.04_integracion_ia.Infraestructura."
    session = import_module(infra + "sesion_exterior_pgx")
    require = import_module(infra + "instalar_supervisor_operativo").require
    base, tree, home = (tmp_path / name for name in ("base", "current", "case"))
    (home / "lib").mkdir(parents=True)
    (base / "outbox").mkdir(parents=True)
    paths = {unit: tmp_path / unit / "zz-atlas-sesion.conf" for unit in ("launcher", "supervisor")}
    for path in paths.values():
        path.parent.mkdir()

    def write(path, raw, mode, *, replace=False):
        assert path in paths.values() and mode == 0o600 and path.exists() == replace
        path.write_bytes(raw)

    config = dict(lease_root=str(tmp_path), outbox=str(base / "outbox"))
    installer = SimpleNamespace(
        require=require, protected=lambda *a, **k: None, read_root_json=lambda _: config,
        idle_lease=lambda _: nullcontext(), save=write, override_path=paths.__getitem__,
        LAUNCHER="launcher", UNIT=Path("supervisor"),
    )
    assets = dict(gallery=[], runtime={"supervisor":[]})
    args = installer, base, tree, assets, home
    restart = Mock(side_effect=[RuntimeError("reinicio"), None, None, None])
    monkeypatch.setattr(session, "restart", restart)
    retired = Mock(side_effect=ValueError("pendiente"))
    with pytest.raises(ValueError, match="pendiente"):
        session.service_window(*args, enable=True, retired=retired)
    restart.assert_not_called()
    retired.side_effect = None
    with pytest.raises(RuntimeError, match="reinicio"):
        session.service_window(*args, enable=True, retired=retired)
    assert restart.call_count == 2 and not any(p.exists() for p in paths.values())
    session.service_window(*args, enable=True, retired=retired)
    launcher = paths["launcher"].read_bytes()
    assert b"MemoryAccounting=yes" in launcher and b"MemoryPressureWatch=skip" in launcher
    assert b"/lib:/usr/lib" in launcher and b"/usr/lib" not in paths["supervisor"].read_bytes()
    paths["launcher"].write_bytes(launcher + b"\n")
    with pytest.raises(ValueError, match="Cambio de perfil"):
        session.service_window(*args, enable=False)
    assert paths["supervisor"].exists() and restart.call_count == 3
    paths["launcher"].write_bytes(launcher)
    session.service_window(*args, enable=False)
    assert restart.call_count == 4 and not any(p.exists() for p in paths.values())
    # El VLM conserva el lanzador. Solo puede cambiar el perfil del supervisor con el lease libre.
    assets["variant"] = "V08"
    checkpoint = tmp_path / "visual-model"
    assets["vlm_assets"] = {"checkpoint": str(checkpoint)}
    (home/"visual/state").mkdir(parents=True)
    restart.reset_mock(side_effect=True)
    session.service_window(*args, enable=True, retired=retired)
    initial = paths["supervisor"].read_bytes()
    installer.systemctl = Mock(return_value=str(os.getpid()))
    (base/"pgx").mkdir()
    mounted = base/"pgx/supervisor.json"
    future = home/"visual/supervisor.json"
    mounted.write_text("texto")
    future.write_text("lote")
    with pytest.raises(ValueError, match="canal de sesión"):
        session.activate_visual(*args)
    assert paths["supervisor"].read_bytes() == initial
    mounted.unlink()
    os.link(future, mounted)
    session.activate_visual(*args)
    assert paths["launcher"].read_bytes() == launcher
    assert str(checkpoint).encode() not in initial
    metadata = b"".join(f"BindReadOnlyPaths={checkpoint/name}\n".encode() for name in session.VISUAL_CONFIG)
    assert len(session.VISUAL_CONFIG) == 10 and b".safetensors\n" not in metadata
    assert paths["supervisor"].read_bytes() == initial.replace(b"/case/supervisor", b"/case/visual/supervisor") + metadata
    restart.assert_called_with(installer, base, supervisor_only=True)
    session.service_window(*args, enable=False)
    assert restart.call_count == 5 and not any(p.exists() for p in paths.values())
    # Una recuperación posterior exige ambos canales restituidos y el registro todavía válido.
    bindings = {"launcher":"", "supervisor":""}
    installer.systemctl = lambda verb, unit, *args: "active" if verb == "is-active" else bindings[unit]
    verify = Mock()
    session.restore_retired_channels(*args, verify)
    verify.assert_called_once_with()
    assert restart.call_count == 5
    bindings["launcher"] = f"{tmp_path}/other/launcher.json:{base}/pgx/launcher.json:rbind"
    with pytest.raises(ValueError, match="sesión vinculada"):
        session.restore_retired_channels(*args, verify)
    paths["launcher"].write_bytes(launcher)
    with pytest.raises(ValueError, match="incompleto"):
        session.restore_retired_channels(*args, verify)
    assert restart.call_count == 5
