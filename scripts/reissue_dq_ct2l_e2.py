"""Emite el sucesor de CT2L E2 con política revisada, sin lanzamiento."""
import argparse
from pathlib import Path
from uuid import uuid4

from backend.atlas_api.dq_iterative_sessions import IterativeDialogueSessionService
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_v1 import operation, validate_terminal
from research.dq_supervised_ct2l import DockerCT2LPort, IMAGE_ID, asset_hashes, launch_plan
from scripts.prepare_dq_pilot52_visual import digest, native_bytes, publish, read, require


def direct_validation(root, lease):
    from scripts.validate_dq_ct2l_direct_loader import compare, reference

    packet = root/'ct2l-direct-loader-validation'
    manifest = read(packet/'pending.json')
    expected, validation = manifest['expected'], manifest['validation']
    plan = validation['plan']
    sha = digest(expected)
    terminal = read(packet/'inbox'/'terminals'/f"{expected['operation_id']}.json")
    validate_terminal(expected, terminal)
    journal = packet/'state'/sha
    decision = read(journal/'decision.json')
    intent = read(journal/'intent.json')
    release = read(lease.root/f'{sha}.release.json')
    _, _, ref = reference(root)
    require(terminal['status'] == 'SUCCEEDED' and decision['terminal'] == terminal
            and decision['postflight']['resource_release_verified'] is True
            and intent['plan'] == plan and intent['lease'] == release['lease']
            and release['cgroup_state'] == 'removed'
            and release['execution_id'] == terminal['process']['execution_id']
            and release['terminal_sha256'] == digest(terminal)
            and release['postflight_sha256'] == digest(decision['postflight'])
            and manifest['target']['loader'] == 'direct_mmap'
            and plan['files']['targets'] == digest(manifest['target'])
            and validation['reference_terminal_sha256'] == digest(ref), 'validación directa no acreditada')
    report = compare(ref['result'], terminal['result'])
    require(report['equivalent'] and report == read(packet/'comparison.json'), 'validación no equivalente')
    return plan, dict(validation_sha256=digest(validation), validation_terminal_sha256=digest(terminal),
                      validation_release_sha256=digest(release), comparison_sha256=digest(report))


