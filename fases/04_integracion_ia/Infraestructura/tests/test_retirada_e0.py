"""Reanudación de la retirada de E0 entre los dos registros de Atlas, sin servicios."""

from importlib import import_module
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_operational_registry import SessionIssuer

infra = "fases.04_integracion_ia.Infraestructura."
session = import_module(infra + "sesion_exterior_pgx")
installer = import_module(infra + "instalar_supervisor_operativo")


@pytest.fixture
def expediente(tmp_path, monkeypatch):
    monkeypatch.setattr(session, "ROOT", tmp_path)
    home = tmp_path / ("v05-" + "a" * 32)
    base = tmp_path / "base"
    ops, grants = (base / "pgx" / name for name in ("operations", "grants"))
    for directory in (home / "questions", ops, grants):
        directory.mkdir(parents=True)
    for directory in (ops, grants):
        directory.chmod(0o2750)
    document = {"contract": "atlas-development-trajectory-scope-candidate/v2", "session_id": "prueba"}
    grant = dict(session_id=document["session_id"], approved=True, authority_sha256="1" * 64,
                 manifest_sha256=installer.digest(document))
    ledger = SimpleNamespace(document=document, approval=grant, state=tmp_path)

    permission = installer.digest(grant)
    previous = dict(name=home.name, profile="b"*64, native="c"*64, dispatch="d"*64,
                    reason="LAUNCHER_PREFLIGHT")
    receipt = dict(contract="atlas-development-unstarted-e0/v1", dispatched=previous["dispatch"],
                   native=previous["native"], permission=permission, consumed=True,
                   terminal_observed=False, worker_started=False, reason=previous["reason"])
    state = dict(closed=[], reservations=["qwen-e0"], actors={"runner": 1})
    config = dict(operations=str(ops), approved_permission=permission)
    spec = dict(config=config, observer={"grants": str(grants)})
    for name, data in (("permission", grant), ("retirement", receipt), ("progress", state), ("supply", spec)):
        (home / (name + ".json")).write_bytes(session.encoded(data))

    first, second = [d / (permission + ".revoked") for d in (ops, grants)]
    marker = canonical_bytes(dict(permission=permission, receipt=installer.digest(receipt)))
    issuer = SessionIssuer(ledger, ops, permission_sha256=permission, issuer_sha256=grant["authority_sha256"])
    # Simula el corte justo después del primer registro persistente.
    issuer.revoke(installer.digest(receipt))
    assert first.read_bytes() == marker and not second.exists()
    reader = SimpleNamespace(require=installer.require, digest=installer.digest,
                             read_root_json=lambda p: json.loads(p.read_bytes()))

    def emit(role, args):
        assert role == "revoke" and args[-2:] == ["--revoke-sha256", installer.digest(receipt)]
        assert first.read_bytes() == marker and not second.exists()
        issuer.revoke(args[-1], grants=grants)
        return session.encoded(dict(status="REVOKED", permission_sha256=permission))

    def verify(*args, revoked=False, **kwargs):
        if revoked:
            assert first.read_bytes() == second.read_bytes() == marker

    update = SimpleNamespace(check_role=Mock(side_effect=emit))
    monkeypatch.setattr(session, "role", lambda *args, **kwargs: (args[-1],))
    monkeypatch.setattr(session, "verify_initial", verify)
    monkeypatch.setattr(session, "restore_retired_channels", Mock())
    return (reader, update, base, {}, previous), first, second


def test_repite_solo_el_acta_original_y_no_vuelve_a_emitir(expediente):
    args, first, second = expediente
    original = first.read_bytes()
    session.retire_initial(*args)
    assert first.read_bytes() == second.read_bytes() == original
    session.retire_initial(*args)
    args[1].check_role.assert_called_once()


@pytest.mark.parametrize("fallo", ["operacion_distinta", "orden_inverso", "concesion_distinta"])
def test_no_completa_marcas_incompatibles(expediente, fallo):
    args, first, second = expediente
    if fallo == "orden_inverso":
        first.rename(second)
    else:
        (first if fallo == "operacion_distinta" else second).write_bytes(b"{}")
    with pytest.raises(ValueError, match="revocaci"):
        session.retire_initial(*args)
    args[1].check_role.assert_not_called()
    session.restore_retired_channels.assert_not_called()


@pytest.mark.parametrize("campo,valor", [
    ("native", "e" * 64),
    ("dispatched", "e" * 64),
    ("consumed", False),
    ("worker_started", True),
    ("terminal_observed", True),
    ("reason", "OTRO_CIERRE"),
])
def test_acta_incompatible_aunque_coincida_la_marca(expediente, campo, valor):
    args, first, second = expediente
    reader, update, _, _, previous = args
    receipt = session.ROOT / previous["name"] / "retirement.json"
    changed = {**reader.read_root_json(receipt), campo: valor}
    receipt.write_bytes(session.encoded(changed))
    first.write_bytes(session.encoded(dict(permission=first.stem, receipt=reader.digest(changed))))
    with pytest.raises(ValueError, match="Acta de revocación ajena"):
        session.retire_initial(*args)
    assert not second.exists()
    update.check_role.assert_not_called()
    session.restore_retired_channels.assert_not_called()


def test_exige_revalidar_la_reserva_antes_de_completar(expediente, monkeypatch):
    args, _, second = expediente
    verify = Mock(side_effect=ValueError("Actividad nativa"))
    monkeypatch.setattr(session, "verify_initial", verify)
    with pytest.raises(ValueError, match="Actividad nativa"):
        session.retire_initial(*args)
    verify.assert_called_once_with(args[0], args[2], args[4], pending_grant=True)
    assert not second.exists()
    args[1].check_role.assert_not_called()
    session.restore_retired_channels.assert_not_called()


