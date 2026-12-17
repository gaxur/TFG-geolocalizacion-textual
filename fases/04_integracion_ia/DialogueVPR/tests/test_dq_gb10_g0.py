from datetime import datetime, timezone

import pytest

from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_visual_v1 import ContractError
from scripts.dq_gb10_g0_worker import SHAPE, require_gate
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish
from importlib import import_module

run_dq_gb10_g0 = import_module("fases.04_integracion_ia.DialogueVPR.scripts.run_dq_gb10_g0")
G0Supervisor = run_dq_gb10_g0.G0Supervisor
REFERENCE = run_dq_gb10_g0.REFERENCE
build = run_dq_gb10_g0.build
expected_operation = run_dq_gb10_g0.expected_operation

NOW = datetime(2026, 11, 24, 19, tzinfo=timezone.utc)


def create_case(tmp_path):
    expected = expected_operation()
    plan = build(expected, files={'worker':'a'*64}, image_id=None)
    lease = StageLease(tmp_path/'lease', host=True)
    lease.root.mkdir(mode=0o700)
    output = tmp_path/'execution'
    approval = dict(contract_version='atlas-dq53-operator-approval-v1', operation_sha256=digest(expected),
                    plan_sha256=digest(plan), expires_at='2026-11-24T20:00:00Z', mode='real',
                    maximum_launches=1, approved=True)
    return expected, plan, lease, output, approval


class FixturePort:
    def __init__(self, root, plan, *, tampered=False, pressure=False, cgroup_removed=True):
        self.root = root
        self.plan = plan
        self.tampered = tampered
        self.pressure = pressure
        self.cgroup_removed = cgroup_removed
        self.started = 0

    def preflight(self, plan):
        return dict(host_available_bytes=80*1024**3, host_available_spread_bytes=0, memory_psi_avg10=0.0,
                    foreign_cuda_processes=[], ollama_models=[], blocking_vmstat_deltas={}, disk_free_bytes=1024**3,
                    samples=[{}]*5, exclusive_pipeline_checked=True, expected_operation_sha256=plan['operation_sha256'],
                    verified_plan_sha256=digest(plan))

    def start(self, plan):
        self.started += 1
        unit = f"atlas-dq56-{plan['operation_id']}.service"
        return dict(pid=123, invocation_id='a'*32, unit=unit, cgroup_path=f'/user.slice/{unit}',
                    operation_sha256=plan['operation_sha256'])

    def arm(self, identity):
        publish(self.root/'dq56-control/armed', native_bytes(identity))
        publish(self.root/'packet/plan.json', native_bytes(dict(plan=self.plan, plan_sha256=digest(self.plan))))
        if not self.pressure:
            receipt = dict(contract='dq-gb10-g0-receipt-v1', status='PASS', operation_id=self.plan['operation_id'],
                           operation_sha256=self.plan['operation_sha256'], identity=identity,
                           plan_sha256=REFERENCE if self.tampered else digest(self.plan),
                           checkpoint_loads=0, forwards=0, generations=0,
                           measurements=dict(correct=True, torch='2.11.0+cu130', cuda_build='13.0', capability=[12,1],
                                             gpu='NVIDIA GB10', dtype='bfloat16', operation='scaled_dot_product_attention',
                                             shape=list(SHAPE), cuda_peak_allocated_bytes=32768, cuda_peak_reserved_bytes=65536,
                                             cuda_allocated_after_release_bytes=0, sdpa_cuda_ms=1.0, runtime_setup_ms=2.0, wall_ms=3.0))
            publish(self.root/'execution/receipt.json', native_bytes(receipt))

    def wait(self, identity, *, timeout):
        assert timeout == 30
        if self.pressure:
            return dict(status='STOPPED_MEMORY', stop_reason='host_resource_guard')
        return dict(status='SUCCEEDED', stop_reason=None, monitor_verified=True)

    def stop(self, identity):
        assert self.pressure

    def postflight(self, identity):
        return dict(identity=identity, cgroup_state='removed' if self.cgroup_removed else 'empty',
                    host_snapshot=self.preflight(self.plan), process=dict(execution_id=identity['invocation_id'],
                    terminated=True, running=False, restarting=False, pid=0, exit_code=0, oom_killed=False))


@pytest.mark.parametrize('tampered,pressure,removed,status', [
    (False, False, True, 'SUCCEEDED'), (True, False, True, 'FAILED'),
    (False, True, True, 'STOPPED_MEMORY'), (False, False, False, 'FAILED'),
])
def test_durable_g0_terminal_and_release(tmp_path, tampered, pressure, removed, status):
    expected, plan, lease, output, approval = create_case(tmp_path)
    worker = FixturePort(tmp_path, plan, tampered=tampered, pressure=pressure, cgroup_removed=removed)
    supervisor = G0Supervisor(state=tmp_path/'state', inbox=tmp_path/'inbox', lease=lease, worker=worker)
    seal = file_digest(native_bytes(approval))
    terminal = supervisor.run(expected, plan, output=output, authorization=approval, approved_sha256=seal, now=NOW)
    assert terminal['status'] == status and terminal['release_verified'] is removed
    assert bool(terminal['receipt_sha256']) == (status == 'SUCCEEDED')
    assert lease.owner.exists() is (not removed)
    with pytest.raises(ContractError):
        supervisor.run(expected, plan, output=output, authorization=approval, approved_sha256=seal, now=NOW)
    assert worker.started == 1


def test_reference_hash_cannot_authorize_executable(tmp_path):
    expected, plan, lease, output, approval = create_case(tmp_path)
    worker = FixturePort(tmp_path, plan)
    supervisor = G0Supervisor(state=tmp_path/'state', inbox=tmp_path/'inbox', lease=lease, worker=worker)
    approval['plan_sha256'] = REFERENCE
    with pytest.raises(ContractError, match='autorización'):
        supervisor.run(expected, plan, output=output, authorization=approval,
                       approved_sha256=file_digest(native_bytes(approval)), now=NOW)
    assert not lease.owner.exists() and worker.started == 0


def test_worker_gate_fails_before_torch_with_no_arm(tmp_path):
    _, plan, lease, _, _ = create_case(tmp_path)
    with pytest.raises(FileNotFoundError):
        require_gate(tmp_path, lease.root, plan)
