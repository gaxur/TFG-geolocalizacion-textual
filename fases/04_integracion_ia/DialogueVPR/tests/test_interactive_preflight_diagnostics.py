from contextlib import nullcontext
from datetime import datetime
import json
from pathlib import Path
from threading import Event
from time import monotonic_ns
from types import SimpleNamespace

import pytest

from backend.atlas_api.dialogue_workers import StageStopped


@pytest.fixture
def native(monkeypatch, tmp_path):
    from src import tfg_phase0

    pytest.importorskip("research")
    pgx = Path(__file__).resolve().parents[5] / "TFG-geolocalizacion-textual-maplibre-pgx/src/tfg_phase0"
    monkeypatch.setattr(tfg_phase0, "__path__", [*tfg_phase0.__path__, str(pgx)])
    from backend.atlas_api import dialogue_expansion_native, dialogue_native

    monkeypatch.setattr(dialogue_native.host, "CGROUPS", tmp_path)
    (tmp_path / "cgroup.controllers").touch()
    provider = dialogue_native.host.ProcSampleProvider
    monkeypatch.setattr(provider, "sample", lambda *_args, **_kwargs: {
        "host_available_bytes": 4321, "memory_psi_avg10": 0.75,
    })
    return dialogue_native, dialogue_expansion_native


def rejected_proof(native, plan):
    policy = native.visual.POLICY
    available = policy.minimum_host_available_bytes - 1
    return {"host_available_bytes": available, "host_available_spread_bytes": 0,
            "memory_psi_avg10": policy.maximum_psi_avg10, "foreign_cuda_processes": [], "ollama_models": [],
            "blocking_vmstat_deltas": {}, "disk_free_bytes": policy.minimum_disk_free_bytes,
            "exclusive_pipeline_checked": True, "expected_operation_sha256": plan["operation_sha256"],
            "verified_plan_sha256": native.digest(plan), "samples": [
                {"monotonic_ns": monotonic_ns(), "host_available_bytes": available,
                 "memory_psi_avg10": policy.maximum_psi_avg10} for _ in range(5)
            ]}


@pytest.mark.parametrize("fault", ["pressure", "incomplete_probe", "lease_busy"])
def test_text_admission_records_private_rejection_without_approval(native, tmp_path, fault):
    diagnostics, expansion = native
    expected = {"operation_id": "check"}
    plan = {"operation_sha256": diagnostics.digest(expected)}
    proof = rejected_proof(diagnostics, plan)
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json", _guard=lambda **_: nullcontext())
    if fault == "lease_busy":
        lease.owner.touch()

    def preflight(_plan, *, observe):
        observe("cgroup", None, None, {"unit_load_state": "not-found"})
        observe("sample", None, None, proof["samples"][0])
        if fault == "incomplete_probe":
            raise OSError("No se pudo leer PSI")
        for sample in proof["samples"][1:]:
            observe("sample", None, None, sample)
        return proof

    workers = object.__new__(expansion.ExpansionWorkers)
    workers.root, workers.lease = tmp_path, lease
    workers.approval = SimpleNamespace(prepare=lambda _op, stage, **kwargs: kwargs["preflight"](stage.plan))
    workers.text = lambda *_: (SimpleNamespace(expected=expected, plan=plan, output=tmp_path / "execution"),
                               SimpleNamespace(preflight=preflight))
    operation = {"stage": "text", "operation_id": "text-test", "session_id": "offline-test"}
    with pytest.raises(StageStopped, match="Preflight no conforme|No se pudo leer PSI|StageLease ocupado"):
        workers.prepare_stage(operation, {}, Event())

    directory = tmp_path / operation["operation_id"]
    receipt_path = directory / "preparation-error.json"
    receipt = json.loads(receipt_path.read_text())
    assert receipt_path.stat().st_mode & 0o077 == 0
    assert receipt["code"] == "PREFLIGHT_FAILED"
    assert receipt["operation_sha256"] == plan["operation_sha256"]
    assert receipt["stage_lease"]["owner_present"] == (fault == "lease_busy")
    assert receipt["stage_lease"]["operation_claim_present"] is False
    assert receipt["cgroup"]["v2_controllers_available"] is True
    assert receipt["host_at_rejection"]["host_available_bytes"] == 4321
    assert receipt["host_at_rejection"]["memory_psi_avg10"] == 0.75
    assert not (directory / "interactive-approval.json").exists()
    assert not (directory / "authorization.request.json").exists()
    assert not (directory / "execution").exists()

    failures = {item["criterion"]: item for item in receipt["failures"]}
    if fault == "pressure":
        limit = diagnostics.visual.POLICY.maximum_psi_avg10
        assert failures["memory_psi_high_or_unverified"]["observed"] == limit
        assert failures["memory_psi_high_or_unverified"]["threshold"] == {"exclusive_maximum": limit}
        assert failures["host_available_below_threshold"]["observed"] == proof["host_available_bytes"]
        assert len(receipt["samples"]) == 5
    elif fault == "incomplete_probe":
        assert failures["worker_preflight"]["reason"] == "No se pudo leer PSI"
        assert receipt["cgroup"]["unit_load_state"] == "not-found"
        assert len(receipt["samples"]) == 1
        assert datetime.fromisoformat(receipt["samples"][0]["observed_at_utc"]).utcoffset() is not None
    else:
        assert failures["stage_lease_or_operation_consumed"]["observed"] == ["stage_lease_owner"]
        assert receipt["samples"] == []


