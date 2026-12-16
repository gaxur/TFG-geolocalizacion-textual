"""Reanudación de la retirada de E0 entre los dos registros de Atlas, sin servicios."""

from importlib import import_module
import json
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