def lectura():
    return dict(at=session.datetime.now(session.timezone.utc).isoformat(), attempt=0, quota=0,
                released=0, remaining={"codex/primary": 73, "codex/secondary": 52})


@pytest.mark.parametrize("changes", [
    {"attempt": 1}, {"attempt": True}, {"released": 1}, {"quota": 1},
    {"remaining": {}}, {"remaining": {"codex/primary": 0}}, {"remaining": {"codex/primary": True}},
    {"remaining": {"codex/other": 100}}, {"account": "extra"}, {"at": "2020-12-16T10:00:00+00:00"}
])
def test_cuota_sin_saldo_o_con_actividad_no_concede_otra_ventana(changes):
    session.check_quota(installer, lectura(), before=True)
    with pytest.raises(ValueError):
        session.check_quota(installer, {**lectura(), **changes}, before=True)


def test_se_mide_agotamiento_incluso_tras_una_generacion_fallida():
    session.check_quota(installer, dict(lectura(), attempt=3, quota=3, released=2,
                                        remaining={"codex/primary": 0}), before=False)


@pytest.fixture
def relevo(tmp_path):
    now = session.datetime.now(session.timezone.utc)
    def budget(start):
        row = dict(contract="atlas-observer-included-only/v1", observer_sha256="b"*64, proof_sha256="e"*64,
                   maximum_calls=3, additional_spend_allowed=False, confirmed_at=start.isoformat(),
                   expires_at=(start+session.timedelta(hours=2)).isoformat())
        return dict(row, sha256=installer.digest(row))
    pgx, staged = tmp_path/"pgx", tmp_path/"staged"
    old, fresh = budget(now-session.timedelta(hours=3)), budget(now)
    names = ("inputs/observer.budget.json", "grants/"+old["observer_sha256"]+".budget.json")
    for folder, receipt in ((pgx,old),(staged,fresh)):
        for name in names:
            target = folder/name
            target.parent.mkdir(parents=True)
            target.write_bytes(session.encoded(receipt))
            target.chmod(0o640 if name.startswith("grants/") else 0o600)
    def save(path, blob, mode, *, gid=None, replace=False):
        assert replace == path.exists()
        path.write_bytes(blob)
        path.chmod(mode)
    reader = SimpleNamespace(HEX=installer.HEX, require=installer.require, digest=installer.digest,
                             protected=lambda path: path.lstat(), read_root_json=lambda p: json.loads(p.read_bytes()),
                             save=save)
    return (reader, pgx, staged, old, fresh), names


def test_relevo_conserva_los_dos_originales_y_no_es_repetible(relevo):
    from src.tfg_phase0.pgx_observer_session import included_budget_sha256
    args, names = relevo
    reader, pgx, staged, old, fresh = args
    update = SimpleNamespace(EXPIRY=old["expires_at"])
    manifest = dict(parent_sha256=old["observer_sha256"])
    assert session.previous_budget(reader,update,pgx,manifest) == old
    session.activate_budget(*args)
    for name in names:
        assert reader.read_root_json(staged/("prior-"+(pgx/name).parent.name+".json")) == old
        assert included_budget_sha256(reader.read_root_json(pgx/name),
                                      parent_sha256=old["observer_sha256"], max_calls=3) == fresh["sha256"]
    with pytest.raises(ValueError):
        session.previous_budget(reader,update,pgx,manifest)
    with pytest.raises(ValueError):
        session.activate_budget(*args)


@pytest.mark.parametrize("changes", [{"additional_spend_allowed": True}, {"additional_spend_allowed": 0},
                                     {"maximum_calls": 4}, {"maximum_calls": 3.0}, {"proof_sha256": "a"*64},
                                     {"observer_sha256": "1"*64}, {"expires_at": "2099-12-17T14:00:00+00:00"}])
def test_rechaza_ampliar_consumo_aunque_se_recalcule_el_sello(relevo, changes):
    args, names = relevo
    reader, pgx, staged, old, fresh = args
    fresh.update(changes)
    fresh["sha256"] = installer.digest({k:v for k,v in fresh.items() if k != "sha256"})
    for name in names:
        (staged/name).write_bytes(session.encoded(fresh))
    with pytest.raises(ValueError):
        session.activate_budget(*args)
    assert all(reader.read_root_json(pgx/name) == old for name in names)


@pytest.mark.parametrize("after", [False, True])
def test_fallo_en_el_segundo_registro_revierte_el_primero(relevo, after):
    args, names = relevo
    reader, pgx, staged, old, fresh = args
    save = reader.save
    def fail(path, blob, *args, **kwargs):
        if path == pgx/names[1] and blob == session.encoded(fresh):
            if after:
                save(path,blob,*args,**kwargs)
            raise OSError("corte de escritura")
        save(path,blob,*args,**kwargs)
    reader.save = fail
    with pytest.raises(OSError):
        session.activate_budget(*args)
    assert all(reader.read_root_json(pgx/name) == old for name in names)


def test_sucesor_solo_tras_veto_de_e0_y_en_orden():
    first = dict(slot="qwen-e0", native="a"*64, dispatch="b"*64)
    second = dict(slot="ct2l-e0", native="c"*64, dispatch="d"*64)
    for stages in ([first], [first, second]):
        assert session.settled_prefix(installer, dict(stages=stages)) == [x["slot"] for x in stages]
    for stages in ([], [second], [second, first], [first, first], [first, second, first],
                   [first, dict(second, native=first["native"])], [first, dict(second, dispatch=first["dispatch"])]):
        with pytest.raises(ValueError):
            session.settled_prefix(installer, dict(stages=stages))