def test_live_preflight_reports_rejection_and_preserves_supervisor_verdict(native, tmp_path):
    diagnostics, _ = native
    plan = {"operation_sha256": "operation-sha"}
    proof = rejected_proof(diagnostics, plan)
    assert not diagnostics.visual._snapshot_ok(proof)
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json")
    port = SimpleNamespace(preflight=lambda _: proof)
    diagnostics.record_live_preflight(lease, port, tmp_path)
    assert port.preflight(plan) is proof
    assert not diagnostics.visual._snapshot_ok(proof)
    receipt = json.loads((tmp_path / "live-preflight-error.json").read_text())
    assert receipt["phase"] == "live"
    assert len(receipt["failures"]) == 2


@pytest.mark.parametrize("fault", [None, "cgroup"])
def test_cuda_port_uses_same_preflight_guards_when_observed(native, tmp_path, monkeypatch, fault):
    diagnostics, _ = native
    from scripts import dq56_host_close

    expected = {"operation_id": "offline-cuda"}
    plan = {**expected, "operation_sha256": diagnostics.digest(expected)}
    port = dq56_host_close.ClosingHostPort(plan=plan, packet=tmp_path, checkpoint=None,
                                         control=tmp_path / "dq56-control", output=tmp_path / "execution",
                                         fetch_expected=lambda: expected, lease=None)
    monkeypatch.setattr(port, "verify_packet", lambda: None)
    monkeypatch.setattr(dq56_host_close.shutil, "which", lambda *args, **kwargs: "/mock/tool")
    unit = "loaded" if fault else "not-found"
    monkeypatch.setattr(diagnostics.host, "_unit", lambda _: {"LoadState": unit, "ControlGroup": ""})
    monkeypatch.setattr(diagnostics.host, "ollama_models", lambda: [])
    monkeypatch.setattr(diagnostics.host, "_other_pipeline_absent", lambda: True)
    calls = []
    monkeypatch.setattr(diagnostics.host, "command", lambda *args: calls.append(args))
    proof = rejected_proof(diagnostics, plan)

    def stable(_directory, *, on_sample=None):
        if on_sample is not None:
            for sample in proof["samples"]:
                on_sample(sample)
        return {key: proof[key] for key in ("samples", "host_available_bytes", "memory_psi_avg10")}

    monkeypatch.setattr(diagnostics.host, "_stable", stable)
    events = []
    if fault:
        with pytest.raises(ValueError, match="unidad/cgroup no disponible"):
            port.preflight(plan)
        with pytest.raises(ValueError, match="unidad/cgroup no disponible"):
            port.preflight(plan, observe=lambda *args: events.append(args))
        assert events[1] == ("unit_load_state", "loaded", "not-found", None, "unidad/cgroup no disponible")
        assert calls == []
    else:
        assert port.preflight(plan) == port.preflight(plan, observe=lambda *args: events.append(args))
        assert calls[0] == calls[1]
        assert [event[0] for event in events] == ["cgroup", *["sample"] * 5]
