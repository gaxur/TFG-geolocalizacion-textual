"""DQ53: contenedor/telemetría simulados; ningún backend de inferencia."""
from importlib import import_module
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import pytest

from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, container_observation, launch_plan
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_v1 import ContractError, validate_terminal
from research.dq_pilot_supervised_visual_v1 import digest, file_digest, from_visual_postflight, native_bytes
flow = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot52_supervised_visual")
base = import_module("fases.04_integracion_ia.Backend.tests.test_dq_pilot46_supervised_sessions")
from scripts.check_dq_pilot53_processor import ARCHIVED_REQUEST, processor_check
from scripts.prepare_dq_pilot53_worker import ROOT, SCHEMA, WORKER, pending_native_documents

NOW = datetime(2026, 11, 22, tzinfo=timezone.utc)


def operation(tmp):
    client, service, sid = flow.start(tmp, dq_policy=POLICY_SHA256)
    flow.retrieve(client, tmp, sid, 'E0')
    flow.receive_panel(client, tmp, sid, 'E0')
    flow.panel_review(client, sid)
    return client, service, sid, base.expected(client, sid)


def binding(expected):
    plan = launch_plan(expected, files={'runtime':expected['configuration_sha256']}, image_id='sha256:'+'c'*64)
    auth = dict(contract_version='atlas-dq53-operator-approval-v1', operation_sha256=digest(expected),
                plan_sha256=digest(plan), expires_at='2026-11-23T00:00:00Z', mode=expected['mode'], maximum_launches=1, approved=True)
    return plan, dict(authorization=auth, approved_sha256=file_digest(native_bytes(auth)), now=NOW)


def test_adaptive_host_plan_keeps_nine_visual_inputs_and_one_launch(tmp_path):
    _, _, _, expected = operation(tmp_path)
    expected["mode"] = "real"
    expected["session_id"] = f"dq-dev-b-flexible-{expected['operation_id']}"
    inp = expected["input"]
    request = inp["request"]
    request.update(session_id=expected["session_id"], visual_profile="B_adaptive",
                   missing_candidate_refs=["C8"])
    request["images"] = [
        {"image_ref": f"I{rank}", "candidate_ref": f"C{rank}"} for rank in range(1, 11) if rank != 8
    ]
    inp["request_sha256"] = file_digest(native_bytes(request))
    expected["input_sha256"] = digest(inp)
    files = {"runtime": expected["configuration_sha256"], "host_runtime": "a" * 64}

    with pytest.raises(ValueError, match="fuera de alcance"):
        launch_plan(expected, files=files, image_id=None)
    plan = launch_plan(expected, files={**files, "grouped_contract": "b" * 64}, image_id=None)
    assert plan["experimental_visual_inputs"] == 9
    assert plan["visual_profile"] == "B_adaptive"
    assert plan["maximum_launches"] == 1
    assert plan["retries"] == 0


def test_adaptive_authorization_uses_the_sealed_image_count():
    seal = "a" * 64
    files = {key: seal for key in ("runtime", "runtime_implementation", "worker", "supervisor",
                                  "panel", "ranking", "processor", "normalized_runtime", "lineage")}
    plan = dict(files=files, request_sha256=seal, configuration_sha256=seal, panel_sha256=seal, ranking_sha256=seal,
                experimental_visual_inputs=9, visual_profile="B_adaptive", execution_variant="gb10_ats_sequential")
    report = {"checkpoint_manifest_sha256": seal, "auxiliary_sha256": {}}
    authorization, envelope = pending_native_documents(
        plan, report, manifest_sha256=seal, checkpoint_path="/checkpoint", output_path="/execution", prior_sha256=seal)
    assert authorization["images"] == 9
    assert authorization["maximum_generate_calls"] == 1
    assert authorization["approved"] is authorization["gpu_authorized"] is False
    assert envelope["authorization_sha256"] == file_digest(native_bytes(authorization))


def snapshot():
    return dict(samples=[{}]*5, host_available_bytes=85*1024**3, host_available_spread_bytes=4096, memory_psi_avg10=0.0,
                foreign_cuda_processes=[], ollama_models=[], blocking_vmstat_deltas={}, disk_free_bytes=1024**3)


