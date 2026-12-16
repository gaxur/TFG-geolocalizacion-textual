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
