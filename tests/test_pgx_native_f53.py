"""Controles de la unión entre el paquete F5.3 y el supervisor PGX."""

from hashlib import sha256
import json
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

import pytest

from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest


@pytest.fixture
def extraction_packet(tmp_path, monkeypatch):
    from scripts import pgx_native_f53 as f53

    session = str(uuid4())
    expected = {
        "operation_id": str(uuid4()), "session_id": f"dq-iterative-{session}", "stage": "E3",
        "mode": "real", "component": "qwen", "configuration_sha256": f53.native.F53_CONFIGURATION,
        "f53_independent_runtime": {"python": "/runtime/f53/python"}, "f53_static_cache": {},
    }
    key = digest(expected)
    directory = tmp_path / key
    directory.mkdir(mode=0o700)
    plan = {
        "operation_sha256": key, "independent_runtime": expected["f53_independent_runtime"],
        "timeout_seconds": f53.native.F53_TIMEOUT, "cgroup_memory_max": f53.native.MEMORY_MAX,
        "files": {}, "maximum_launches": 1, "retries": 0,
    }
    approved = {"authorization": {"plan_sha256": digest(plan)}, "approved_sha256": "a" * 64}
    for name, value in (("pending.json", {"expected": expected, "plan": plan}),
                        ("authorization.operator.json", approved)):
        file = directory / name
        file.write_text(json.dumps(value), encoding="utf-8")
        file.chmod(0o600)
    scope = {
        "profile": f53.PROFILE, "native_operation_sha256": key, "plan_sha256": digest(plan),
        "timeout_seconds": plan["timeout_seconds"], "session_id": session, "mount_sha256": "b" * 64,
        "native_approval_sha256": sha256((directory / "authorization.operator.json").read_bytes()).hexdigest(),
    }
    adapter = f53.Adapter.__new__(f53.Adapter)
    adapter.packets = tmp_path
    adapter.state = tmp_path / "state"
    adapter.lease = object()
    ports = []

    def create_port(*args, **kwargs):
        created = SimpleNamespace(args=args, kwargs=kwargs)
        ports.append(created)
        return created

    def build(document, *, files, image_id):
        assert document == expected and files == plan["files"] and image_id is None
        return plan

    monkeypatch.setattr(adapter, "create_port", create_port)
    monkeypatch.setattr(f53.native, "build_f53", build)
    monkeypatch.setattr(f53, "Supervisor", SimpleNamespace)
    return SimpleNamespace(module=f53, adapter=adapter, ports=ports, scope=scope, directory=directory,
                           expected=expected, plan=plan, approved=approved)


def test_f53_uses_the_mounted_selector_with_its_own_stagelease(extraction_packet):
    fixture = extraction_packet
    cancelled = Event()
    key = digest(fixture.scope)
    supervisor, port, expected, plan, approved = fixture.adapter._operation(key, {"scope": fixture.scope}, cancelled)
    assert (expected, plan, approved) == (fixture.expected, fixture.plan, fixture.approved)
    assert supervisor.worker is port and supervisor.lease is fixture.adapter.lease
    assert supervisor.inbox == fixture.directory / "inbox"
    port_type = port.args[0]
    assert port_type.mount_entry == fixture.module.native.SOURCE
    assert port_type.mount_arguments == ("--pgx-mounted-f53",)
    assert port.kwargs["cancelled"] is cancelled


@pytest.mark.parametrize("bad_field", ["profile", "session_id", "timeout_seconds", "plan_sha256", "native_approval_sha256"])
def test_f53_rejects_a_divergent_packet_before_constructing_its_port(extraction_packet, bad_field):
    fixture = extraction_packet
    scope = {**fixture.scope, bad_field: {
        "profile": "qwen-text", "session_id": str(uuid4()), "timeout_seconds": 240,
        "plan_sha256": "1" * 64, "native_approval_sha256": "2" * 64,
    }[bad_field]}
    with pytest.raises(Denied):
        fixture.adapter._operation(digest(scope), {"scope": scope}, Event())
    assert not fixture.ports


def test_text_can_verify_the_independent_runtime_without_the_selector(tmp_path, monkeypatch):
    import sys

    from scripts.f53_independent_runtime import installed_assets

    monkeypatch.setitem(sys.modules, "src.tfg_phase0.f53_selector_contract", None)
    python = tmp_path / "bin/python"
    python.parent.mkdir()
    python.touch()
    (tmp_path / "lib/python3.12/site-packages").mkdir(parents=True)
    (tmp_path / "pyvenv.cfg").write_text("include-system-site-packages = false\n")
    lock = tmp_path / "artifacts.lock"
    lock.write_bytes(b"{}")
    seal = tmp_path / "decoder.json"
    seal.write_text(json.dumps({
        "contract": "atlas-f53-independent-decoder-seal/v1",
        "artifact_lock_sha256": sha256(lock.read_bytes()).hexdigest(),
        "eos_accepted": True,
        "grammar_prefixes": 161,
        "allowed_lists_sha256": "a" * 64,
        "archived_allowed_lists_sha256": "a" * 64,
        "wheels": {},
    }))
    runtime = {
        "python": str(python),
        "decoder_seal": str(seal),
        "decoder_seal_sha256": sha256(seal.read_bytes()).hexdigest(),
        "artifact_lock": str(lock),
    }
    assert installed_assets(runtime)[str(seal)] == runtime["decoder_seal_sha256"]
