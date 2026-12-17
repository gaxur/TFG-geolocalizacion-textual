"""Contratos E1 con datos de prueba. Sin sesión activa, permisos, pesos ni cgroups."""
from hashlib import sha256
import json
from types import SimpleNamespace

import pytest

from importlib import import_module

e1 = import_module("fases.04_integracion_ia.CT2L.scripts.development_ct2l_e1")
from scripts import pgx_native_ct2l as ct
from src.tfg_phase0.dialogue_text_blocks import digest, text_digest
_development_ct2l_peak_fixtures = import_module("fases.05_experimentos.Rendimiento.tests.test_development_ct2l_peak")
simulated = _development_ct2l_peak_fixtures.simulated
line = _development_ct2l_peak_fixtures.line


def test_pressure_keeps_totals_separate_from_avg10_and_changes():
    def row(avg, total, scan):
        return dict(host_memory_pressure=dict.fromkeys(("some", "full"), dict(avg10=avg, total_us=total)),
                    vmstat=dict(pgscan_direct=scan, pgsteal_direct=2, pswpin=1, pswpout=2))

    rows = [row(0, 100, 15), row(0.5, 102, 20), row(0, 107, 21)]
    result = e1.pressure_summary(rows, local=False)
    assert result["psi"]["some"] == dict(max_avg10=0.5, start_us=100, end_us=107, delta_us=7)
    assert result["delta_pages"]["pgscan_direct"] == 6
    for invalid in [row(0, 103, 21), row(0, 107, 20), row(float("nan"), 107, 21)]:
        with pytest.raises(ValueError):
            e1.pressure_summary(rows + [invalid], local=False)