def test_veto_de_recuperacion_nunca_promueve_un_ranking_o_un_cierre_incompleto():
    digest = installer.digest
    native, dispatch = "a"*64, "b"*64
    proc = dict(terminated=True, running=False, exit_code=0, oom_killed=False, execution_id="x")
    after = dict(process=proc, lease_operation_sha256=native, resource_release_verified=True,
                 worker_close_verified=True, exclusive_lease_verified=True, cuda_pids=[], timed_out=False,
                 policy_compliant=False, stop_reason="host_resource_guard")
    terminal = dict(operation_sha256=native, operation_id="r", status="STOPPED_MEMORY",
                    release_verified=True, ranking_sha256=None)
    def verify(changes=None, post=None, admitted=False, status=None):
        final = dict(after, **(post or {}))
        row = dict(terminal, postflight_sha256=digest(final), **(changes or {}))
        rel = dict(execution_id="x", cgroup_state="removed", postflight_sha256=digest(final),
                   terminal_sha256=digest(row), lease=dict(operation_sha256=native, operation_id="r"))
        key = digest(rel)
        record = dict(operation_sha256=dispatch, release_sha256=key, terminal_sha256=digest(row),
                      status=status or row["status"])
        record["sha256"] = digest(record)
        session.verify_e0(installer, record, dict(terminal=row, postflight=final), rel, release_sha=key,
                          native=native, key=dispatch, slot="ct2l-e0", admitted=admitted)
    verify()
    for change in (dict(status="SUCCEEDED"), dict(ranking_sha256="7"*64), dict(release_verified=False),
                   dict(operation_id="x"), dict(operation_sha256=dispatch)):
        with pytest.raises(ValueError):
            verify(change)
    for change in (dict(cuda_pids=[18]), dict(exclusive_lease_verified=False), dict(worker_close_verified=False),
                   dict(process=dict(proc, oom_killed=True)), dict(process=dict(proc, running=True)),
                   dict(resource_release_verified=False), dict(stop_reason=None), dict(timed_out=True)):
        with pytest.raises(ValueError):
            verify(post=change)
    with pytest.raises(ValueError):
        verify(admitted=True, post=dict(policy_compliant=True))
    with pytest.raises(ValueError):
        verify(status="SUCCEEDED")


def test_sucesor_sin_prorroga_y_solo_con_nueva_ventana_explicita():
    from datetime import datetime, timedelta, timezone
    now = datetime(2026,12,16,19,0,tzinfo=timezone.utc)
    prior = now-timedelta(seconds=1)
    valid = now+timedelta(minutes=16)
    limit = now+timedelta(hours=16)
    check = session.successor_deadline
    assert check(installer, valid, now=now) == (valid, False)
    assert check(installer, valid, new_until=limit, now=now) == (valid, False)
    assert check(installer, prior, new_until=limit, now=now) == (now+timedelta(hours=2), True)
    assert check(installer, now, new_until=valid, now=now) == (valid, True)
    for end, cap in ((prior,None), (now,None), (now, now), (now,now+timedelta(minutes=15)),
                     (valid,now), (now+timedelta(minutes=14),limit)):
        with pytest.raises(ValueError):
            check(installer,end,new_until=cap,now=now)


def test_verificar_identidad_terra_sin_cambios_de_cuenta_o_modelo():
    original = dict(model="gpt-6.1-terra",model_reasoning_effort="low",forced_login_method="chatgpt",
                    custody_only=False,documents=1,grant_publisher_uid=0)
    def verify(fields):
        value = {**original,**fields}
        session.verify_observer_identity(installer,dict(value,sha256=installer.digest(value)))
    verify({})
    for changes in (dict(model="otro"),dict(forced_login_method="api"),dict(custody_only=True),
                    dict(documents=2),dict(model_reasoning_effort="high"),dict(grant_publisher_uid=994)):
        with pytest.raises(ValueError):
            verify(changes)


