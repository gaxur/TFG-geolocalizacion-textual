"""Exclusión y autorización V4 en CPU; sin Docker, CUDA o pesos."""
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_visual_v1 import ContractError, digest, file_digest, native_bytes
from scripts import run_final_visual_v4_supervised as v4


def bundle(tmp_path):
    expected = dict(session_id='fixture', operation_id='1'*64, component='qwen3_vl_final', mode='real',
                    model=v4.MODEL, model_path='/model', policy_sha256=v4.POLICY_SHA256)
    plan = v4.build_plan(expected, files={}, image_id=v4.IMAGE)
    approval = dict(contract_version='atlas-dq53-operator-approval-v1', operation_sha256=digest(expected),
                    plan_sha256=digest(plan), expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                    mode='real', maximum_launches=1, approved=True)
    root = tmp_path/'lease'
    root.mkdir(mode=0o700)
    stage = StageLease(root, host=True)  # raíz ficticia, nunca la del operador
    worker = Mock()
    supervisor = v4.V4Supervisor(state=tmp_path/'state', inbox=tmp_path/'private', lease=stage, worker=worker)
    return expected, plan, approval, stage, worker, supervisor


@pytest.mark.parametrize('condition', ['pending', 'occupied-by-dq', 'consumed'])
def test_v4_fail_closed_before_preflight(tmp_path, condition):
    expected, plan, approval, stage, worker, supervisor = bundle(tmp_path)
    sha = file_digest(native_bytes(approval))
    if condition == 'pending':
        approval['approved'] = False
        sha = file_digest(native_bytes(approval))
    elif condition == 'occupied-by-dq':
        stage.claim({**expected, 'component': 'dq_pilot', 'operation_id': '2'*64}, authorization_sha256='a'*64)
    else:
        (stage.root/f'{digest(expected)}.claim.json').touch()
    with pytest.raises(ContractError):
        supervisor.run(expected, plan, authorization=approval, approved_sha256=sha, output=tmp_path/'out')
    worker.preflight.assert_not_called()
    worker.start.assert_not_called()


def test_v4_isolated_command_and_dq_exclusion(tmp_path):
    expected, plan, _, stage, _, _ = bundle(tmp_path)
    port = v4.V4Port(expected, plan, tmp_path, stage)
    stage.claim(expected, authorization_sha256='a'*64)
    with pytest.raises(ContractError, match='ocupado'):
        stage.claim({**expected, 'component':'dq_pilot', 'operation_id':'2'*64}, authorization_sha256='b'*64)
    cmd = port._create_command()
    for flag, value in {'--network':'none','--ipc':'private','--cap-drop':'ALL','--security-opt':'no-new-privileges',
                        '--gpus':'all','--restart':'no','--pull':'never','--model-key':'qwen3-vl-8b'}.items():
        assert cmd[cmd.index(flag)+1] == value
    assert '--read-only' in cmd and '--privileged' not in cmd
    assert [cmd[i+1].split(':')[-1] for i, flag in enumerate(cmd) if flag == '-v'] == ['ro','ro','ro','ro','rw']
    assert 'armed' in v4.docker.GATE and v4.V4Supervisor.needs_arm(plan)


@pytest.mark.parametrize(('status', 'compliant'), [('STOPPED_MEMORY', False), ('SUCCEEDED', False)])
def test_no_top10_is_published_after_stop_or_bad_postflight(tmp_path, status, compliant):
    proof = {'policy_compliant':compliant}
    result = v4.V4Supervisor._terminal({'operation_id':'fixture'}, {'status':status}, proof, tmp_path/'out')
    assert result['result'] is None
    assert result['status'] == ('FAILED' if status == 'SUCCEEDED' else status)