class WorkerDouble:
    def __init__(self, status='SUCCEEDED'):
        self.status, self.starts, self.stops = status, 0, 0
        self.safe, self.enough_memory, self.oom = True, True, False

    def preflight(self, plan):
        return {**snapshot(), 'exclusive_pipeline_checked':self.enough_memory,
                'expected_operation_sha256':plan['operation_sha256'], 'verified_plan_sha256':digest(plan)}

    def start(self, plan):
        self.starts += 1
        container = 'a'*64
        return dict(container_name=plan['container_name'], image_id=plan['image_id'], operation_sha256=plan['operation_sha256'],
                    container_id=container, pid=742, cgroup_path=f'/system.slice/docker-{container}.scope')

    def wait(self, identity, *, timeout):
        assert timeout == 300
        if self.status == 'TIMED_OUT':
            raise TimeoutError()
        return dict(status=self.status, stop_reason='psi_cpu_fixture' if self.status == 'STOPPED_MEMORY' else None, monitor_verified=True)

    def stop(self, identity):
        self.stops += 1

    def postflight(self, identity):
        return dict(identity=identity, cgroup_state='empty' if self.safe else 'populated', host_snapshot=snapshot(),
                    process=dict(execution_id=identity['container_id'], terminated=True, running=False, restarting=False, pid=0,
                                 oom_killed=self.oom, exit_code=0 if self.status == 'SUCCEEDED' else 1))


def write_output(expected, output):
    def write(name, doc):
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        blob = native_bytes(doc)
        path.write_bytes(blob)
        return file_digest(blob)

    result = json.loads(flow.visual_postflight_fixture(expected)['output_bytes'])
    req = result['request_sha256']
    result['release_sha256'] = write('release.json', dict(contract_version='dq-pilot14-release-v1', reason='one_shot_complete',
        status='IN_PROCESS_RESIDUAL_ALLOCATIONS', runtime_state='CLOSED', exit_required=True,
        cuda_allocated_after_release_bytes=9568256, cuda_reserved_after_release_bytes=39845888))
    result['raw_commit_sha256'] = write('private/raw-commit.json', dict(request_sha256=req, raw_output_sha256=result['raw_output_sha256'],
        native_output_file_sha256=result['private_output_sha256']))
    result['host_decision_sha256'] = write('host-decision.json', dict(request_sha256=req, decision='ACCEPT', publishable=True,
        public_question=result['question'], raw_commit_sha256=result['raw_commit_sha256']))
    result['telemetry_sha256'] = write('telemetry.json', dict(request_sha256=req, mode='one_shot', generate_calls_total=1, model_loads_total=1))
    result_sha = write('generation-projection.json', result)
    write('terminal-commit.json', dict(contract_version='dq-pilot-generation-terminal-commit-v1', status='PUBLISHED',
        automatic_retry_permitted=False, request_sha256=req, refs=dict(projection_sha256=result_sha,
            **{k:result[k] for k in ('raw_output_sha256','raw_commit_sha256','host_decision_sha256')})))


def test_supervised_residual_is_accepted_by_fastapi_once_after_exit(tmp_path):
    client, _, sid, expected = operation(tmp_path)
    plan, args = binding(expected)
    worker = WorkerDouble()
    output = tmp_path/'worker-result'
    original_start = worker.start
    def start(plan):
        assert (tmp_path/'lease'/'owner.json').is_file()
        write_output(expected, output)
        return original_start(plan)
    worker.start = start
    lease = StageLease(tmp_path/'lease')
    supervisor = VisualSupervisor(state=tmp_path/'supervisor', inbox=tmp_path/'inbox', lease=lease, worker=worker)
    terminal = supervisor.run(expected, plan, output=output, **args)
    assert worker.starts == 1 and terminal['status'] == 'SUCCEEDED' and not lease.owner.exists()
    assert terminal['release']['torch_allocated_bytes'] == 9568256 and terminal['release']['torch_reserved_bytes'] == 39845888
    assert terminal['visual_safety']['dq_post_exit']['cgroup_state'] == 'empty'
    route = flow.private(sid)+'/terminals/'+expected['operation_id']
    first = flow.call(client, route)
    duplicate = flow.call(client, route)
    assert first['applied'] is True and duplicate['applied'] is False
    assert {**first, 'applied':False} == duplicate
    review = flow.get(client, sid)['visual_review']
    assert review['original_en'] == terminal['result']['question'] and review['question_provenance'] == 'cpu_fixture'
    assert supervisor.reconcile(expected, output=output) == terminal and worker.starts == 1
    another = {**expected, 'operation_id':str(uuid4())}
    with pytest.raises(ContractError, match='operación esperada'):
        validate_terminal(another, terminal)
    malformed = deepcopy(terminal)
    malformed['visual_safety'].pop('dq_post_exit')
    with pytest.raises(ContractError, match='no acreditados'):
        validate_terminal(expected, malformed)