@pytest.fixture
def cierre_e0(tmp_path,monkeypatch):
    root = tmp_path
    home = root/("v05-"+"a"*32)
    ops = root/"pgx/operations"
    box = root/"operational-outbox"
    lease = root/"lease"
    for folder in (home/"state",home/"questions",box,ops,lease,root/"pgx/inputs",root/"pgx/grants"):
        folder.mkdir(parents=True)
    monkeypatch.setattr(session,"ROOT",root)
    monkeypatch.setattr(session,"folder",lambda path: (path.mkdir(mode=0o700),path)[1])
    fake_os=SimpleNamespace(**vars(os))
    fake_os.getuid=fake_os.geteuid=lambda:0
    monkeypatch.setattr(session,"os",fake_os)
    def seal(obj):
        return dict(obj,sha256=installer.digest(obj))
    def write(path,obj):
        path.write_bytes(session.encoded(obj))
        path.chmod(0o600)
        return installer.file_hash(path)
    def protect(path,uid=0,directory=False):
        assert path.is_relative_to(root)
        return installer.protected(path,uid=os.geteuid(),directory=directory)
    api=SimpleNamespace(**vars(installer))
    api.protected=protect
    api.read_root_json=lambda p: json.loads(p.read_bytes())
    sid="dummy"
    budget=seal(dict(observer_sha256="b"*64, expires_at="2026-12-16T18:00:00+00:00",
                     additional_spend_allowed=False, maximum_calls=3))
    write(root/"pgx/inputs/observer.budget.json",budget)
    write(root/"pgx/grants"/(budget["observer_sha256"]+".budget.json"),budget)
    scope=dict(session_id=sid,development_only=True,campaign_authorized=False,
               fixed_inputs=dict(dialogue_profile="c"*64,observer_budget=budget["sha256"]))
    grant=dict(approved=True,manifest_sha256=installer.digest(scope),session_id=sid,expires_at=budget["expires_at"])
    authority=installer.digest(grant)
    cfg=dict(derivation_authority_sha256=authority,derived_operations=str(ops),lease_root=str(lease),outbox=str(box))
    progress=dict(actors=dict(issuer=0,runner=1,operator=1),reservations=[],closed=["qwen-e0","ct2l-e0"])
    records={}
    last=dict(stages=[],registry={},name=home.name,profile="c"*64,budget=budget["sha256"])
    for name,value in (("scope",scope),("progress",progress),("supervisor",cfg),("permission",grant),
                       ("quota-after",dict(attempt=0,quota=0,released=0))):
        last[name+".json"]=write(home/(name+".json"),value)
    for n,slot in enumerate(progress["closed"]):
        native=str(n)*64
        claim=dict(session_id=sid,profile=("qwen-text","ct2l-text")[n],native_operation_sha256=native)
        key=installer.digest(claim)
        dispatch=dict(scope=claim,approval=dict(operation_sha256=key,authority_sha256=authority))
        last["registry"][key+".json"]=write(ops/(key+".json"),dispatch)
        last["stages"].append(dict(slot=slot,native=native,dispatch=key))
        issued=seal(dict(operation=dict(slot=slot),dispatch=dispatch))
        reserved=seal(dict(issued_sha256=issued["sha256"]))
        terminal=seal(dict(child_sha256=installer.digest(issued["operation"]),status=("ADMITTED_AND_RELEASED","TERMINAL_VETO")[n],
                           release_sha256="5"*64,native_terminal_sha256="6"*64))
        closed=seal(dict(reservation_sha256=reserved["sha256"],terminal=terminal))
        for kind,obj in (("issued",issued),("reserved",reserved),("terminal",closed)):
            write(home/"state"/(slot+"."+kind+".json"),obj)
        record=dict(status=("SUCCEEDED","STOPPED_MEMORY")[n],release_sha256="5"*64,terminal_sha256="6"*64,operation_sha256=key)
        if n==0:
            output=dict(session_id=sid,operation_sha256=key,release_sha256="5"*64,native_terminal_sha256="6"*64)
            record["output_sha256"]=write(box/(key+".json"),output)
        records[slot]=record
    def receipt(api,config,stage,*,admitted):
        assert admitted==(stage["slot"]=="qwen-e0")
        return records[stage["slot"]]
    monkeypatch.setattr(session,"verify_receipts",receipt)
    return api,root,last

def test_archivo_y_siguiente_control(cierre_e0):
    api,root,last=cierre_e0
    cfg=session.verify_settled(*cierre_e0,before_archive=True)
    _,scope,_,outputs=session.verify_predecessor(*cierre_e0)
    source=next(Path(cfg["outbox"]).iterdir())
    before=source.stat()
    original=source.read_bytes()
    home=root/last["name"]
    assert not (home/"salida-e0").exists()
    session.archive_e0(api,home,cfg,outputs,scope["session_id"])
    archived=home/"salida-e0"/source.name
    assert os.path.samestat(archived.stat(),before) and archived.read_bytes()==original and not source.exists()
    assert session.verify_settled(*cierre_e0)==cfg
    with pytest.raises(ValueError,match="buzón"):
        session.verify_settled(*cierre_e0,before_archive=True)
    assert archived.read_bytes()==original

@pytest.mark.parametrize("error,reason",[("extra","buzón"),("sha","Huella de salida"),("questions","Preguntas"),
    ("lease","StageLease"),("reservation","reservas"),("actor","proceso runner"),("attempt","contador"),
    ("ledger","sello de cierre"),("session","sesión distinta"),("grant","concesiones"),("other","buzón"),
    ("link","protección"),("permission","gasto adicional|presupuesto")])
def test_no_mover_si_falla(cierre_e0,error,reason):
    api,root,last=cierre_e0
    home=root/last["name"]
    box=root/"operational-outbox"
    source=next(box.iterdir())
    if error=="extra":(box/"ajeno").touch()
    if error=="sha":source.write_bytes(b"{}")
    if error=="questions":(home/"questions"/"pendiente").touch()
    if error=="lease":(root/"lease/owner.json").touch()
    if error=="ledger":
        p=home/"state/qwen-e0.terminal.json"
        value=json.loads(p.read_bytes())
        value["sha256"]="1"*64
        p.write_bytes(session.encoded(value))
    if error=="grant":(root/"pgx/grants"/"ajeno").touch()
    if error=="other":source.rename(box/"otro.json")
    if error=="link":
        source.rename(home/"otro")
        source.symlink_to(home/"otro")
    if error=="permission":
        p=root/"pgx/inputs/observer.budget.json"
        value=json.loads(p.read_bytes())
        value["additional_spend_allowed"]=True
        p.write_bytes(session.encoded(value))
    if error in ("reservation","actor","attempt","session"):
        p=home/{"attempt":"quota-after.json","session":"permission.json"}.get(error,"progress.json")
        value=json.loads(p.read_bytes())
        if error=="reservation":value["reservations"]=["ct2l-e0"]
        if error=="actor":value["actors"]["runner"]=None
        if error=="attempt":value["attempt"]=1
        if error=="session":value["session_id"]="otra"
        p.write_bytes(session.encoded(value))
        last[p.name]=installer.file_hash(p)
    before={p.name:p.read_bytes() for p in box.iterdir()}
    with pytest.raises(ValueError,match=reason):
        session.verify_settled(*cierre_e0,before_archive=True)
    assert not (home/"salida-e0").exists() and before=={p.name:p.read_bytes() for p in box.iterdir()}


