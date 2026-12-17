"""Procesos Linux triviales; observación cgroup/CUDA explícitamente simulada."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from select import select
from threading import Event

import pytest

from research import dq_pilot_stage_lease_v1 as lease_module
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_v1 import ContractError


def test_supervised_launchers_use_same_checkout_independent_root(tmp_path):
    repo = Path(__file__).resolve().parents[4]
    common = Path(subprocess.check_output(['git', '-C', str(repo), 'rev-parse', '--path-format=absolute',
                                           '--git-common-dir'], text=True).strip())
    root = common.resolve().parent/'.runtime'/'stagelease'
    body = '''
from research.dq_supervised_qwen_cpu import StageLease as qwen
from importlib import import_module\nct2l = import_module('fases.05_experimentos.CT2L.scripts.run_dq_supervised_ct2l').StageLease
from scripts.run_dq_pilot56_host import StageLease as dialogue
print(*(cls.for_host().root for cls in (qwen, ct2l, dialogue)), sep='\\n')
'''
    env = {**os.environ, 'PYTHONPATH': str(repo), 'GIT_DIR': str(tmp_path/'invalid')}
    actual = subprocess.check_output([sys.executable, '-c', body], cwd=tmp_path, env=env, text=True)
    assert actual.splitlines() == [str(root)]*3
    assert root.is_absolute() and root == root.resolve()


def test_competitor_is_rejected_while_atomic_claim_is_in_preflight(tmp_path):
    root = tmp_path/'lease'
    started, proceed = Event(), Event()

    def preflight():
        started.set()
        assert proceed.wait(5)

    operation = dict(session_id='cpu', operation_id='visual')
    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(StageLease(root).claim, operation, authorization_sha256='a'*64, precheck=preflight)
        try:
            assert started.wait(5)
            with pytest.raises(ContractError, match='ocupado'):
                StageLease(root).claim(dict(operation, operation_id='ct2l'), authorization_sha256='b'*64)
        finally:
            proceed.set()
        assert running.result()['operation_id'] == 'visual'


def test_host_lease_survives_supervisor_sigkill(tmp_path, monkeypatch):
    root = tmp_path/'gpu'
    root.mkdir(mode=0o700)
    monkeypatch.setattr(lease_module, 'HOST_GPU_LEASE', root)
    with pytest.raises(ContractError, match='única raíz'):
        StageLease.for_host(tmp_path/'other')
    owner = dict(session_id='cpu', operation_id='qwen', component='qwen', mode='real')
    body = '''
import json, subprocess, sys
from pathlib import Path
from research.dq_pilot_stage_lease_v1 import StageLease
lease = StageLease(Path(sys.argv[1]), host=True)
expected = json.loads(sys.argv[2])
record = lease.claim(expected, authorization_sha256='a'*64)
with subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(20)']) as worker:
    lease.bind_execution(expected, lease=record, execution_id=str(worker.pid), cgroup_path='/cpu-test')
    print(json.dumps([record, worker.pid]), flush=True)
    worker.wait()
'''
    with subprocess.Popen([sys.executable, '-c', body, str(root), json.dumps(owner)], stdout=subprocess.PIPE) as supervisor:
        record, pid = json.loads(supervisor.stdout.readline())
        pidfd = os.pidfd_open(pid)
        restarted = StageLease.for_host()
        contender = dict(owner, operation_id='ct2l', component='crosstext2loc')
        try:
            with pytest.raises(ContractError, match='ocupado'):
                restarted.claim(contender, authorization_sha256='b'*64)
            supervisor.send_signal(signal.SIGKILL)
            assert supervisor.wait(timeout=5) == -signal.SIGKILL
            with pytest.raises(ContractError, match='ocupado'):
                restarted.claim(contender, authorization_sha256='b'*64)
            post = dict(lease_operation_sha256=record['operation_sha256'], exclusive_lease_verified=True,
                        process=dict(execution_id=str(pid), running=True, restarting=False, pid=pid, terminated=False),
                        cuda_pids=[], resource_release_verified=True, worker_close_verified=True,
                        post_exit=dict(cgroup_path='/cpu-test', cgroup_state='populated'))
            with pytest.raises(ContractError, match='liberación física'):
                restarted.release(owner, lease=record, postflight=post)
            assert not select([pidfd], [], [], 0)[0]
            signal.pidfd_send_signal(pidfd, signal.SIGTERM)
            assert select([pidfd], [], [], 5)[0]
            post['process'].update(running=False, pid=0, terminated=True)
            with pytest.raises(ContractError, match='cgroup no acreditado'):
                restarted.release(owner, lease=record, postflight=post)
            post['post_exit']['cgroup_state'] = 'empty'
            post['post_exit']['cgroup_path'] = '/otro-cgroup'
            with pytest.raises(ContractError, match='otra ejecución/cgroup'):
                restarted.release(owner, lease=record, postflight=post)
            post['post_exit']['cgroup_path'] = '/cpu-test'
            restarted.release(owner, lease=record, postflight=post)
            restarted.release(owner, lease=record, postflight=post)
            next_claim = restarted.claim(contender, authorization_sha256='b'*64)
            assert json.loads(restarted.owner.read_bytes()) == next_claim
        finally:
            if not select([pidfd], [], [], 0)[0]:
                signal.pidfd_send_signal(pidfd, signal.SIGKILL)
            os.close(pidfd)
            if supervisor.poll() is None:
                supervisor.kill()
