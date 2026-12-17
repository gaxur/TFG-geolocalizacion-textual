"""Dobles CPU de DQ58. Ninguna aprobación de fixture se escribe o se usa en GB10."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import pytest

from research.dq_pilot53_supervisor import VisualSupervisor, launch_plan
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_v1 import ContractError, Terminal
from importlib import import_module

run_dq_pilot58_historical = import_module("fases.05_experimentos.DialogueVPR.scripts.run_dq_pilot58_historical")
HISTORICAL = run_dq_pilot58_historical.HISTORICAL
HistoricalSupervisor = run_dq_pilot58_historical.HistoricalSupervisor
make_expected = run_dq_pilot58_historical.make_expected
open_package = run_dq_pilot58_historical.open_package
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes
_dq_pilot53_supervisor_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot53_supervisor")
snapshot = _dq_pilot53_supervisor_fixtures.snapshot
write_output = _dq_pilot53_supervisor_fixtures.write_output


@pytest.fixture
def case(tmp_path):
    if 'ATLAS_DQ_HISTORICAL_TEST_ROOT' not in os.environ:
        pytest.skip('Referencia H27 local no configurada')
    archive = Path(os.environ['ATLAS_DQ_HISTORICAL_TEST_ROOT'])
    req = json.loads((archive/'dq-pilot17-h27-phase-a-v2'/'request.json').read_bytes())
    now = datetime.now(timezone.utc)
    expected = make_expected(req, str(uuid4()), (now+timedelta(hours=2)).isoformat())
    plan = launch_plan(expected, files={'runtime':expected['configuration_sha256'], 'host_runtime':'a'*64}, image_id=None)
    approval = dict(contract_version='atlas-dq53-operator-approval-v1', operation_sha256=digest(expected),
        plan_sha256=digest(plan), mode=HISTORICAL, maximum_launches=1, approved=True, expires_at=(now+timedelta(hours=1)).isoformat())
    identity = dict(unit=f"atlas-dq56-{plan['operation_id']}.service", invocation_id='8'*32, pid=1522,
        cgroup_path=f"/user.slice/atlas-dq56-{plan['operation_id']}.service", operation_sha256=digest(expected))
    output = tmp_path/'worker-native'
    worker = Mock()
    worker.preflight.return_value = {**snapshot(), 'exclusive_pipeline_checked':True, 'expected_operation_sha256':digest(expected),
                                     'verified_plan_sha256':digest(plan)}
    worker.start.return_value = identity
    worker.arm.side_effect = lambda _:write_output(expected,output)
    worker.postflight.return_value = dict(identity=identity, cgroup_state='empty', host_snapshot=snapshot(),
        process=dict(execution_id=identity['invocation_id'], terminated=True, running=False, restarting=False,
                     pid=0, exit_code=0, oom_killed=False))
    root = tmp_path/'shared-lease'
    root.mkdir(mode=0o700)
    lease = StageLease(root, host=True)  # Sondas y namespace del host simulados, ningún worker real.
    runner = HistoricalSupervisor(tmp_path/'historical', lease=lease, worker=worker)
    def run(**updates):
        auth = {**approval, **updates}
        return runner.run(expected, plan, authorization=auth, approved_sha256=file_digest(native_bytes(auth)), output=output, now=now)
    return runner, lease, worker, output, expected, plan, run


def test_authorization_and_production_sink_are_fail_closed(case, tmp_path):
    runner, lease, worker, output, expected, plan, run = case
    with pytest.raises(ContractError, match='autorización'):
        run(approved=False)
    with pytest.raises(ContractError, match='autorización'):
        run(expires_at='2099-01-01T00:00:00Z')
    production = VisualSupervisor(state=tmp_path/'prod-state', inbox=tmp_path/'production-inbox', lease=lease, worker=worker)
    with pytest.raises(ContractError, match='modo fuera'):
        production.run(expected, plan, authorization={}, approved_sha256='', output=output)
    assert not (tmp_path/'production-inbox').exists() and not lease.owner.exists()
    worker.start.assert_not_called()
    lease.claim({**expected,'operation_id':str(uuid4())}, authorization_sha256='b'*64)
    with pytest.raises(ContractError, match='ocupado'):
        run()
    worker.preflight.assert_not_called()


@pytest.mark.parametrize(('status','cgroup','success'), [
    ('SUCCEEDED','empty',True), ('SUCCEEDED','populated',False), ('TIMED_OUT','empty',False), ('STOPPED_MEMORY','empty',False),
])
def test_historical_evidence_only_and_release(case, status, cgroup, success):
    runner, lease, worker, output, expected, plan, run = case
    worker.wait.return_value = dict(status=status, monitor_verified=True, stop_reason='fixture-psi' if status == 'STOPPED_MEMORY' else None)
    worker.postflight.return_value['cgroup_state'] = cgroup
    result = run()
    assert bool(result['question_en']) is success
    assert result['production_session'] is False and result['mode'] == HISTORICAL
    assert lease.owner.exists() == (cgroup == 'populated')
    evidence = runner.evidence.read_bytes()
    assert json.loads(evidence) == {**result, 'plan_sha256':digest(plan)}
    with pytest.raises(ValueError):
        Terminal.model_validate_json(evidence)
    assert runner.reconcile(expected, output=output) == result and runner.evidence.read_bytes() == evidence
    worker.start.assert_called_once()


def test_prepared_package_verified_in_host_adapter_without_authorization():
    if 'ATLAS_DQ58_TEST_PACKET' not in os.environ:
        pytest.skip('Paquete DQ58 local no configurado')
    root = Path(os.environ['ATLAS_DQ58_TEST_PACKET'])
    expected, port = open_package(root)
    port.verify_packet()
    assert expected['mode'] == HISTORICAL and not port.output.exists()
    assert not list(root.rglob('*authorization*')) and not list(root.rglob('*launch-envelope*'))