@pytest.fixture
def dq_book(tmp_path,monkeypatch):
    root=tmp_path
    home=root/("v05-"+"c"*32)
    state=home/"state"
    ops=root/"pgx/operations"
    grants=root/"pgx/grants"
    box=root/"operational-outbox"
    for path in (state,ops,grants,box,home/"questions",root/"observer-grants",root/"pgx/inputs"):
        path.mkdir(mode=0o700,parents=True)
    home.chmod(0o700)
    monkeypatch.setattr(session,"ROOT",root)
    monkeypatch.setattr(session,"folder",lambda path: (path.mkdir(mode=0o700),path)[1])
    system=SimpleNamespace(**vars(os))
    system.getuid=system.geteuid=lambda:0
    monkeypatch.setattr(session,"os",system)
    def sign(**obj):
        return dict(obj,sha256=installer.digest(obj))
    def write(path,obj):
        path.write_bytes(session.encoded(obj))
        path.chmod(0o600)
        return installer.file_hash(path)
    def protect(path,uid=0,directory=False):
        assert path.is_relative_to(root)
        return installer.protected(path,uid=os.geteuid(),directory=directory)
    api=SimpleNamespace(**vars(installer))
    api.protected=protect
    api.read_root_json=lambda p: json.loads(p.read_bytes())
    scope=dict(session_id="test-dq")
    cfg=dict(outbox=str(box))
    grant=dict(expires_at="2026-12-17T00:28:00+00:00")
    authority=installer.digest(grant)
    budget=sign(observer_sha256="b"*64,additional_spend_allowed=False,maximum_calls=3,**grant)
    write(grants/(budget["observer_sha256"]+".budget.json"),budget)
    write(root/"pgx/inputs/observer.budget.json",budget)
    last=dict(name=home.name,registry={},budget=budget["sha256"],stages=[])
    records={}
    for slot in ("qwen-e0","ct2l-e0","panel-q1","dq-a1-q1"):
        key=installer.digest(slot)
        operation=dict(slot_id=slot,authorization_sha256=authority,session_id=scope["session_id"])
        issued=sign(operation=operation,dispatch=None if slot=="panel-q1" else dict(slot=slot))
        reserved=sign(issued_sha256=issued["sha256"])
        write(state/(slot+".issued.json"),issued)
        write(state/(slot+".reserved.json"),reserved)
        write(state/(slot+".published.json"),sign(reservation_sha256=reserved["sha256"]))
        if slot!="panel-q1":
            last["stages"].append(dict(slot=slot,dispatch=key))
            write(ops/(key+".launch.json"),dict(issued=issued,reservation=reserved))
        if slot=="dq-a1-q1":
            continue
        if slot=="panel-q1":
            cpu=dict(contract="atlas-cpu-publication/v1",slot=slot,source_sha256="2"*64,reservation_sha256=reserved["sha256"])
            write(state/(slot+".cpu.json"),cpu)
            release=installer.digest(cpu)
        else:
            release="3"*64
            row=dict(session_id=scope["session_id"],operation_sha256=key,release_sha256=release,native_terminal_sha256="2"*64)
            records[key+".json"]=dict(operation_sha256=key,status="SUCCEEDED",terminal_sha256="2"*64,
                                      release_sha256=release,output_sha256=write(box/(key+".json"),row))
        terminal=sign(child_sha256=installer.digest(operation),status="ADMITTED_AND_RELEASED",
                      release_sha256=release,native_terminal_sha256="2"*64)
        write(state/(slot+".terminal.json"),sign(reservation_sha256=reserved["sha256"],terminal=terminal))
    monkeypatch.setattr(session,"verify_dq_preflight",lambda *a,**kw:(cfg,scope,grant,records))
    return api,root,last

def test_conservar_dos_originales_y_reserva(dq_book):
    api,root,last=dq_book
    cfg,scope,grant,outputs=session.verify_dq_ledger(*dq_book)
    box=Path(cfg["outbox"])
    home=root/last["name"]
    before={p.name:(p.stat().st_ino,p.read_bytes()) for p in box.iterdir()}
    pending=home/"state/dq-a1-q1.reserved.json"
    original=pending.read_bytes()
    receipt={"reservation_sha256":installer.digest(original.decode())}
    (home/"retirement.json").write_bytes(session.encoded(receipt))
    authority=installer.digest(grant)
    for folder in ("operations","grants"):
        (root/"pgx"/folder/(authority+".revoked")).write_bytes(session.encoded(dict(permission=authority,receipt=installer.digest(receipt))))
    session.verify_dq_ledger(*dq_book,revoked=True,finished=True)
    session.archive_e0(api,home,cfg,outputs,scope["session_id"])
    assert not list(box.iterdir())
    assert before=={p.name:(p.stat().st_ino,p.read_bytes())for p in (home/"salida-e0").iterdir()}
    assert pending.read_bytes()==original and not (home/"state/dq-a1-q1.terminal.json").exists()

