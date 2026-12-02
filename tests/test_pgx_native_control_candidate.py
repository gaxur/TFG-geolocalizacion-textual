from datetime import datetime, timedelta, timezone
import json
import os
from types import SimpleNamespace

import pytest

from src.tfg_phase0 import pgx_native_control_candidate as controls
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest


SESSION = "694fa4d1-b02c-44d8-86c6-33e9b08feef4"
OPERATION = "7c78a79b-584a-4278-9d99-a05623f85597"


def test_native_port_uses_fixed_channels_and_retains_live_snapshot(tmp_path, monkeypatch):
    calls = []
    identity = {"pid": 42, "cgroup_path": "/owned"}
    row = {"ActiveState": "active", "MainPID": "42"}

    def stop(owned):
        assert owned == identity
        calls.append("stop")
        row["MainPID"] = "0"

    broker = SimpleNamespace(preflight=lambda: calls.append("preflight"),
                             start=lambda: identity, status=lambda owned: row, stop=stop)
    host = SimpleNamespace(CGROUPS=tmp_path, _cgroup=lambda pid: "/owned",
                           ollama_models=list, _stable=lambda path: {"samples": [0, 1, 2, 3, 4]})
    (tmp_path / "cgroup.controllers").touch()
    monkeypatch.setattr(controls, "pipeline_absent", lambda *a, **k: True)
    monkeypatch.setattr(controls, "historical_pipeline_absent", lambda: True)
    worker = controls.BrokeredPort()
    worker.bind_controls(launcher=broker, inventory_socket=tmp_path / "inventory", inventory_uid=0, host=host)
    worker.plan, worker.control, worker.output = {"name": "fixture"}, tmp_path / "control", tmp_path / "output"
    worker.verify_packet = lambda: calls.append("verify_packet")
    worker.fetch_expected = lambda: {"fixture": True}
    preflight = worker.preflight(worker.plan)
    assert preflight["exclusive_pipeline_checked"] is True
    assert preflight["expected_operation_sha256"] == digest({"fixture": True})
    assert preflight["verified_plan_sha256"] == digest(worker.plan)
    assert worker.launch_registered(worker.plan) == identity
    worker.stop(identity)
    assert calls == ["verify_packet", "preflight", "stop"]


def test_legacy_process_scan_blocks_incompatible_worker(tmp_path):
    worker = tmp_path / "12"
    worker.mkdir()
    (worker / "cmdline").write_bytes(b"python\0/path/exhaustive_ct2l_worker.py\0")
    assert not controls.historical_pipeline_absent(tmp_path)
    (worker / "cmdline").write_bytes(b"python\0/path/ordinary_web.py\0")
    assert controls.historical_pipeline_absent(tmp_path)


def test_registered_preflight_rejects_altered_native_plan(tmp_path):
    expected = {"operation_id": OPERATION, "session_id": "dq-iterative-" + SESSION, "component": "qwen"}
    native = digest(expected)
    plan = {"operation_sha256": native}
    folder = tmp_path / native
    folder.mkdir()
    packet = folder / "pending.json"
    packet.write_text(json.dumps({"expected": expected, "plan": plan}))
    scope = {"profile": "qwen-text", "session_id": SESSION, "native_operation_sha256": native,
             "plan_sha256": digest(plan)}
    key = digest(scope)
    approval = {"operation_sha256": key, "approved": True, "maximum_launches": 1,
                "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()}
    registry = SimpleNamespace(get=lambda request: {"scope": scope, "approval": approval})
    calls = []
    preflight = controls.RegisteredPreflight(registry, tmp_path, packet_uid=os.geteuid(),
                                             probe=lambda *args: calls.append(args) or True)
    native_id, check = preflight.resolve(SESSION, key)
    assert native_id == OPERATION and not calls
    assert check() and calls == [(scope, folder, expected, plan)]
    packet.write_text(json.dumps({"expected": expected, "plan": {**plan, "changed": True}}))
    with pytest.raises(Denied, match="PGX_LAUNCH_PACKET_DIVERGENT"):
        preflight.resolve(SESSION, key)