@pytest.fixture
def evidence(simulated, tmp_path):
    """El PSI, la lectura simulada y el ranking solo viven en el directorio de pytest."""
    plan, identity, control, exited, _ = simulated
    packet, state = tmp_path / "packet", tmp_path / "state"
    output = packet / "execution"
    output.mkdir(parents=True)
    state.mkdir()
    ids = [f"test-{n:04d}" for n in range(1671)]
    profile = SimpleNamespace(seal=ct.QUALIFIED_ASSETS["profile"], ids=ids,
                              area={"catalog_identity": {"gallery_id": "test", "candidate_count": len(ids)}})
    inp = dict(profile=ct.CPU_PROFILE, text="road", text_sha256=text_digest("road"),
               candidate_order_sha256=digest(ids), assets={k: {"sha256": v} for k, v in ct.QUALIFIED_ASSETS.items()})
    expected = dict(component=plan["component"], stage="E1", operation_id=plan["operation_id"],
                    session_id="test", mode="real", ground_truth_used=False, configuration_sha256=profile.seal,
                    input=inp, input_sha256=digest(inp), policy_sha256=ct.visual.POLICY_SHA256)
    plan = ct.build(expected, files=ct.QUALIFIED_ASSETS, image_id=None)
    op = digest(expected)
    lease = {k: plan[k] for k in ("operation_id", "session_id", "operation_sha256", "component")}
    identity["operation_sha256"] = op
    exited.update(contract="atlas-dq56-supervised-close-v1", operation_sha256=op)
    fp = sha256(line(exited)).hexdigest()
    rows = [json.loads(r) for r in (control / "monitor.jsonl").read_bytes().splitlines()]
    version = "atlas-dq56-memory-monitor-v4-close-v2"
    for row in rows:
        row.update(operation_sha256=op, memory_monitor_version=version, compute_context_count=0, blocking_vmstat_deltas={})
        row["cgroup_memory"]["stat"].update(pgscan=0, pgsteal=0)
    rows[0]["memory_guard_reason"] = "baseline"
    rows[-1].update(worker_exited_sha256=fp, historical_ct2l_guard=dict(warning=None, triggers=[]))
    tail = dict(rows[-1], monotonic_ns=50, cgroup_memory=None, cgroup_memory_current=None)
    (control / "worker-exited.json").write_bytes(line(exited))
    monitor = control / "monitor.jsonl"
    monitor.write_bytes(b"".join(map(line, rows)))
    receipt = e1.peak.capture(plan, identity, control, exited, fp)
    monitor.write_bytes(monitor.read_bytes() + line(tail))
    # Mover únicamente los archivos sintéticos de control.
    target = packet / "dq56-control"
    target.mkdir()
    for path in (monitor, control / "worker-exited.json"):
        path.rename(target / path.name)
    raw = (target / monitor.name).read_bytes()
    armed = dict(identity, host_unit_pid=42, pid=1)
    rank = [dict(candidate_id=k, rank=i, cosine_similarity=1/i, latitude=40, longitude=-3)
            for i, k in enumerate(ids, 1)]
    ranking = dict(rows=rank, reserve=rank[:50], top_k=rank[:10], text_sha256=inp["text_sha256"])
    pre = dict(expected_operation_sha256=op, verified_plan_sha256=digest(plan), exclusive_pipeline_checked=True,
               samples=[rows[0]], foreign_cuda_processes=[], blocking_vmstat_deltas={}, ollama_models=[],
               host_available_bytes=96 * e1.peak.GIB)
    post = dict(lease_operation_sha256=op, policy_sha256=ct.visual.POLICY_SHA256,
                process=dict(execution_id="run", running=False, restarting=False, oom_killed=False,
                             terminated=True, exit_code=0),
                dq_post_exit=dict(identity, cgroup_state="removed", launch_pid=42),
                timed_out=False, cuda_pids=[], resource_release_verified=True, policy_compliant=True,
                exclusive_lease_verified=True, worker_close_verified=True,
                host_snapshot=dict(memory_monitor=dict(sha256=sha256(raw).hexdigest(), bytes=len(raw), version=version)))
    terminal = dict(lease, status="SUCCEEDED", ground_truth_used=False, release_verified=True,
                    runtime_profile=ct.CPU_PROFILE, ranking_sha256=digest(ranking), postflight_sha256=digest(post))
    release = line(dict(lease=lease, execution_id="run", cgroup_state="removed",
                        terminal_sha256=digest(terminal), postflight_sha256=digest(post)))
    payloads = {
        packet / "pending.json": dict(plan=plan, expected=expected),
        target / "lease-claim.json": lease, target / "armed": armed, target / "ct2l-peak.json": receipt,
        target / "close-ack.json": dict(contract=exited["contract"], worker_exited_sha256=fp,
            sample_sha256=sha256(line(rows[-1])).hexdigest(), monotonic_ns=30),
        state / "intent.json": dict(lease=lease, plan=plan, preflight=pre),
        state / "decision.json": dict(terminal=terminal, postflight=post), state / "identity.json": identity,
        output / "ranking.json": ranking,
        output / "receipt.json": dict(identity=armed, operation_sha256=op, model_loads=1, forwards=1,
            device_profile=ct.CPU_PROFILE, cuda_initialized=False, ranking_sha256=digest(ranking), wall_seconds=0.1,
            phase_seconds=dict(preparation=0.02, load=0.01, encode_and_release=0.05, rank_and_persist=0.02)),
    }
    for path, obj in payloads.items():
        path.write_bytes(line(obj))
    return dict(packet=packet, state_dir=state, release_raw=release, operation_sha256=op,
                plan_sha256=digest(plan), release_sha256=sha256(release).hexdigest(),
                ranking_sha256=digest(ranking), profile=profile, peak_sha256=digest(receipt))


def test_measurement_distinguishes_sample_and_peak(evidence):
    result = e1.inspect_e1(**evidence)
    assert result["peak_verified"] and result["peak_bytes"] == 900 > result["sample_max_bytes"] == 600
    assert result["monitor"] == digest(result["samples"]) != result["native_monitor_sha256"]
    assert result["cpu_usage_us"] == 11 and result["swap_current"] == 0
    assert not result["dispatch_allowed"] and not result["authority_verified"] and not result["certifies_composition"]
    diag = e1.inspect_e1(**dict(evidence, peak_sha256=None))
    assert diag["peak_bytes"] is None and not diag["peak_verified"]


@pytest.mark.parametrize("filename,field,value", [
    ("execution/receipt.json", "forwards", 2),
    ("execution/receipt.json", "cuda_initialized", True),
    ("dq56-control/armed", "host_unit_pid", 1),
    ("dq56-control/close-ack.json", "monotonic_ns", 28),
    ("dq56-control/lease-claim.json", "session_id", "other"),
    ("execution/ranking.json", "reserve", []),
])
def test_unbound_measurements_are_rejected(evidence, filename, field, value):
    path = evidence["packet"] / filename
    path.write_bytes(line(dict(json.loads(path.read_bytes()), **{field: value})))
    with pytest.raises(ValueError):
        e1.inspect_e1(**evidence)