@pytest.mark.parametrize("change",["questions","observer-grants","published","cpu","terminal","issued","budget","grant","reserved"])
def test_no_retirar_con_discrepancia(dq_book,change):
    api,root,last=dq_book
    home=root/last["name"]
    state=home/"state"
    if change in {"questions","observer-grants"}:
        ((home if change=="questions" else root)/change/"unexpected").touch()
    elif change in {"published","issued","reserved","terminal"}:
        (state/("dq-a1-q1."+change+".json")).write_text("{}")
    elif change=="cpu":
        (state/"panel-q1.cpu.json").write_text('{"contract":"otro"}')
    elif change=="grant":
        (root/"pgx/grants/pending.json").touch()
    elif change=="budget":
        path=root/"pgx/inputs/observer.budget.json"
        path.write_bytes(session.encoded(dict(api.read_root_json(path),maximum_calls=4)))
    with pytest.raises((ValueError,KeyError)):
        session.verify_dq_ledger(*dq_book)
    assert not (home/"retirement.json").exists()


def veto_publicado(dq_book):
    api,root,last=dq_book
    home=root/last["name"]
    state=home/"state"
    def sign(**obj):
        return dict(obj,sha256=api.digest(obj))
    def write(path,obj):
        path.write_bytes(session.encoded(obj))
        path.chmod(0o600)
        return api.file_hash(path)
    cfg,scope,grant,outputs=session.verify_dq_ledger(*dq_book)
    last["runner"]=dict(unit="run-u1.service",pid=1000000,start="1")
    key=last["stages"][-1]["dispatch"]
    slot="dq-a1-q1"
    (home/"inbox").mkdir(mode=0o700)
    stop=dict(status="TERMINAL_VETO",slot=slot)
    write(home/"issuer.log",stop)
    write(home/"operator.log",dict(stop,reviews=0))
    write(home/"inbox/terminal-veto.json",sign(**stop,session_id=scope["session_id"],permission_sha256=api.digest(grant)))
    issued=api.read_root_json(state/(slot+".issued.json"))
    reserved=api.read_root_json(state/(slot+".reserved.json"))
    terminal=sign(child_sha256=api.digest(issued["operation"]),status="TERMINAL_VETO",
                  native_terminal_sha256="4"*64,release_sha256="5"*64)
    write(state/(slot+".terminal.json"),sign(reservation_sha256=reserved["sha256"],terminal=terminal))
    row=dict(session_id=scope["session_id"],operation_sha256=key,release_sha256="5"*64,native_terminal_sha256="4"*64)
    outputs[key+".json"]=dict(operation_sha256=key,status="SUCCEEDED",terminal_sha256="4"*64,release_sha256="5"*64,
                              output_sha256=write(Path(cfg["outbox"])/(key+".json"),row))
    return home


def test_veto_conserva_tres_salidas_y_cuatro_cierres(dq_book,monkeypatch):
    api,root,last=dq_book
    home=veto_publicado(dq_book)
    monkeypatch.setattr(session,"verify_waiting_state",Mock())
    cfg,scope,grant,outputs=session.verify_dq_ledger(*dq_book)
    before={p.name:(p.stat().st_ino,p.read_bytes()) for p in Path(cfg["outbox"]).iterdir()}
    veto=home/"state/dq-a1-q1.terminal.json"
    initial=api.file_hash(veto)
    session.archive_e0(api,home,cfg,outputs,scope["session_id"])
    assert len(before)==3 and before=={p.name:(p.stat().st_ino,p.read_bytes()) for p in (home/"salida-e0").iterdir()}
    assert api.file_hash(veto)==initial and len(list((home/"state").glob("*.terminal.json")))==4
    assert not list(Path(cfg["outbox"]).iterdir())


@pytest.mark.parametrize("filename",["inbox/terminal-veto.json","inbox/handoff.ready.json","issuer.log","operator.log",
                                     "state/dq-a1-q1.terminal.json","state/dq-a1-q1.reserved.json","questions/extra"])
def test_veto_exige_cierre_coherente(dq_book,filename,monkeypatch):
    home=veto_publicado(dq_book)
    monkeypatch.setattr(session,"verify_waiting_state",Mock())
    (home/filename).write_text("{}")
    with pytest.raises((KeyError,ValueError)):
        session.verify_dq_ledger(*dq_book)
    assert not (home/"salida-e0").exists()


@pytest.mark.parametrize("change",["sesion","espera","etapa","ronda","respuesta","motivo","codigo","autoridad","liberacion",
                                   "terminal","contadores",None])
def test_veto_solo_admite_espera_de_q1(dq_book,monkeypatch,change):
    api,root,last=dq_book
    home=veto_publicado(dq_book)
    _,_,grant,outputs=session.verify_dq_preflight(*dq_book)
    from uuid import uuid4
    sid = str(uuid4())
    previous=outputs[last["stages"][-1]["dispatch"]+".json"]
    worker=dict(question_admission=dict(level="C",reasons=["single_question"]),
                question_review=dict(status="REJECTED",source="question_structure",review_issue="single_question"),
                terminal=dict(released=True,telemetry=dict(supervisor_terminal=previous,pgx_authority_sha256=api.digest(grant))))
    attempt=dict(category="semantic",code="INVALID_QUESTION",attempt=worker)
    state=dict(id=sid,status="awaiting_authorization",pending={"stage":"question"},round=0,turns=[],rankings=[{}],
               panels=[{}],question_recoveries={"0":[attempt]})
    if change=="sesion":
        state["id"]="otra"
    if change=="espera":
        state["status"]="question"
    if change=="etapa":
        state["pending"]["stage"]="text"
    if change=="ronda":
        state["round"]=1
    if change=="respuesta":
        state["turns"].append({})
    if change=="motivo":
        worker["question_review"]["review_issue"]="otro"
    if change=="codigo":
        attempt["code"]="FAILED"
    if change=="autoridad":
        worker["terminal"]["telemetry"]["pgx_authority_sha256"]="0"*64
    if change=="liberacion":
        worker["terminal"]["released"]=False
    if change=="terminal":
        worker["terminal"]["telemetry"]["supervisor_terminal"]={}
    if change=="contadores":
        state["panels"].append({})
    path=home/"case/sessions"/(sid+".json")
    path.parent.mkdir(parents=True)
    path.write_bytes(session.encoded(state))
    path.chmod(0o600)
    monkeypatch.setattr(session,"metrics",lambda *a: dict(rankings=len(state["rankings"]),panels=len(state["panels"]),
                                                           turns=len(state["turns"]),receipts=[]))
    args=api,home,dict(session_id=sid),grant,outputs,last
    if change:
        with pytest.raises(ValueError):
            session.verify_waiting_state(*args)
    else:
        session.verify_waiting_state(*args)


