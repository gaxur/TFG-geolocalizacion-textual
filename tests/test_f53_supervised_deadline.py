from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
import json
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

import pytest


@pytest.mark.parametrize(("exit_at", "exit_code", "cancel_at", "fault", "expected_status", "reason"), [
    (400, 0, None, None, "SUCCEEDED", None),
    (479, 124, None, None, "TIMED_OUT", "supervisor_deadline"),
    (None, None, None, None, "TIMED_OUT", "supervisor_deadline"),
    (None, None, 390, None, "FAILED", "operator_cancelled"),
    (400, 0, None, "rss_at_exit", "SUCCEEDED", None),
    (400, 0, None, "zombie_before_exit", "SUCCEEDED", None),
    (400, 0, None, "rss_while_active", "STOPPED_MEMORY", "fallo de telemetría obligatoria"),
    (400, 0, None, "exit_unconfirmed", "STOPPED_MEMORY", "fallo de telemetría obligatoria"),
    (400, 0, None, "swap_at_exit", "STOPPED_MEMORY", "reclaim o swap cgroup"),
    (400, 0, None, "oom_at_exit", "STOPPED_MEMORY", "OOM cgroup"),
    (400, 0, None, "oom_docker", "STOPPED_MEMORY", "OOM Docker"),
    (400, 0, None, "oom_docker_race", "STOPPED_MEMORY", "OOM Docker"),
    (400, 0, None, "rss_limit", "STOPPED_MEMORY", "RSS excedido"),
    (400, 0, None, "partial_cgroup", "STOPPED_MEMORY", "fallo de telemetría obligatoria"),
    (400, 0, None, "inspect_error", "FAILED", "monitor_error:OSError"),
    (400, 0, None, "incomplete", "FAILED", "incomplete_worker_output"),
    (400, 0, None, "invalid_schema", "FAILED", "incomplete_worker_output"),
    (400, 0, None, "wrong_result", "FAILED", "incomplete_worker_output"),
    (400, 1, None, None, "FAILED", "worker_exit"),
])
def test_cpu_f53_uses_plan_deadline_and_reconciles(tmp_path, monkeypatch, exit_at, exit_code, cancel_at, fault,
                                                   expected_status, reason):
    from src import tfg_phase0

    if find_spec("research") is None:
        pytest.skip("Runtime nativo DQ56 no instalado")
    spec = find_spec("research.dq_supervised_qwen_cpu")
    if spec is None:
        pytest.skip("Puerto nativo Qwen CPU no instalado")
    runtime = Path(spec.origin).parents[1]
    pgx = Path(__file__).resolve().parents[2] / "TFG-geolocalizacion-textual-maplibre-pgx"
    monkeypatch.setattr(tfg_phase0, "__path__", [*tfg_phase0.__path__,
                        *(str(path / "src/tfg_phase0") for path in (runtime, pgx))])
    from backend.atlas_api.dialogue_refinement_native import F53CPUPort, F53CPUSupervisor, digest, qwen
    from research import dq_pilot53_supervisor as supervisor
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts.prepare_dq_pilot52_visual import file_digest, native_bytes, publish
    from src.tfg_phase0.compact_osm_extraction import compact_schema
    from src.tfg_phase0.f5_geographic_extraction import literal_evidence_schema

    lease_root = tmp_path / "lease"
    lease_root.mkdir(mode=0o700)
    lease = StageLease(lease_root, host=True)
    output = tmp_path / "out"
    cancelled = Event()
    now = datetime.now(timezone.utc)
    elapsed = 0
    alive = True
    exit_status = None
    launches = 0
    closing_recheck = False
    container_id = "a" * 64
    cgroup = f"/system.slice/docker-{container_id}.scope"
    cgroup_path = str(qwen.host.CGROUPS.resolve() / cgroup.lstrip("/"))
    inputs = {"prompt_sha256": "a" * 64, "description_sha256": "b" * 64, "session_sha256": "c" * 64,
              "transcript_sha256": "d" * 64, "generation": {"max_new_tokens": 768},
              "native_schema": compact_schema(literal_evidence_schema())}
    expected = {"contract_version": qwen.OPERATION, "session_id": f"dq-iterative-{uuid4()}",
                "stage": "E3", "operation_id": str(uuid4()), "mode": "real", "component": "qwen",
                "model": qwen.QWEN_IDENTITY, "model_revision": qwen.QWEN_IDENTITY["revision"],
                "configuration_sha256": qwen.QWEN_CPU_CONFIG_SHA256, "policy_sha256": qwen.POLICY_B_SHA256,
                "input": inputs, "input_sha256": digest(inputs), "ground_truth_used": False}
    key = digest(expected)
    plan = {"operation_id": expected["operation_id"], "operation_sha256": key, "mode": "real",
            "policy_sha256": qwen.POLICY_B_SHA256, "timeout_seconds": 480, "container_name": "cpu-f53",
            "files": {}, "image_id": qwen.IMAGE}
    identity = {"container_id": container_id, "container_name": plan["container_name"], "image_id": qwen.IMAGE,
                "pid": 42, "cgroup_path": cgroup, "operation_sha256": key}
    psi = {kind: {"avg10": 0, "avg60": 0, "avg300": 0, "total": 0} for kind in ("some", "full")}

    def sample(_pid=None, *, phase, **_):
        nonlocal closing_recheck
        timestamp = int((elapsed + 2) * 10**9)
        group = {"available": phase == "container_running", "errors": [], "path": cgroup_path, "metrics": {
            "memory.swap.current": 0,
            "memory.stat": {name: 0 for name in ("pgscan_direct", "pgsteal_direct", "pswpin", "pswpout")},
            "memory.events": {"oom": 0, "oom_kill": 0}, "memory.pressure": psi,
        }}
        point = {"timestamp": {"utc": now.isoformat(), "monotonic_ns": timestamp},
                "timestamp_end": {"monotonic_ns": timestamp}, "phase": phase, "errors": [],
                "container_id": container_id, "worker_pid": 43 if phase == "container_running" else None,
                "available_kib": 80 * 1024**2, "worker_rss_kib": 1024, "cuda_pids": [], "ollama": False,
                "counters": {name: 0 for name in ("pgscan_direct", "pgsteal_direct", "pswpin", "pswpout", "oom_kill")},
                "host": {"psi": psi}, "cgroup": group}
        if phase == "container_running" and elapsed == 399.5:
            if fault in {"rss_at_exit", "rss_while_active", "swap_at_exit", "oom_at_exit",
                         "partial_cgroup", "inspect_error", "zombie_before_exit", "exit_unconfirmed", "oom_docker_race"}:
                point.update(errors=["worker_rss: "], worker_rss_kib=None)
                closing_recheck = fault not in {"rss_while_active", "zombie_before_exit", "exit_unconfirmed"}
                if fault in {"rss_while_active", "zombie_before_exit", "exit_unconfirmed"}:
                    persist_result()
            if fault == "swap_at_exit":
                group["metrics"]["memory.swap.current"] = 4096
            if fault == "oom_at_exit":
                group["metrics"]["memory.events"]["oom"] = 1
            if fault == "partial_cgroup":
                group["errors"] = ["memory.events: unavailable"]
            if fault == "rss_limit":
                point["worker_rss_kib"] = 2**40
        return point

    def start(port, _plan):
        nonlocal launches
        launches += 1
        port.baseline = sample(phase="preflight")
        # La primera muestra activa debe ser posterior al preflight.
        port.baseline["timestamp"]["monotonic_ns"] -= 10**9
        port.previous = port.baseline
        output.mkdir()
        return identity

    def sleep(seconds):
        nonlocal elapsed
        elapsed += seconds
        if cancel_at is not None and elapsed >= cancel_at:
            cancelled.set()

    monkeypatch.setattr(qwen.QwenCPUPort, "start", start)
    monkeypatch.setattr(qwen, "time", SimpleNamespace(monotonic=lambda: elapsed + 2, sleep=sleep))
    monkeypatch.setattr(qwen, "worker_pid", lambda _pid: 43)
    monkeypatch.setattr(qwen.base, "sample", sample)
    monkeypatch.setattr(supervisor, "_snapshot_ok", lambda _snapshot: True)
    monkeypatch.setattr("backend.atlas_api.dialogue_refinement_native.monotonic_ns", lambda: 2 * 10**9)

    def persist_result():
        raw = "{}" if fault == "invalid_schema" else '{"e":[],"r":[]}'
        result = {**{k: expected[k] for k in ("stage", "session_id", "model")},
                  **{k: inputs[k] for k in ("description_sha256", "session_sha256",
                                           "transcript_sha256", "prompt_sha256")},
                  "text": raw, "raw_output": raw, "text_sha256": qwen.digest_text(raw),
                  "duration_ms": 400_000}
        if fault == "wrong_result":
            result["stage"] = "E2"
        publish(output / "result.json", native_bytes({"operation_sha256": key, "result": result}))
        publish(output / "worker-cpu.json", native_bytes({
            "operation_sha256": key, "device": "cpu", "dtype": "bfloat16", "model_loads": 1,
            "inferences": 1, "result_sha256": digest(result), "load_ms": 10, "inference_ms": 400_000,
            "input_tokens": 100, "output_tokens": 2,
            "stop_reason": "token_limit" if fault == "incomplete" else "eos",
        }))

    def command(*args, timeout):
        import subprocess

        nonlocal closing_recheck
        assert args == ("docker", "wait", container_id) and 0 < timeout <= .5
        if fault == "exit_unconfirmed":
            raise subprocess.TimeoutExpired(args, timeout)
        assert fault == "zombie_before_exit"
        closing_recheck = True

    monkeypatch.setattr(qwen.host, "command", command)

    class Port(F53CPUPort):
        def preflight(self, _plan):
            return {"exclusive_pipeline_checked": True, "expected_operation_sha256": key,
                    "verified_plan_sha256": digest(plan)}

        def arm(self, observed):
            assert observed == identity and lease.owner.exists()

        def _inspect(self, _cid):
            nonlocal alive, exit_status, closing_recheck
            if closing_recheck and fault == "inspect_error":
                raise OSError("Docker no disponible")
            if alive and exit_at is not None and (closing_recheck or elapsed >= exit_at):
                closing_recheck = False
                alive, exit_status = False, exit_code
                if exit_code == 0 and not (output / "worker-cpu.json").exists():
                    persist_result()
            return {"State": {"Status": "running" if alive else "exited",
                              "OOMKilled": not alive and fault in {"oom_docker", "oom_docker_race"}, "Restarting": False,
                              "Running": alive, "Pid": identity["pid"] if alive else 0, "ExitCode": exit_status}}

        def _worker_state(self, pid):
            assert pid == 43
            return "S" if fault == "rss_while_active" else "Z"

        def stop(self, observed):
            nonlocal alive, exit_status
            assert observed == identity and lease.owner.exists()
            if alive:
                alive, exit_status = False, 143

        def postflight(self, observed):
            assert not alive and observed == identity and lease.owner.exists()
            return {"identity": observed, "cgroup_state": "removed", "host_snapshot": {"foreign_cuda_processes": []},
                    "process": {"execution_id": container_id, "terminated": True, "running": False,
                                "restarting": False, "pid": 0, "exit_code": exit_status, "oom_killed": False}}

    port = Port(expected, plan, {"model": str(tmp_path), "output": str(output)}, lease=lease,
                fetch_expected=lambda: expected, cancelled=cancelled)
    native = F53CPUSupervisor(state=tmp_path / "state", inbox=tmp_path / "inbox", lease=lease, worker=port)
    native.build_plan = lambda *_args, **_kw: plan
    approval = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": key,
                "plan_sha256": digest(plan), "expires_at": (now + timedelta(minutes=5)).isoformat(),
                "mode": "real", "maximum_launches": 1, "approved": True}
    terminal = native.run(expected, plan, authorization=approval, approved_sha256=file_digest(native_bytes(approval)),
                          output=output, now=now)
    verdict = json.loads((native.state / key / "verdict.json").read_bytes())
    assert (terminal["status"], verdict["stop_reason"]) == (expected_status, reason)
    assert ("memory_close" in verdict) == (fault in {"rss_at_exit", "zombie_before_exit", "swap_at_exit", "oom_at_exit"})
    if fault == "rss_at_exit":
        assert verdict["memory_close"]["sample"]["worker_rss_kib"] is None
        assert verdict["memory_close"]["container_state"]["ExitCode"] == 0
    release = json.loads((lease.root / f"{key}.release.json").read_bytes())
    assert not lease.owner.exists()
    assert release["terminal_sha256"] == digest(terminal) and release["cgroup_state"] == "removed"
    assert native.reconcile(expected, output=output) == terminal
    assert launches == 1 and elapsed >= 390
    assert qwen.LIMITS["timeout_seconds"] == 360
