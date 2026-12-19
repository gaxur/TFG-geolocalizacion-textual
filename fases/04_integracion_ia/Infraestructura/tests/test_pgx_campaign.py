"""Contratos de la copia de campaña con textos artificiales, sin cuenta ni inferencias."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from scripts import pgx_campaign_supply as supply, pgx_publish_reserved_operation as publisher
from scripts import pgx_review_producer as producer, run_factorial_runtime as runtime
from src.tfg_phase0 import factorial_observer as witness, pgx_campaign as profile, pgx_purpose as purpose
from src.tfg_phase0 import pgx_derived_ledger as ledger
from src.tfg_phase0 import development_review_authority as review, pgx_operational_registry as registry
from src.tfg_phase0 import pgx_reviewed_trajectory as trajectory, pgx_trajectory_scope as scope
from src.tfg_phase0.factorial_execution import plan_campaign, sealed, verify, _run_identity
from src.tfg_phase0.pgx_native_session import visual_operation_id
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest
from src.tfg_phase0.refinement_pipeline import FACTORIAL_REGIONS, FACTORIAL_PROVISIONAL_STRATA

HERE = Path(__file__).resolve().parent
TEMPLATE = json.loads((HERE.parents[3] / "config/development_centre_trajectory_scope_v2.json").read_bytes())


@pytest.fixture(scope="module")
def campaign():
    # El mismo fichero se ejecuta también contra la entrega aislada, sin sustituciones.
    if purpose.CAMPAIGN:
        yield
        return
    spec = spec_from_file_location("src.tfg_phase0.campaign_test", HERE.parent / "alcance_campana.py")
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    with pytest.MonkeyPatch.context() as patch:
        for name in vars(target):
            if not name.startswith("_"):
                patch.setattr(purpose, name, getattr(target, name))
        for module in (scope, publisher, registry, ledger):
            patch.setattr(module, "CONTROL_CONTRACT", target.CONTROL)
            patch.setattr(module, "REVIEWED_CONTRACT", target.REVIEWED)
        patch.setattr(trajectory, "CONTRACT", target.REVIEWED)
        for key in ("REQUEST", "OUTPUT", "FLAGS"):
            patch.setattr(review, key, getattr(target, key))
        yield


def observer(cohort):
    basic = dict(protocol=witness.PROTOCOL, partition="independent_evaluation", runner_uid=994, observer_uid=995,
                 documents=50, max_calls=600, timeout_seconds=60, budget_mode="included_only",
                 quota_check_timeout_seconds=witness.ACCOUNT_QUOTA_CHECK_SECONDS,
                 model=witness.OBSERVER_MODEL, model_reasoning_effort=witness.OBSERVER_EFFORT,
                 model_provider="openai", forced_login_method="chatgpt", prompt_sha256=digest(witness.PROMPT),
                 schema_sha256=digest(witness.SCHEMA), code_sha256=profile.file_sha(Path(witness.__file__)),
                 cli_version="test", max_images=1, max_image_bytes=1024, image_runtime_version="test",
                 cli_sha256=digest("cli"), archive_sha256=digest("archive"), projection_sha256=digest("projection"),
                 document_bindings={r["location_id"]: sha256(r["description"].encode()).hexdigest() for r in cohort})
    return sealed(dict(basic, parent_sha256=digest(basic), grant_publisher_uid=0, custody_only=False,
                       session_binding_sha256=profile.file_sha(Path(witness.__file__).with_name("pgx_observer_session.py"))))


@pytest.fixture(scope="module")
def batch(campaign, tmp_path_factory):
    directory = tmp_path_factory.mktemp("campaign")
    cohort = [dict(location_id=f"fixture-{region}-{length}-{i}", region=region, description_length=length,
                   description=f"Prueba de software {i}, {region}, {length}.")
              for region in FACTORIAL_REGIONS for length, count in FACTORIAL_PROVISIONAL_STRATA.items()
              for i in range(count)]
    obs = observer(cohort)
    draft = dict(contract="atlas-factorial-pgx-runtime/v1", supervisor_uid=1000)
    pins = ("custody", "mounts", "observer_budget", "control_assets", "dialogue_assets", "dq_runtime", "service_config")
    now = datetime.now(timezone.utc)
    parameters = dict(authority="fixture", starts_at=now.isoformat(), expires_at=(now+timedelta(days=7)).isoformat(),
                      operator_root=str(directory / "ops"), **{k: digest(k) for k in pins})
    rt = dict(observer_sha256=obs["sha256"], variant_labels=runtime.VARIANT_LABELS,
              pgx_batch_config_sha256=digest(draft), pgx_runtime_config_sha256=digest(draft),
              dialogue_campaign_profile={"pgx_scope": profile.SCOPE}, dialogue_campaign_sha256=digest("profile"),
              closed_photo_pool_sha256=digest(71), photo_exclusion_sha256=digest(72), protocol_sha256=digest(73),
              execution_directory=str(directory / "runner"))
    catalog = [str(i) for i in range(1671)]
    proposal, _ = plan_campaign(cohort, catalog, rt)
    plan = supply.campaign_plan(proposal, obs, parameters, template=TEMPLATE)
    delegation, plans, permissions = plan
    channels = dict(draft, session_authorities=permissions, authority_sha256=digest(permissions))
    raw = supply.canonical_bytes(channels) + b"\n"
    final, _ = plan_campaign(cohort, catalog, dict(rt, pgx_runtime_config_sha256=sha256(raw).hexdigest()))
    approval = dict(contract="atlas-factorial-campaign-authorization/v1", approved=True, scope=profile.SCOPE,
                    delegation_sha256=digest(delegation), profile_sha256=rt["dialogue_campaign_sha256"],
                    namespace_sha256=delegation["namespace_sha256"], manifest_sha256=final["sha256"],
                    protocol_sha256=rt["protocol_sha256"], observer_sha256=obs["sha256"],
                    maximum_rows=400, automatic_retries=0, observer_transport_retries_authorized=True,
                    dialogue_runtime_qualified=True, vlm_worker="joint", additional_spend_allowed=False,
                    **{k: parameters[k] for k in ("starts_at", "expires_at", "authority")})
    return SimpleNamespace(plan=plan, plans=plans, parameters=parameters, obs=obs, channels=channels,
                           proposal=proposal, final=final, approval=approval, config={"vlm_worker": "joint"})


def test_all_sessions_are_distinct_and_sealed_before_launch(batch):
    assert batch.proposal["sha256"] != batch.final["sha256"]
    assert supply.campaign_plan(batch.final, batch.obs, batch.parameters, template=TEMPLATE) == batch.plan
    supply.verify_order(batch.final, batch.channels, batch.approval, batch.plan, config=batch.config)
    assert Counter(row["variant"] for row in batch.plans.values()) == {f"V{i:02d}": 50 for i in range(1, 9)}
    assert len(set(batch.plan[2].values())) == 400
    assert len(supply.canonical_bytes(batch.channels)) < 65536
    for (sid, doc), job in zip(batch.plans.items(), batch.final["jobs"], strict=True):
        fixed = doc["fixed_inputs"]
        assert purpose.query_for(batch.obs, fixed) == job["location_id"]
        permission = supply._permission_fields(doc, batch.plan[0])
        op = scope.child(doc, permission, [], fixed, stage_id="qwen-e0", input_sha256=digest(1), plan_sha256=digest(2))
        assert op["authorization_sha256"] == batch.plan[2][sid]
        assert op["session_id"] == sid and doc["variant"] == runtime.VARIANT_LABELS[job["variant"]]
        assert "location_id" not in json.dumps(doc) and "description" not in doc
        assert doc["limits"]["retries"] == 0
        assert doc["limits"]["observer_calls"] == (3 if job["modules"]["dialogue"] else 0)


@pytest.mark.parametrize("change", [
    {"additional_spend_allowed": True}, {"automatic_retries": 1}, {"maximum_rows": 399},
    {"dialogue_runtime_qualified": False}, {"authority": "ajena"}, {"profile_sha256": digest(22)},
    {"approved": False}, {"delegation_sha256": digest(23)}, {"scope": "development_factorial_block"},
    {"starts_at": "2099-12-01T00:00:00+00:00"}, {"expires_at": "2000-12-01T00:00:00+00:00"},
])
def test_external_decision_cannot_be_substituted(batch, change):
    with pytest.raises(ValueError):
        supply.verify_order(batch.final, batch.channels, dict(batch.approval, **change), batch.plan, config=batch.config)


def test_no_foreign_query_delegation_or_rehashed_permutation(batch):
    first, second = list(batch.plans)[:2]
    doc = batch.plans[first]
    fields = doc["fixed_inputs"]
    with pytest.raises(Denied):
        purpose.query_for(batch.obs, dict(fields, query_sha256=digest("another")))
    permission = dict(supply._permission_fields(doc, batch.plan[0]), authority_sha256=digest("substitution"))
    with pytest.raises(Denied):
        scope.child(doc, permission, [], fields, stage_id="qwen-e0", input_sha256=digest(1), plan_sha256=digest(2))
    table = batch.plan[2].copy()
    table[first], table[second] = table[second], table[first]
    swapped = dict(batch.channels, session_authorities=table, authority_sha256=digest(table))
    with pytest.raises(Denied):
        supply.verify_order(batch.final, swapped, batch.approval, batch.plan, config=batch.config)


@pytest.mark.parametrize("change", [{"runner_uid": 995}, {"partition": "development_fixture"}, {"observer_uid": 994},
                                     {"max_calls": 601}, {"budget_mode": "other"}, {"quota_check_timeout_seconds": 0},
                                     {"code_sha256": digest(20)}, {"session_binding_sha256": digest(21)},
                                     {"observer_reference": {"latitude": 0}}])
def test_observer_requires_separate_roles_and_included_account(batch, change):
    altered = dict(verify(batch.obs), **change)
    altered["parent_sha256"] = digest({k: v for k, v in altered.items() if k not in {
        "parent_sha256", "grant_publisher_uid", "session_binding_sha256", "custody_only"}})
    with pytest.raises(Denied):
        profile.check_observer(sealed(altered))


def test_reject_gt_and_development_before_projecting(batch, monkeypatch):
    altered = deepcopy(verify(batch.proposal))
    altered["jobs"][0]["ground_truth"] = "reservado"
    with pytest.raises(ValueError, match="GT"):
        supply.campaign_plan(sealed(altered), batch.obs, batch.parameters, template=TEMPLATE)
    monkeypatch.setattr(purpose, "CAMPAIGN", False)
    with pytest.raises(Denied):
        supply.campaign_plan(batch.proposal, batch.obs, batch.parameters, template=TEMPLATE)


@pytest.mark.parametrize(("variant", "index"), [("V03", 0), ("V04", 0)] + [
    (v, k) for v in ("V07", "V08") for k in range(4)])
def test_visual_only_follows_its_own_released_handoff(batch, variant, index):
    doc = next(d for d in batch.plans.values() if d["variant"] == variant)
    sid = doc["session_id"]
    permission = supply._permission_fields(doc, batch.plan[0])
    payload = dict(batch_sha256=digest(11), parent_operation_id=str(uuid4()), handoff_sha256=digest(12),
                   operation_input_sha256=digest(13))
    op = dict(session_id=sid, operation_id=visual_operation_id(payload["batch_sha256"]), stage="vlm",
              source="supervised", round=index, input_sha256=digest(13))
    inner = dict(session_id="dq-iterative-"+sid, operation_id=op["operation_id"], stage=f"E{index}",
                 component="qwen3_vl_final", input=payload, input_sha256=digest(payload), mode="real")
    plan = dict(operation_sha256=digest(inner), image_id=None)
    request = dict(contract="atlas-pgx-protected-dispatch-request/v1", operation=op, handoff_sha256=digest(12),
                   native_binding=dict(operation_sha256=digest(inner), plan_sha256=digest(plan)))
    handoff = dict(session_id=sid, variant=variant, pending_refinement="vlm", request_sha256=digest(request),
                   refinement_sha256=digest(12))
    if variant in scope.DIALOGUE_MODULES and index < 3:
        handoff.update(completed_rounds=index, continuation_sha256=digest(index))
    terminal = dict(status=trajectory.ADMIT, output_sha256=digest(handoff), native_terminal_sha256=digest(handoff))
    args = dict(request=request, pending=dict(expected=inner, plan=plan), handoff=handoff, terminal=terminal)
    stage = supply.visual_stage(doc, permission, **args)
    assert stage["stage_order"][0]["id"] == "vlm-e" + str(index) and stage["limits"]["operations"] == 1
    for change in (dict(terminal=dict(terminal, status=trajectory.VETO)),
                   dict(handoff=dict(handoff, session_id=str(uuid4()))), dict(request=dict(request, handoff_sha256=digest(0)))):
        with pytest.raises(Denied):
            supply.visual_stage(doc, permission, **{**args, **change})


def protected(path):
    path.mkdir(exist_ok=True)
    path.chmod(0o2750)
    return path


def test_permission_reservation_survives_cut_and_refuses_revocation(batch, tmp_path):
    operations = protected(tmp_path / "ops")
    aggregate = batch.channels["authority_sha256"]
    supply._store(operations / (aggregate + ".campaign.json"), batch.plan[2])
    for variant in runtime.VARIANT_LABELS.values():
        doc = next(d for d in batch.plans.values() if d["variant"] == variant)
        sid = doc["session_id"]
        pin = registry.campaign_permission(operations, os.geteuid(), aggregate, sid)
        permission = supply._permission_fields(doc, batch.plan[0])
        assert pin == digest(permission) and pin != aggregate
        state = tmp_path / sid
        state.mkdir(mode=0o700)
        calls = []

        def materialize(stage, history, fixed):
            assert not history and fixed == doc["fixed_inputs"]
            calls.append(stage["id"])
            return dict(profile="qwen-text", input_sha256=digest(1), plan_sha256=digest(2),
                        native_operation_sha256=digest(3), native_approval_sha256=digest(4), mount_sha256=digest(5))

        def reopen():
            book = ledger.DerivedLedger(state, doc, permission, approved_manifest=digest(doc),
                                        approved_permission=pin, custody_sha256=batch.parameters["custody"],
                                        materialize=materialize, verify_result=None)
            return registry.SessionIssuer(book, operations, permission_sha256=pin,
                                          issuer_sha256=digest(batch.plan[0]))

        def emit(slot, issued, reserved):
            supply._store(state / "publication.json", {"slot": slot, "issued": issued, "reserved": reserved})

        prior = reopen().advance(emit)
        assert reopen().advance(emit) == prior and calls == ["qwen-e0"]
        reopen().revoke(digest("cierre"))
        with pytest.raises(Denied, match="REVOKED"):
            reopen().advance(emit)
        assert calls == ["qwen-e0"]


def test_batch_only_reconciles_matching_rankings(batch, tmp_path, monkeypatch):
    # En el test los roles escriben con el UID local. Las comprobaciones de fichero siguen activas.
    reader = supply.bounded_file
    monkeypatch.setattr(supply, "bounded_file", lambda p, uid, **kw: reader(p, os.geteuid(), **kw))
    order = [str(i) for i in range(50)]
    for index, (sid, doc) in enumerate(list(batch.plans.items())[:8]):
        start = sealed(_run_identity(batch.final, index))
        state = tmp_path / sid
        state.mkdir()
        top = dict(session_id=sid, variant=doc["variant"], top10=[dict(candidate_id=i) for i in order[:10]])
        supply._store(state / "top10.json", top)
        path = state / "terminal.json"
        original = dict(status="succeeded", error=None, start_sha256=start["sha256"], result=dict(final_order=order))

        def closure(data):
            path.write_bytes(supply.canonical_bytes(sealed(data)))
            return supply.settlement(path, start, state, batch.plan[2][sid], sid)

        marker = closure(original)
        assert marker["top10"] == digest(top) and marker["terminal"] == sealed(original)["sha256"]
        assert closure(dict(original, status="failed", result=None)) is None
        with pytest.raises(Denied):
            closure(dict(original, result=dict(final_order=order[::-1])))
        with pytest.raises(Denied):
            closure(dict(original, start_sha256=digest(99)))


def test_ordered_reopen_before_next_row_and_after_lost_marker(batch, tmp_path, monkeypatch):
    from src.tfg_phase0 import pgx_observer_dispatch as grants
    from src.tfg_phase0.factorial_execution import _paths

    root, queue, ops = tmp_path / "root", protected(tmp_path / "queue"), protected(tmp_path / "ops")
    root.mkdir(mode=0o700)
    reader = supply.bounded_file
    monkeypatch.setattr(supply, "bounded_file", lambda p, uid, **kw: reader(p, os.geteuid(), **kw))

    def workspace(path, *, public=False):
        if public:
            return protected(path)
        path.mkdir(mode=0o700, exist_ok=True)
        return path

    monkeypatch.setattr(supply, "_workspace", workspace)
    monkeypatch.setattr(supply, "service_settings", lambda *args: (
        dict(inboxes=str(queue), grants=str(ops)), dict(derived_operations=str(ops))))
    monkeypatch.setattr(grants, "publish_observer_budget", lambda *args, **kw: None)
    monkeypatch.setattr(supply, "session_spec", lambda *args: args[-3])
    supply._store(root / "observer.manifest.json", batch.obs)
    supply._store(root / "observer.budget.json", {})
    supply._store(root / "approval.json", batch.approval)
    directory = Path(batch.final["runtime"]["execution_directory"])
    first, second = list(batch.plans)[:2]
    attempts = []
    for index in range(2):
        start, _ = _paths(directory, index)
        start.parent.mkdir(parents=True)
        supply._store(start, sealed(_run_identity(batch.final, index)))

    def supply_row(doc, *, check_campaign, **kw):
        sid = doc["session_id"]
        attempts.append(sid)
        check_campaign("qwen-e0")
        if sid == second:
            return dict(status="WINDOW_CLOSED")
        start, end = _paths(directory, 0)
        order = [str(i) for i in range(50)]
        supply._store(root / sid / "top10.json", dict(session_id=sid, variant=doc["variant"],
                                                       top10=[dict(candidate_id=k) for k in order[:10]]))
        supply._store(end, sealed(dict(status="succeeded", start_sha256=json.loads(start.read_bytes())["sha256"],
                                       error=None, result=dict(final_order=order))))
        check_campaign("handoff")
        with pytest.raises(Denied, match="TERMINAL_ALREADY_PRESENT"):
            check_campaign("qwen-e0")
        return dict(status="SETTLED")

    monkeypatch.setattr(publisher, "supply", supply_row)
    original = supply._store
    lost = queue / first / "settled.json"

    def interrupt(path, data):
        if path == lost:
            raise InterruptedError
        original(path, data)

    def advance():
        return supply.supply_next(root, batch.final, batch.channels, batch.obs, batch.plan, digest(batch.approval))

    monkeypatch.setattr(supply, "_store", interrupt)
    with pytest.raises(InterruptedError):
        advance()
    assert attempts == [first] and not lost.exists()
    monkeypatch.setattr(supply, "_store", original)
    assert advance() == {"status": "WINDOW_CLOSED", "settled": 1}
    assert attempts == [first, second] and lost.read_bytes() == (root / first / "settled.json").read_bytes()
    assert not (queue / "002.json").exists()
    table = batch.channels["authority_sha256"]
    server = SimpleNamespace(registry=registry.OperationalRegistry(
        None, ops, publisher_uid=os.geteuid(), authority_sha256=table))
    calls = []

    def veto(dispatcher, **kw):
        calls.append(kw["document"]["session_id"])
        return dict(status="TERMINAL_VETO")

    monkeypatch.setattr(producer, "consume_session", veto)
    status = producer.follow_campaign(server, queue, tmp_path, worker=None, outbox=None, mounts=object(),
                                      config={purpose.GPU_WINDOW: batch.approval}, wait=pytest.fail)
    assert status == {"status": "TERMINAL_VETO", "settled": 1} and calls == [second]
    def end_during_wait(doc, *, check_campaign, **kw):
        assert doc["session_id"] == second
        attempts.append(second)
        start, end = _paths(directory, 1)
        supply._store(end, sealed(dict(status="failed", start_sha256=json.loads(start.read_bytes())["sha256"],
                                       error="unverified", result=None)))
        check_campaign(None)
        pytest.fail("No debe reabrirse la reserva")

    monkeypatch.setattr(publisher, "supply", end_during_wait)
    for _ in range(2):
        assert advance() == {"status": "RECONCILE_TERMINAL", "settled": 1}
        assert not (queue / "002.json").exists()
    (ops / (table + ".revoked")).touch()
    with pytest.raises(Denied, match="REVOKED"):
        advance()
    assert attempts == [first, second, second]


def test_service_delegation_fixes_paths_without_self_reference(campaign):
    settings = dict(launcher="/launcher", supervisor="/supervisor")
    supervisor = {purpose.GPU_WINDOW: {"scope_sha256": digest(1), "expires_at": "fixture"}, "socket": "/socket"}
    seal = supply.services_seal(settings, supervisor, {})
    bound = {**supervisor, purpose.GPU_WINDOW: {"scope_sha256": digest(2), "expires_at": "fixture"}}
    assert supply.services_seal(settings, bound, dict(derivation_authority_sha256=digest(2))) == seal
    assert supply.services_seal(settings, dict(bound, socket="/moved"), {}) != seal


def test_broker_checks_both_window_and_session_for_text_and_vlm(tmp_path, batch):
    from src.tfg_phase0 import pgx_supervisor_broker as broker

    ops = protected(tmp_path / "ops")
    aggregate = batch.channels["authority_sha256"]
    supply._store(ops / (aggregate + ".campaign.json"), batch.plan[2])
    book = registry.OperationalRegistry(None, ops, publisher_uid=os.geteuid(), authority_sha256=aggregate)
    window = SimpleNamespace(scope_sha256=aggregate)
    settings = dict(launcher_socket=str(tmp_path / "launcher"), inventory_socket=str(tmp_path / "inventory"),
                    launcher_uid=os.geteuid()+1, inventory_uid=os.geteuid()+1)
    factory = broker.brokered_port_factory(settings, object(), SimpleNamespace(shared=window), registry=book)
    sid = next(k for k, v in batch.plans.items() if v["variant"] == "V08")
    primary = batch.plan[2][sid]
    visual = digest("visual")
    supply._store(ops / (primary + ".visual.json"), dict(primary=primary, session_id=sid, visual=visual))
    text = dict(component="qwen", session_id="dq-iterative-"+sid, operation_id=str(uuid4()))
    payload = dict(batch_sha256=digest(11), parent_operation_id=str(uuid4()), operation_input_sha256=digest(13))
    batch_op = dict(component="qwen3_vl_final", session_id="dq-iterative-"+sid, stage="E3", input=payload,
                    operation_id=visual_operation_id(payload["batch_sha256"]))
    for name, request, permission in (("qwen-text", text, primary), ("vlm-batch", batch_op, visual)):
        doc = dict(profile=name, session_id=sid, native_operation_sha256=digest(request))

        def port(grant):
            return factory(SimpleNamespace, digest(doc), dict(scope=doc, approval=dict(authority_sha256=grant)), request)

        assert port(permission).launcher.native_id == request["operation_id"]
        for wrong in {primary, visual, aggregate, digest("other")} - {permission}:
            with pytest.raises(Denied, match="GPU_PERMISSION"):
                port(wrong)
        window.scope_sha256 = permission
        with pytest.raises(Denied, match="GPU_PERMISSION"):
            port(permission)
        window.scope_sha256 = aggregate


def test_text_projection_grant_replay_and_revocation(campaign, tmp_path, monkeypatch):
    """Solo se sustituyen los UID de los roles, la cuota y la selección del modelo."""
    from unittest.mock import Mock
    from scripts import run_factorial_observer as service
    from src.tfg_phase0 import pgx_observer_dispatch as grants, pgx_observer_session as session

    source = tmp_path / "source"
    source.mkdir(mode=0o700)
    (source / "dossiers").mkdir()
    config = dict(model=witness.OBSERVER_MODEL, max_calls=600, timeout_seconds=60, max_images=1,
                  max_image_bytes=4096, cli_sha256=digest("fixture"), cli_version="test",
                  partition="independent_evaluation", runner_uid=994)
    index = {}
    for i in range(50):
        key = f"example-{i}"
        path = source / f"{key}.jpg"
        path.write_bytes(b"private-sentinel")
        doc = dict(query_id=key, description=f"Veo una puerta de madera en una fachada. Vista {i}.",
                   orientation_degrees=None,
                   observer_reference=dict(latitude=i, longitude=0, accuracy_m=10, source="private", date="2025-01-01"),
                   evidence=[dict(id="p1", kind="photo", path=path.name, source="private", date="2025-01-01",
                                  sha256=profile.file_sha(path), authorized_for_codex=True)],
                   statements=[dict(id="s1", literal="La puerta es azul.", evidence_ids=["p1"], verified_by="private")])
        dossier = source / "dossiers" / (key + ".json")
        dossier.write_bytes(supply.canonical_bytes(doc))
        index[key] = profile.file_sha(dossier)
    (source / "index.json").write_bytes(supply.canonical_bytes(index))
    destination = tmp_path / "projection"
    box = protected(tmp_path / "grants")
    # El directorio privado y las lecturas pertenecen al UID del test.
    original_stat = Path.stat

    def observer_stat(path, *args, **kwargs):
        info = original_stat(path, *args, **kwargs)
        if path in {source, destination}:
            return SimpleNamespace(st_mode=info.st_mode, st_uid=995)
        return info

    with monkeypatch.context() as change:
        change.setattr(Path, "stat", observer_stat)
        for module in (witness, session):
            fake = Mock(wraps=os)
            fake.geteuid.return_value = 995
            change.setattr(module, "os", fake)
        original = witness.ObservationArchive(source, config, service.forbidden_generation)
        receipt = service.project(original, destination)
        archive = service.CampaignTextArchive(destination, config, receipt, box, os.geteuid())
        endpoint = archive.session()
    profile.check_observer(sealed(dict(verify(endpoint.manifest), grant_publisher_uid=0)))
    for path in destination.rglob("*"):
        if path.is_file():
            assert not any(b in path.read_bytes() for b in (b"private", b"observer_reference", b"latitude", b".jpg"))
    calls = []

    def choose(context, images):
        assert not images and set(context) == {"description", "orientation_degrees", "prior_turns", "current_questions",
                                              "statements", "evidence_dates_by_statement"}
        calls.append(context)
        return {"selected": ["s1"], "unconfirmed": []}, None

    archive.generate = choose
    archive.check_budget = lambda **kw: None
    request = dict(query_id=key, description=doc["description"], prior_turns=[],
                   question=dict(round=1, question="¿De qué color es la puerta?", clarifications=[]))
    released = dict(status=trajectory.ADMIT, output_sha256=digest(request["question"]), native_terminal_sha256=digest(8))
    deadline = (datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat()

    def authorize():
        sid = str(uuid4())
        permission = dict(approved=True, session_id=sid, expires_at=deadline)
        op = dict(session_id=sid, slot_id="observer-q1", authorization_sha256=digest(permission),
                  ordered_parent_receipt_sha256s=[digest(released)], budget=dict(max_clarifications=0),
                  input_sha256=digest(request))
        return grants.authorize_question(box, op, released, approval=permission, request=request,
                                         observer_sha256=endpoint.manifest["sha256"], expires_at=deadline)

    # El socket es real y solo escucha dentro del directorio privado del test.
    # Se proyecta el único UID local a los dos roles tras leer SO_PEERCRED.
    from concurrent.futures import ThreadPoolExecutor
    from tempfile import TemporaryDirectory
    from threading import Event, current_thread
    from backend.atlas_api import dialogue_pgx as api

    local_uid, caller = os.geteuid(), current_thread()
    peer = witness.peer_uid

    def role(connection):
        assert peer(connection) == local_uid
        return 995 if current_thread() is caller else 994

    started = Event()
    hosts = []

    class LocalServer(witness.UnixStreamServer):
        def serve_forever(self):
            hosts.append(self)
            started.set()
            return super().serve_forever(poll_interval=0.01)

    runner = Mock(wraps=os)
    runner.geteuid.side_effect = lambda: 994 if current_thread() is caller else local_uid
    monkeypatch.setattr(api, "os", runner)
    monkeypatch.setattr(witness, "os", runner)
    monkeypatch.setattr(witness, "peer_uid", role)
    monkeypatch.setattr(witness, "UnixStreamServer", LocalServer)
    envelopes = protected(tmp_path / "envelopes")
    authorities = {}
    link = api.PGXQuestionBinding(envelopes, publisher_uid=local_uid, authority_for=authorities.__getitem__)

    def released_envelope(grant):
        sid = grant["session_id"]
        authorities[sid] = grant["authorization_sha256"]
        proof = sealed(dict(status="SUCCEEDED", operation_sha256=digest(7), terminal_sha256=digest(8),
                            reservation_sha256=digest(9), release_sha256=digest(10), output_sha256=digest(11)))
        closed = dict(released=True, status="SUCCEEDED", telemetry=dict(supervisor_terminal=proof,
                      pgx_authority_sha256=authorities[sid]))
        state = dict(id=sid, workers=[dict(operation=dict(stage="question", round=0), terminal=closed)])
        supply._store(envelopes / f"{sid}-observer-q1.json", grant)
        assert link(state, request) == grant
        return link.released_envelope(state, request)

    with TemporaryDirectory() as folder, ThreadPoolExecutor(max_workers=1) as pool:
        address = Path(folder) / "observer.sock"
        task = pool.submit(witness.serve, address, endpoint)
        assert started.wait(5)
        try:
            client = session.SessionObserverClient(address, endpoint.manifest)
            cohort = [json.loads((source / "dossiers" / (name + ".json")).read_bytes()) for name in index]
            client.check([dict(location_id=row["query_id"], description=row["description"]) for row in cohort])
            first = released_envelope(authorize())
            value = client.respond(first)
            assert value["answer"] == "La puerta es azul." and value["cached"] is False
            first_check = archive.cache / (session.operation_sha256(first) + ".checked.json")
            original_check = first_check.read_bytes()
            assert client.respond(first)["cached"] is True
            assert first_check.read_bytes() == original_check
            with pytest.raises(witness.ObserverFailure, match="NOT_AUTHORIZED"):
                client.respond(dict(first, session_id=str(uuid4())))
            second = released_envelope(authorize())
            assert client.respond(second)["cached"] is True and len(calls) == 1
            from src.tfg_phase0.observer_custody_review import verify_campaign_check
            for exchange in (first, second):
                key = session.operation_sha256(exchange)
                proof = witness.private_read(archive.cache / (key + ".checked.json"))
                verify_campaign_check(proof, witness.private_read(box / (key + ".json")))
            assert len(list(archive.cache.glob("*.checked.json"))) == 2
            (box / (second["authorization_sha256"] + ".revoked")).touch()
            with pytest.raises(witness.ObserverFailure, match="NOT_AUTHORIZED"):
                client.respond(second)
            assert len(calls) == 1 and len(list(archive.cache.glob("*.released.json"))) == 2
        finally:
            hosts[0].shutdown()
            task.result(timeout=5)
        assert not address.exists()


def test_released_veto_does_not_count_as_success_or_allow_replacing_receipts(batch, tmp_path, monkeypatch):
    state = tmp_path / "ledger"
    state.mkdir(mode=0o700)
    ops = protected(tmp_path / "operations")
    sid, doc = next(iter(batch.plans.items()))
    permission = supply._permission_fields(doc, batch.plan[0])
    pin = digest(permission)
    start = sealed(_run_identity(batch.final, 0))

    def inputs(*args):
        return dict(profile="qwen-text", input_sha256=digest(1), plan_sha256=digest(2),
                    native_operation_sha256=digest(3), native_approval_sha256=digest(4), mount_sha256=digest(5))

    book = ledger.DerivedLedger(state, doc, permission, approved_manifest=digest(doc),
                                approved_permission=pin, custody_sha256=batch.parameters["custody"],
                                materialize=inputs, verify_result=None)
    slot = "qwen-e0"
    issued = book.issue(slot)
    reserved = book.reserve(slot, issued["sha256"])
    closure = scope.terminal(issued["operation"], status=trajectory.VETO, output_sha256=digest(6),
                             validated_decision_sha256=digest(7), native_terminal_sha256=digest(8),
                             release_sha256=digest(9))
    _, _, path = book._files(slot)
    book._write(path, dict(terminal=closure, reservation_sha256=reserved["sha256"]))
    reader = supply.bounded_file
    monkeypatch.setattr(publisher, "_ledger", lambda *args: book)
    monkeypatch.setattr(supply, "bounded_file", lambda p, uid, **kw: reader(p, os.geteuid(), **kw))
    spec = dict(config=dict(operations=ops, approved_permission=pin), issuer_sha256=digest(batch.plan[0]))
    failure = dict(status=trajectory.VETO, slot=slot)
    terminal = tmp_path / "terminal.json"
    supply._store(terminal, sealed(dict(start_sha256=start["sha256"], status="failed", result=None,
                                        error={"code": "PGX_TERMINAL_VETO"}, diagnostic=dict(session_id=sid))))
    assert supply.settlement(terminal, start, state, pin, sid) is None
    supply.released_stop(state, doc, pin, start, spec, failure)
    marker = supply.settlement(terminal, start, state, pin, sid)
    assert "failed" in marker and "top10" not in marker
    path.write_bytes(supply.canonical_bytes(sealed(dict(terminal=closure, reservation_sha256=digest(23)))))
    with pytest.raises(Denied):
        supply.settlement(terminal, start, state, pin, sid)


def test_custodian_inspection_is_read_only_and_projection_is_not_an_order(batch, tmp_path, monkeypatch):
    from unittest.mock import Mock
    from src.tfg_phase0.development_dialogue_profile import ENVIRONMENT
    from src.tfg_phase0.expansion_profile import MADRID_PROFILE_SHA256

    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    params = {k: batch.parameters[k] for k in ("operator_root", "authority", "starts_at", "expires_at")}
    observer = batch.obs
    budget = sealed(dict(contract="atlas-observer-included-only/v1", observer_sha256=observer["parent_sha256"],
                         maximum_calls=600, confirmed_at=params["starts_at"], expires_at=params["expires_at"],
                         additional_spend_allowed=False, proof_sha256=digest(87)))
    channels = {k: v for k, v in batch.channels.items() if k not in {"session_authorities", "authority_sha256"}}
    services = {k: str(root / k) for k in ("supervisor", "launcher", "mounts", "inboxes", "grants", "release_cache")}
    text, dq = dict(python="fixture-text"), dict(python="fixture-dq")
    ctrl = dict(qwen=dict(checkpoint=str(root / "checkpoint"), runtime=digest(text), prefill=256, files=digest(1)),
                ct2l=digest(2))
    window = {purpose.GPU_WINDOW: dict(starts_at=params["starts_at"], expires_at=params["expires_at"])}
    originals = {"observer.budget.json": budget, "observer.manifest.json": observer, "services.json": services,
                 "supervisor": dict(window, custody_receipt=str(root / "custody"), qwen_text_prefill_mlp_tokens=256,
                                    broker=dict(launcher_uid=0, launcher_socket=str(root / "launcher.sock")),
                                    refinement=dict(quality_gate=str(root / "gate"),
                                                    quality_gate_sha256=sha256(b"{}\n").hexdigest())),
                 "launcher": dict(socket=str(root / "launcher.sock")), "gate": {},
                 "control-assets.json": ctrl, "dialogue-assets.json": dict(ctrl, views={}, review_files={}, dq_runtime=dq),
                 "text.json": text, "dq.json": dq,
                 "channels.json": channels, "custody": {}, "mounts": {}, "template.json": TEMPLATE,
                 "parameters.json": params}
    for path, data in originals.items():
        supply._store(root / path, data)
    rt = batch.proposal["runtime"].copy()
    rt["profile_sha256"] = MADRID_PROFILE_SHA256
    rt["refinement_source_sha256"] = {"src/tfg_phase0/visual_quality_gate.py": profile.file_sha(root / "gate")}
    rt["runtime_environment"] = dict(ENVIRONMENT, ATLAS_DIALOGUE_NATIVE_ROOT=str(supply.ROOT),
                                      ATLAS_INTERACTIVE_REFINEMENT_SOURCE=str(supply.ROOT),
                                      ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256=rt["photo_exclusion_sha256"],
                                      ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS="256", ATLAS_DQ_COMPACT_HISTORY="true",
                                      ATLAS_QWEN_TEXT_RUNTIME=str(root / "text.json"),
                                      ATLAS_QWEN_TEXT_RUNTIME_SHA256=profile.file_sha(root / "text.json"),
                                      ATLAS_DQ_INDEPENDENT_RUNTIME=str(root / "dq.json"),
                                      ATLAS_DQ_INDEPENDENT_RUNTIME_SHA256=profile.file_sha(root / "dq.json"))
    rt["dialogue_continuation_policy"] = runtime.PARTIAL_POLICY
    delivered = supply.ROOT / profile.PROFILE
    if delivered.is_file():
        rt["dialogue_campaign_profile"] = json.loads(delivered.read_bytes())
        rt["dialogue_campaign_sha256"] = profile.file_sha(delivered)
    else:
        monkeypatch.setattr(supply, "read_campaign_profile", lambda *a, **kw: rt["dialogue_campaign_profile"])
    runtime.finalize_json_atomic(output_path=root / "proposal.json", document=sealed(dict(verify(batch.proposal), runtime=rt)))
    if os.getuid() != 0:
        with pytest.raises(Denied):
            supply.run(root, project=True, expected=None, inspect=True)

    # La copia local no suplanta credenciales reales. El lector conserva permisos y límites de archivo.
    reader = supply.bounded_file
    monkeypatch.setattr(supply, "bounded_file", lambda p, uid, **kw: reader(p, os.geteuid(), **kw))
    ids = Mock(wraps=os)
    ids.getuid.return_value = ids.geteuid.return_value = 0
    monkeypatch.setattr(supply, "os", ids)
    stat = Path.stat

    def own(path, *args, **kwargs):
        info = stat(path, *args, **kwargs)
        return SimpleNamespace(st_mode=info.st_mode, st_uid=0) if path == root else info

    monkeypatch.setattr(Path, "stat", own)
    before = set(root.iterdir())
    projection = supply.run(root, project=True, expected=None, inspect=True)
    assert projection["projected"] == 400 and not projection["permissions_written"]
    assert before == set(root.iterdir())
    pin = projection["delegation_sha256"]
    bindings = supply.issuer_environment(rt["runtime_environment"], ctrl, originals["dialogue-assets.json"])
    assert bindings["ATLAS_QWEN_MODEL_PATH"] == ctrl["qwen"]["checkpoint"]
    assert bindings["ATLAS_QWEN_TEXT_RUNTIME"] == str(root / "text.json")
    original = (root / "supervisor").read_bytes()
    for changed in (dict(qwen_text_prefill_mlp_tokens=None),
                    dict(broker=dict(launcher_uid=0, launcher_socket=str(root / "elsewhere.sock")))):
        (root / "supervisor").write_text(json.dumps(dict(originals["supervisor"], **changed)))
        with pytest.raises(Denied):
            supply.run(root, project=True, expected=None, inspect=True)
    (root / "supervisor").write_bytes(original)
    for path in (root / "text.json", root / "dq.json", root / "gate"):
        raw = path.read_bytes()
        path.write_bytes(raw + b" ")
        with pytest.raises(Denied):
            supply.run(root, project=True, expected=pin)
        path.write_bytes(raw)
    (root / "mounts").write_bytes(b"changed")
    with pytest.raises(Denied):
        supply.run(root, project=True, expected=pin)
    assert not (root / "runtime.json").exists()
    (root / "mounts").write_bytes(supply.canonical_bytes({}) + b"\n")
    receipt = supply.run(root, project=True, expected=pin)
    assert receipt == supply.run(root, project=True, expected=pin)
    assert receipt["permissions_written"] == 0
    bound = json.loads((root / "runtime.json").read_bytes())
    assert len(bound["session_authorities"]) == 400 and bound["authority_sha256"] == receipt["authority_sha256"]
    assert set(bound) == channels.keys() | {"session_authorities", "authority_sha256"}
    assert not (root / "approval.json").exists() and not (root / "inboxes").exists()


def test_reject_supplementary_photo_metadata_before_plan_and_replay(campaign, tmp_path, monkeypatch):
    from src.tfg_phase0.expansion_profile import REGIONS

    reader = profile.bounded_file
    monkeypatch.setattr(profile, "bounded_file", lambda p, uid, **kw: reader(p, os.geteuid(), **kw))
    inventory = [tmp_path / f"{region}-metadata.json" for region in REGIONS]
    for path in inventory:
        path.write_text("[]")
    profile.check_inventory(tmp_path)
    for path in inventory:
        path.write_text('[{"image_id":"1"}]')
        with pytest.raises(Denied, match="PGX_PHOTO_POOL_DIVERGENT"):
            profile.check_inventory(tmp_path)
        path.write_text("[]")
    inventory[0].unlink()
    inventory[0].symlink_to(inventory[1])
    with pytest.raises(OSError):
        profile.check_inventory(tmp_path)


@pytest.mark.parametrize("rounds", range(3))
@pytest.mark.parametrize("with_review", [True, False])
def test_three_semantic_rejections_preserve_only_the_last_released_ranking(batch, rounds, with_review, monkeypatch):
    from runpy import run_path
    from scripts import pgx_session_supply as flow
    from backend.atlas_api.dialogue_sessions import partial_dialogue_receipt
    from src.tfg_phase0 import dq_recovery_policy as policy
    from src.tfg_phase0.dialogue_continuity import PARTIAL_POLICY, PARTIAL_STOP

    doc = next(d for d in batch.plans.values() if d["variant"] == "V05")
    exhausted = rounds + 1
    reject = "review" if with_review else "dq"
    rejected = [f"{reject}-a{i}-q{exhausted}" for i in range(1, 4)]
    statuses = {s: trajectory.REJECT for s in rejected}
    stages = list(trajectory.follows(doc, lambda key: statuses.get(key, trajectory.ADMIT)))
    assert stages[-1] == dict(id="handoff", kind="handoff",
                              requires=[f"ct2l-e{rounds}", f"qwen-e{rounds}", f"panel-q{exhausted}", *rejected])
    assert len([s for s in stages if s["kind"] == "observer"]) == rounds
    assert len([s for s in stages if s["kind"] == "ct2l"]) == rounds + 1
    veto = {**statuses, rejected[-1]: trajectory.VETO}
    assert list(trajectory.follows(doc, lambda key: veto.get(key, trajectory.ADMIT)))[-1]["id"] == rejected[-1]
    memory = {**statuses, f"dq-a3-q{exhausted}": trajectory.MEMORY}
    with pytest.raises(Denied, match="ATTEMPTS_EXHAUSTED"):
        list(trajectory.follows(doc, lambda key: memory.get(key, trajectory.ADMIT)))

    if not (supply.ROOT / profile.PROFILE).is_file():
        # El controlador previo consultaba estas constantes. La entrega v11 lee el límite de la sesión.
        monkeypatch.setattr(policy, "FLEXIBLE_VERSIONS", (*policy.FLEXIBLE_VERSIONS, trajectory.VERSION))
        monkeypatch.setattr(policy, "MAX_GENERATIONS", 3)
    state, history = run_path(str(HERE / "test_pgx_session_supply.py"))["example_dialogue"]()
    for name in ("rankings", "queries", "panels"):
        del state[name][rounds+1:]
    del state["turns"][rounds:]
    end = next(i for i, h in enumerate(history) if h["operation"]["slot_id"] == f"observer-q{exhausted}")
    del history[end:]
    state.update(round=rounds, text_state=rounds, stop_code=PARTIAL_STOP, dialogue_continuation_policy=PARTIAL_POLICY,
                 question_maximum_attempts=3, question_policy=trajectory.VERSION, question_recoveries={str(rounds): []})
    state["queries"][-1]["status"] = "READY_FOR_CT2L"
    history[-2]["terminal"]["output_sha256"] = digest(state["rankings"][-1])
    state["final_ranking"].update(round=rounds, text=f"text {rounds}")
    for i in range(1, 4):
        op = dict(session_id=state["id"], operation_id=str(uuid4()), stage="question", round=rounds, input_sha256=digest(i))
        proof = dict(terminal_sha256=digest([i, 1]), release_sha256=digest([i, 2]))
        native = dict(**op, released=True, status="SUCCEEDED", telemetry=dict(supervisor_terminal=proof))
        assessment = dict(level="C", reasons=["nonredundant"])
        record = dict(operation=op, terminal=native, status="SUCCEEDED", question_admission=assessment,
                      question_review=dict(status="REJECTED", release_pair_sha256=digest([i, 3])))
        state["question_recoveries"][str(rounds)].append(dict(category="semantic", code="INVALID_QUESTION", attempt=record))
        suffix = f"a{i}-q{exhausted}"
        history.append(dict(operation=dict(slot_id="dq-"+suffix, input_sha256=digest(i)),
                            terminal=dict(status=trajectory.ADMIT if with_review else trajectory.REJECT,
                                          native_terminal_sha256=proof["terminal_sha256"], release_sha256=proof["release_sha256"])))
        if with_review:
            history.append(dict(operation=dict(slot_id="review-"+suffix),
                                terminal=dict(status=trajectory.REJECT, validated_decision_sha256=digest(assessment))))
    receipt = state["dialogue_continuation"] = partial_dialogue_receipt(state)
    assert receipt and len(receipt["attempts"]) == 3
    handoff = state["refinement_handoff"]
    handoff["provenance"].update(stop_code=PARTIAL_STOP, dialogue_continuation=receipt)
    handoff["refinement_result"].update(reviewed_text_blocks=rounds, final_stage=f"E{rounds}",
                                        cartographic_description=f"text {rounds}",
                                        human_questions=[r["question"] for r in state["turns"]],
                                        human_answers=[r["answer"] for r in state["turns"]])
    result = flow.completed_handoff(state, history)
    assert result["completed_rounds"] == rounds and result["continuation_sha256"] == digest(receipt)
    assert result["top10"] == state["final_ranking"]["results"]
    history[-1]["terminal"]["status"] = trajectory.VETO
    with pytest.raises(Denied):
        flow.completed_handoff(state, history)
    history[-1]["terminal"]["status"] = trajectory.REJECT
    state["question_recoveries"][str(rounds)][-1]["attempt"]["terminal"]["released"] = False
    with pytest.raises(Denied):
        flow.completed_handoff(state, history)


def test_exterior_panel_requires_the_current_pool_and_receipt(campaign, tmp_path, monkeypatch):
    import sys
    from scripts import pgx_session_supply as flow

    if (supply.ROOT / "scripts/pgx_exterior.py").is_file():
        from scripts import pgx_exterior as exterior
    else:
        from scripts import personal_8080_case as exterior
        monkeypatch.setitem(sys.modules, "scripts.pgx_exterior", exterior)
    reader = profile.bounded_file
    monkeypatch.setattr(profile, "bounded_file", lambda p, uid, **kw: reader(p, os.geteuid(), **kw))
    source = digest("original")
    folder = tmp_path / "operations/panels" / digest("panel")
    folder.mkdir(parents=True, mode=0o700)
    jpeg = b"fixture"
    (folder / "I2.jpg").write_bytes(jpeg)
    pin = sha256(jpeg).hexdigest()
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    manifest = tmp_path / "manifest.json"
    pool = tmp_path / "pool.json"
    catalogue = tmp_path / "actas-exterior-1412.json"
    supply._store(catalogue, dict(schema="exterior-jpeg-v1", approved={pin:[digest("receipt")]}))
    monkeypatch.setattr(exterior, "EXTERIOR_SHA256", profile.file_sha(catalogue))
    supply._store(pool, dict(photos=[dict(image_id="123", sha256=source)], exclusion_sha256=digest(15)))
    supply._store(manifest, dict(runtime=dict(runtime_environment=dict(ATLAS_EXPANSION_PHOTO_INVENTORY=str(tmp_path)),
                  closed_photo_pool_sha256=profile.file_sha(pool), photo_exclusion_sha256=digest(15))))
    owner = dict(sessions=str(tmp_path / "sessions"), runner_uid=os.geteuid(), campaign_manifest=str(manifest),
                 assets=dict(views={pin:source}))
    image = dict(rank=2, logical_path="I2.jpg", source="mapillary", image_id="123", sha256=pin,
                 source_sha256=source, size_bytes=len(jpeg))

    def publish(row):
        flow.panel_images(owner, dict(media_directory=str(folder), images=[row]), inbox, "panel-q1")

    for other in (dict(image_id="999"), dict(source_sha256=digest(16)), dict(sha256=digest(17))):
        # Incluso si la tabla local se equivocase de inventario, custodia no entrega el JPEG.
        item = dict(image, **other)
        owner["assets"]["views"][item["sha256"]] = item["source_sha256"]
        with pytest.raises(Denied, match="PGX_PHOTO_POOL_DIVERGENT"):
            publish(item)
    assert not list(inbox.iterdir())
    owner["assets"]["views"] = {pin:source}
    original = pool.read_bytes()
    pool.write_bytes(original + b" ")
    with pytest.raises(Denied, match="PGX_PHOTO_POOL_DIVERGENT"):
        publish(image)
    pool.write_bytes(original)
    publish(image)
    assert (inbox / "panel-q1.I2.jpg").read_bytes() == jpeg
    catalogue.write_bytes(b"{}")
    with pytest.raises(ValueError):
        publish(image)


def test_campaign_rejects_catalogue_fallback_or_reconstructed_question(campaign):
    payload = {"question_recovery": {"version": trajectory.VERSION, "retry": "semantic"}}
    check = publisher.require_generated_question
    for record in ({}, {"question_origin": "dq_generated"}, {"question_origin": "dq_generated_guided"}):
        check(payload, record)
    for record in ({"question_origin": "dq_selected"}, {"question_origin": "deterministic_fallback"},
                   {"selection_candidates": {}}, {"fallback": True},
                   {"terminal": {"telemetry": {"literal_main_recovery": {"projection": "x"}}}}):
        with pytest.raises(Denied, match="ORIGIN"):
            check(payload, record)
    for recovery in ({}, dict(payload["question_recovery"], contingency=True)):
        with pytest.raises(Denied, match="ORIGIN"):
            check({"question_recovery": recovery}, {})


def test_third_campaign_attempt_still_calls_generator():
    # Ejercitar el controlador ya materializado. El árbol fuente conserva el de desarrollo.
    if not purpose.CAMPAIGN:
        pytest.skip("Ejecutar sobre la copia materializada de campaña")
    from backend.atlas_api.dialogue_sessions import DialogueSessions

    captured = []

    def validated(session, event, request):
        captured.append(request["question_recovery"])
        return "¿De qué color es el muro?", []

    runner = SimpleNamespace(validated_question=validated)
    rejections = [dict(category="semantic", attempt={}) for _ in range(2)]
    state = dict(question_policy=trajectory.VERSION, question_maximum_attempts=3, round=0,
                 question_recoveries={"0": rejections}, workers=[{}])
    DialogueSessions.generate_question(runner, state, None, dict(original="Veo un muro.", history=[]))
    assert len(captured) == 1 and "contingency" not in captured[0]
    assert state["workers"][-1]["question_origin"] == "dq_generated_guided"


@pytest.mark.parametrize("text", ["C01", "R25", "eval-centro-short-01", "Top-10", "ID: 82", "V08",
                                  "I2", "Mapillary", "Ｃ０１", "C\u200b01", "40.41234"])
def test_no_identifiers_in_campaign_text(text):
    from scripts import run_factorial_observer as service

    with pytest.raises(ValueError):
        service.campaign_text("Veo " + text)
    archive = service.CampaignTextArchive.__new__(service.CampaignTextArchive)
    with pytest.raises(ValueError):
        archive.answer(dict(prior_turns=[], question=dict(question=text, clarifications=[])))


def test_only_statements_bound_to_authorized_views_are_projected(tmp_path):
    from scripts import run_factorial_observer as service

    doc = dict(description="Veo un muro.", evidence=[
        dict(id="a", kind="photo", authorized_for_codex=True), dict(id="b", kind="field_record")],
        statements=[dict(literal="Veo una puerta azul.", evidence_ids=["a"])])
    service.check_visual_support(doc)
    source = SimpleNamespace(production=True, root=tmp_path / "source", documents={"sample": doc})
    for change in (dict(evidence_ids=["b"]), dict(evidence_ids=["unlinked"]), dict(literal="Top 10")):
        doc["statements"][0] = dict(literal="Veo una puerta azul.", evidence_ids=["a"]) | change
        with pytest.raises(ValueError):
            service.project(source, tmp_path / "out")
        assert not (tmp_path / "out").exists()