@pytest.mark.parametrize('status', ['STOPPED_MEMORY', 'TIMED_OUT', 'FAILED'])
def test_failure_no_question_releases_only_owned_empty_container(tmp_path, status):
    client, _, sid, expected = operation(tmp_path)
    lease = StageLease(tmp_path/'lease')
    worker = WorkerDouble(status)
    worker.safe = False
    output = tmp_path/'unpublished'
    plan, args = binding(expected)
    supervisor = VisualSupervisor(state=tmp_path/'supervisor', inbox=tmp_path/'inbox', lease=lease, worker=worker)
    terminal = supervisor.run(expected, plan, output=output, **args)
    assert terminal['status'] == status and terminal['result'] is None and worker.stops == 1 and lease.owner.exists()
    with pytest.raises(ContractError, match='ocupado'):
        lease.claim({**expected, 'operation_id':str(uuid4())}, authorization_sha256='1'*64)
    flow.call(client, flow.private(sid)+'/terminals/'+expected['operation_id'])
    assert flow.get(client, sid)['current_question'] is None
    worker.safe = True
    restarted = VisualSupervisor(state=tmp_path/'supervisor', inbox=tmp_path/'inbox', lease=lease, worker=worker)
    assert restarted.reconcile(expected, output=output) == terminal and not lease.owner.exists()
    assert restarted.reconcile(expected, output=output) == terminal
    with pytest.raises(ContractError, match='ya consumido'):
        restarted.run(expected, plan, output=output, **args)
    assert worker.starts == 1


def test_preflight_expiry_and_receipt_scoping(tmp_path):
    _, _, _, expected = operation(tmp_path)
    plan, args = binding(expected)
    lease = StageLease(tmp_path/'lease')
    worker = WorkerDouble()
    worker.enough_memory = False
    supervisor = VisualSupervisor(state=tmp_path/'supervisor', inbox=tmp_path/'inbox', lease=lease, worker=worker)
    with pytest.raises(ContractError, match='caducada'):
        supervisor.run(expected, plan, output=tmp_path/'output', **{**args, 'now':datetime(2026, 11, 24, tzinfo=timezone.utc)})
    with pytest.raises(ContractError, match='preflight'):
        supervisor.run(expected, plan, output=tmp_path/'output', **args)
    assert worker.starts == 0 and not lease.owner.exists()


def test_real_contract_needs_container_proof_even_with_torch_zero(tmp_path):
    _, _, _, expected = operation(tmp_path)
    expected = {**expected, 'mode':'real'}
    fixture = flow.visual_postflight_fixture(expected)
    with pytest.raises(ContractError):
        from_visual_postflight(expected, **fixture)


def test_inspect_cgroup_crossing_and_removal(tmp_path):
    _, _, _, expected = operation(tmp_path)
    plan, _ = binding(expected)
    identity = WorkerDouble().start(plan)
    inspect = dict(Id=identity['container_id'], Name='/'+plan['container_name'], Image=plan['image_id'],
        Config=dict(Labels={'atlas.dq.operation-sha256':plan['operation_sha256']}),
        State=dict(Status='exited', Running=False, Restarting=False, Pid=0, ExitCode=0, OOMKilled=False))
    def observed():
        return container_observation(plan, identity, inspect=inspect, cgroup_root=tmp_path, host_snapshot=snapshot())
    assert observed()['cgroup_state'] == 'unverified'
    (tmp_path/'cgroup.controllers').touch()
    assert observed()['cgroup_state'] == 'removed'
    cgroup = tmp_path/identity['cgroup_path'].lstrip('/')
    cgroup.mkdir(parents=True)
    (cgroup/'cgroup.events').write_text('populated 1\nfrozen 0\n')
    assert observed()['cgroup_state'] == 'populated'
    (cgroup/'cgroup.events').write_text('populated 0\nfrozen 0\n')
    assert observed()['cgroup_state'] == 'empty'
    inspect['Config']['Labels']['atlas.dq.operation-sha256'] = '0'*64
    with pytest.raises(ContractError, match='otra operación'):
        observed()