@pytest.mark.parametrize("change",[None,"actor","informe","saldo","actividad","consumo","resultado"])
def test_cierre_veto_segun_actas(dq_book,change):
    api,root,last=dq_book
    home=root/last["name"]
    state=dict(actors=dict(issuer=0,operator=1,runner=0),runner_metrics=dict(rankings=1,panels=1,turns=0,receipts=[]))
    reading=dict(attempt=int(change=="consumo"),quota=0,released=0)
    if change=="resultado":
        state["runner_metrics"]["turns"]=1
    if change=="actor":
        state["actors"]["runner"]=None
    api.systemctl=lambda *a: "0" if "MainPID" in a else ("active" if change=="actividad" else "inactive")
    ref=dict(unit="run-u999999999.service",pid=999999999)
    for name,value in (("progress.json",state),("quota-after.json",reading)):
        (home/name).write_bytes(session.encoded(value))
        ref[name]=api.file_hash(home/name)
    if change in {"informe","saldo"}:
        ref["progress.json" if change=="informe" else "quota-after.json"]="0"*64
    if change:
        with pytest.raises(ValueError):
            session.verify_finished_veto(api,home,ref,state)
    else:
        session.verify_finished_veto(api,home,ref,state)


def test_cierre_v05_enumera_sin_literales():
    result=dict(reservations=["privado"],closed=["dq-a1-q1"],actors=dict(issuer=0,operator=1,runner=None))
    with pytest.raises(ValueError) as error:
        session.check_primary_close(installer,result)
    for reason in ("reservas pendientes","traspaso final","operador terminó con código 1","ejecutor sin código"):
        assert reason in str(error.value)
    assert "privado" not in str(error.value)


@pytest.mark.parametrize("field,reason",[
    ("rankings","rankings"),("turns","turns"),("panels","panels"),("stop_code","tres rondas"),
    ("receipts","tres recibos"),("sha256","duplicados"),("generated","generación de Q2"),
    ("cached","caché en Q2"),("round","orden en Q2"),("attempt","attempt"),("quota","quota"),("released","released"),
])
def test_cierre_v05_precisa_recuento_y_ronda(tmp_path,field,reason):
    receipts = [dict(round=n,sha256=installer.digest(n),cached=False,generated=True) for n in (1,2,3)]
    counts = dict(rankings=4,turns=3,panels=3,receipts=receipts,stop_code="MAX_ROUNDS")
    result = dict(reservations=[],closed=["handoff"],actors=dict(issuer=0,operator=0,runner=0),runner_metrics=counts)
    after = dict(attempt=3,quota=3,released=3)
    if field in counts:
        counts[field]=None
    elif field in after:
        after[field]=2
    else:
        receipts[1][field]={"round":1,"sha256":receipts[0]["sha256"],"generated":False,"cached":True}[field]
    with pytest.raises(ValueError,match=reason):
        session.check_dialogue_close(installer,tmp_path,result,after)


@pytest.mark.parametrize("change",[None,"monitor","bytes","operacion","motivo","contador","anterior","proceso"])
def test_monitor_veto_memoria(tmp_path,monkeypatch,change):
    native="a"*64
    directory=tmp_path/native
    (directory/"dq56-control").mkdir(parents=True)
    monitor=directory/"dq56-control/monitor.jsonl"
    row=dict(operation_sha256=native,memory_guard="OK",vmstat=dict(pswpin=7))
    last=dict(row,memory_guard="STOP",memory_guard_reason="host_swap_or_oom",process_swap_bytes=0,
              blocking_vmstat_deltas=dict(pswpin=1),vmstat=dict(pswpin=8))
    if change=="operacion":
        last["operation_sha256"]="b"*64
    if change=="motivo":
        last["memory_guard_reason"]="pressure"
    if change=="contador":
        last["vmstat"]["pswpin"]=9
    if change=="anterior":
        row["memory_guard"]="STOP"
    if change=="proceso":
        last["process_swap_bytes"]=4096
    monitor.write_bytes(session.encoded(row)+session.encoded(last))
    proof=dict(bytes=monitor.stat().st_size,sha256=installer.file_hash(monitor))
    if change=="monitor":
        proof["sha256"]="0"*64
    if change=="bytes":
        proof["bytes"]+=1
    decision=dict(postflight=dict(host_snapshot=dict(memory_monitor=proof)))
    (directory/"decision.json").write_bytes(session.encoded(decision))
    record=dict(status="STOPPED_MEMORY")
    check=Mock(return_value=record)
    monkeypatch.setattr(session,"verify_receipts",check)
    api=SimpleNamespace(require=installer.require,protected=lambda p,uid:p.stat())
    cfg=dict(native_state=str(tmp_path),packets=str(tmp_path))
    stage=dict(native=native)
    if change:
        with pytest.raises(ValueError):
            session.verify_memory_stop(api,cfg,stage)
    else:
        assert session.verify_memory_stop(api,cfg,stage)==record
    check.assert_called_once_with(api,cfg,stage,admitted=False)