def reissue(root, session_id, *, direct=False):
    lease = StageLease.for_host()
    service = IterativeDialogueSessionService(
        session_root=root/'sessions', enabled=True, supervised_inbox=root/'inbox',
        host_lease_receipts=lease.root)
    supervisor = service.supervisor
    previous_key = 'ct2l_e2_reclaim_policy_reissue' if direct else 'ct2l_e2_instrumented_reissue'
    new_key = 'ct2l_e2_direct_reissue' if direct else 'ct2l_e2_reclaim_policy_reissue'
    prior_packet = root/('ct2l-e2-reclaim-policy-packet' if direct else 'ct2l-e2-instrumented-packet')
    validated_plan, validation_link = direct_validation(root, lease) if direct else (None, {})
    prior = read(prior_packet/'pending.json')
    prior_link = read(prior_packet/'reissue-link.json')
    previous = prior['expected']
    previous_id = previous['operation_id']
    op_sha = digest(previous)
    journal = root/'state'/op_sha
    decision = read(journal/'decision.json')
    terminal = decision['terminal']
    validate_terminal(previous, terminal)
    require(terminal['status'] == 'STOPPED_MEMORY' and terminal['stage'] == 'E2'
            and terminal['component'] == 'crosstext2loc' and previous['session_id'] == session_id
            and read(root/'inbox'/'terminals'/f'{previous_id}.json') == terminal,
            'terminal anterior no elegible')
    intent = read(journal/'intent.json')
    release = read(lease.root/f'{op_sha}.release.json')
    postflight = read(journal/'recovery-release.json')
    require(intent['plan'] == prior['plan'] and intent['lease'] == release['lease']
            and release['terminal_sha256'] == digest(terminal)
            and release['postflight_sha256'] == digest(postflight)
            and postflight['resource_release_verified'] is True and postflight['worker_close_verified'] is True
            and release['execution_id'] == terminal['process']['execution_id']
            and release['cgroup_state'] == 'removed', 'custodia y cierre anterior no acreditados')
    worker = DockerCT2LPort(previous, prior['plan'], prior['target'], lease=lease, fetch_expected=None)
    identity = read(journal/'identity.json')
    state = worker._inspect(identity['container_id'])['State']
    require(state['Status'] == 'exited' and state['Pid'] == 0 and not state['Restarting']
            and not (Path('/sys/fs/cgroup')/identity['cgroup_path'].lstrip('/')).exists(),
            'contenedor anterior o cgroup siguen activos')
    packet = root/('ct2l-e2-direct-loader-packet' if direct else 'ct2l-e2-reclaim-policy-packet')

    def apply(meta, bridge):
        state = bridge['state']
        if recorded := bridge.get(new_key):
            require(recorded == read(packet/'reissue-link.json')
                    and recorded['previous_terminal_sha256'] == digest(terminal)
                    and recorded['plan_sha256'] == digest(read(packet/'pending.json')['plan']),
                    'paquete administrativo divergente')
            return False
        require(meta['status'] == 'failed' and meta['current_stage'] == 'CT2L_E2'
                and meta['stop_reason'] == 'supervised_crosstext2loc_stopped_memory'
                and state['controller_state'] == 'FAILED' and state['round_index'] == 2
                and [row['round_index'] for row in state['rounds']] == [0, 1]
                and bridge['expected'] is None, 'sesión fuera de la transición E2')
        require(bridge.get(previous_key) == prior_link
                and prior_link['operation_id'] == previous_id
                and prior_link['plan_sha256'] == digest(prior['plan']),
                'predecesor fuera del linaje E2')
        require(bridge['receipts'][previous_id] ==
                dict(operation=previous, terminal_sha256=digest(terminal), terminal=terminal),
                'recibo consumido divergente')
        antecedent = supervisor._ct2l_antecedent(bridge, 'E2')
        require(operation(bridge['registration'], state, 'crosstext2loc', previous_id, **antecedent)
                == previous, 'interpretación o historial divergente')
        new_id = str(uuid4())
        expected = operation(bridge['registration'], state, 'crosstext2loc', new_id, **antecedent)
        target = dict(prior['target'], output=str(root/f'ct2l-e2-{new_id}-worker'))
        if direct:
            target['loader'] = 'direct_mmap'
        files = asset_hashes(expected, target)
        policy_changes = {'targets', 'adapter', 'retrieval', 'worker'} if direct else {
            'targets', 'adapter', 'reclaim_policy'}
        if direct:
            require({k:v for k,v in files.items() if k != 'targets'} ==
                    {k:v for k,v in validated_plan['files'].items() if k != 'targets'},
                    'el cargador validado o sus activos cambiaron')
        require({k:v for k,v in files.items() if k not in policy_changes} ==
                {k:v for k,v in prior['plan']['files'].items() if k not in policy_changes},
                'activos de recuperación divergentes')
        plan = launch_plan(expected, files=files, image_id=IMAGE_ID)
        link = dict(previous_operation_id=previous_id, previous_terminal_sha256=digest(terminal),
                    previous_plan_sha256=digest(prior['plan']), release_sha256=digest(release),
                    operation_id=new_id, plan_sha256=digest(plan), **validation_link)
        packet.mkdir(mode=0o700)
        publish(packet/'pending.json', native_bytes(dict(expected=expected, target=target, plan=plan, approved=False)))
        publish(packet/'reissue-link.json', native_bytes(link))
        bridge[new_key] = link
        bridge['expected'] = expected
        supervisor._status(meta, state, 'CT2L_RETRIEVAL', 'pending', 'CT2L_E2')
        supervisor._event(bridge, 'E2_crosstext2loc', 'pending',
                          f'Reemisión administrativa {new_id}; sucede a {previous_id}.', 'CT2L_E2_REISSUED')
        return True

    with lease._guard(reject_busy=True):
        require(not lease.owner.exists(), 'StageLease ocupado')
        meta, _ = supervisor._change(session_id, apply)
    return meta['supervised'][new_key]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--session', required=True)
    parser.add_argument('--direct', action='store_true')
    args = parser.parse_args()
    print(native_bytes(reissue(args.root, args.session, direct=args.direct)).decode().strip())