def test_h27_official_processor_and_worker_validate_only(tmp_path, monkeypatch):
    if not {'ATLAS_DQ_HISTORICAL_TEST_ROOT', 'ATLAS_DQ53_TEST_CHECKPOINT'} <= set(os.environ):
        pytest.skip('Processor y worker H27 requieren artefactos locales')
    checkpoint = Path(os.environ['ATLAS_DQ53_TEST_CHECKPOINT'])
    source = Path(os.environ['ATLAS_DQ_HISTORICAL_TEST_ROOT'])/'dq-pilot17-h27-phase-a-v2'
    for key, value in dict(CUDA_VISIBLE_DEVICES='', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1').items():
        monkeypatch.setenv(key, value)
    request = source/'request.json'
    report = processor_check(request, checkpoint, sha256=ARCHIVED_REQUEST)
    assert report['expectation']['input_tokens'] == 3967 and report['expectation']['image_order'] == ['I1','I2','I3','I4']
    document = json.loads(request.read_bytes())
    preflight, prior, manifest = (tmp_path/name for name in ('processor.json','prior-run.json','reference.json'))
    for path, row in ((preflight,report),(prior,{'prior_launch_for_this_check':False}),(manifest,{'historical_reference_only':True})):
        path.write_bytes(native_bytes(row))
    files = {k:file_digest(path.read_bytes()) for k,path in dict(runtime=source/'runtime-source.json', worker=WORKER,
        normalized_runtime=source/'runtime-normalized-v2.json', runtime_implementation=ROOT/'research/dq_pilot_gb10_runtime_v1.py',
        supervisor=ROOT/'research/dq_pilot53_supervisor.py', panel=source/'source-panel.json', ranking=source/'source-ranking.json',
        lineage=source/'source-private-lineage.json', processor=preflight).items()}
    plan = dict(files=files, request_sha256=ARCHIVED_REQUEST, configuration_sha256=files['runtime'],
                panel_sha256=document['source_panel_sha256'], ranking_sha256=document['source_ranking_sha256'])
    output = tmp_path/'must-not-exist'
    auth, envelope = pending_native_documents(plan, report, manifest_sha256=file_digest(manifest.read_bytes()),
        checkpoint_path=str(checkpoint), output_path=str(output), prior_sha256=file_digest(prior.read_bytes()))
    assert auth['approved'] is auth['gpu_authorized'] is False
    auth_file, envelope_file = tmp_path/'authorization.json', tmp_path/'launch-envelope.json'
    auth_file.write_bytes(native_bytes(auth))
    envelope_file.write_bytes(native_bytes(envelope))
    cmd = [sys.executable, str(WORKER), '--validate-only']
    for key, path in dict(request=request, authorization=auth_file, runtime=source/'runtime-source.json',
        normalized_runtime=source/'runtime-normalized-v2.json', panel=source/'source-panel.json', ranking=source/'source-ranking.json',
        lineage=source/'source-private-lineage.json', preflight=preflight, source_package_manifest=manifest, failed_run_manifest=prior,
        launch_envelope=envelope_file, checkpoint_root=checkpoint, output_root=output, outcome_schema=SCHEMA).items():
        cmd += ['--'+key.replace('_','-'), str(path)]
    process = subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=False)
    assert process.returncode == 0, process.stderr
    evidence = json.loads(process.stdout)
    assert evidence['status'] == 'DQ_PILOT17_DEEP_STATIC_VALIDATION_PASS'
    assert evidence['model_loads'] == evidence['generate_calls'] == 0 and evidence['gpu_used'] is False and not output.exists()