def test_cuota_continuidad_q2_exige_un_consumo_y_distingue_entregas():
    proof = {name:installer.digest(name) for name in ("operation","request","result","release","output")}
    before = dict(lectura(), attempt=1, quota=1, released=1)
    after = dict(lectura(), attempt=3, quota=3, released=4)
    session.check_quota(installer, before, before=True, prior=proof)
    session.check_quota(installer, after, before=False, prior=proof)
    for reading in (lectura(), dict(before, attempt=2), dict(before, quota=0), dict(before, released=2),
                    dict(before, remaining={"codex/primary":0})):
        with pytest.raises(ValueError):
            session.check_quota(installer, reading, before=True, prior=proof)
    for reading in (dict(after, attempt=4), dict(after, released=5), dict(after, quota=2)):
        with pytest.raises(ValueError):
            session.check_quota(installer, reading, before=False, prior=proof)
    for reading in (before, after):
        with pytest.raises(ValueError):
            session.check_quota(installer, reading, before=reading is before)


@pytest.mark.parametrize("round_changed", [1,2,3])
def test_cierre_continuidad_q2_solo_recupera_primera_respuesta(tmp_path, round_changed):
    receipts = [dict(round=n, sha256=installer.digest(n), cached=n==1, generated=True) for n in (1,2,3)]
    receipts[round_changed-1]["cached"] = round_changed!=1
    counts = dict(rankings=4, turns=3, panels=3, receipts=receipts, stop_code="MAX_ROUNDS")
    result = dict(reservations=[], closed=["handoff"], actors=dict(issuer=0,operator=0,runner=0), runner_metrics=counts)
    with pytest.raises(ValueError, match=f"Q{round_changed}"):
        session.check_dialogue_close(installer, tmp_path, result, dict(attempt=3, quota=3, released=4), prior={})


def test_cuota_tras_dos_entregas_q1_sin_repetir_generacion():
    proof = {k:installer.digest(k) for k in ("operation","request","result","release","output",
                                               "cached_operation","cached_release")}
    before = dict(lectura(), attempt=1, quota=1, released=2)
    after = dict(lectura(), attempt=3, quota=3, released=5)
    session.check_quota(installer, before, before=True, prior=proof)
    session.check_quota(installer, after, before=False, prior=proof)
    for change in (dict(released=1), dict(released=3), dict(quota=2), dict(attempt=2)):
        with pytest.raises(ValueError):
            session.check_quota(installer, dict(before, **change), before=True, prior=proof)
    for bad in (dict(proof, cached_operation=proof["operation"]), dict(proof, cached_release=proof["release"]),
                {k:v for k,v in proof.items() if k != "cached_release"}):
        with pytest.raises(ValueError):
            session.check_quota(installer, before, before=True, prior=bad)
    for change in (dict(released=6), dict(released=3), dict(quota=2), dict(attempt=4)):
        with pytest.raises(ValueError):
            session.check_quota(installer, dict(after, **change), before=False, prior=proof)


@pytest.mark.parametrize("change", ["", "acuso", "intervalo", "ajena", "huella", "psi", "recibo", "motivo"])
def test_cierre_q2_tras_veto_de_telemetria(tmp_path, change):
    api = SimpleNamespace(require=installer.require, protected=lambda p,uid:p.stat())
    execution = tmp_path / "execution"
    control = tmp_path / "dq56-control"
    execution.mkdir()
    control.mkdir()
    native = installer.digest("dq")
    stage = dict(native=native, slot="dq-a2-q2")
    monitor = control / "monitor.jsonl"
    row = dict(memory_guard="OK", operation_sha256=native)
    rows = [dict(row, monotonic_ns=i) for i in range(24)]
    rows.append(dict(row, monotonic_ns=25, memory_guard="WARNING", memory_guard_reason="isolated_host_psi_stall_pending",
                     memory_deltas=dict(host_psi_us=dict(some=2 if change=="psi" else 1, full=0)), blocking_vmstat_deltas={}))
    rows.append(dict(row, monotonic_ns=30, memory_guard="STOP", memory_guard_reason="memory_telemetry_unavailable",
                     memory_telemetry_error="ValueError", memory_telemetry_detail=(
                         "otro" if change=="motivo" else "Ocupación de GB10 no acreditada")))
    if change == "ajena":
        rows[0]["operation_sha256"] = installer.digest("otra")
    monitor.write_bytes(b"".join(session.encoded(x) for x in rows))
    cuda = execution / "cuda-close.json"
    cuda.write_bytes(session.encoded(dict(device_reset_return_code=0, before_ns=28, after_ns=29 if change=="intervalo" else 31)))
    exit_file = execution / "worker-exited.json"
    exit_file.write_bytes(session.encoded(dict(exit_code=int(change=="recibo"), monotonic_ns=32)))
    stage.update({p.name:installer.file_hash(p) for p in (monitor, cuda, exit_file)})
    if change == "huella":
        stage["monitor.jsonl"] = "0"*64
    if change == "acuso":
        (control / "close-ack.json").touch()
    if change:
        with pytest.raises(ValueError):
            session.verify_gpu_stop(api,stage,monitor,rows)
    else:
        session.verify_gpu_stop(api,stage,monitor,rows)
