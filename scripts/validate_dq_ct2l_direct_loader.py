"""Compara una ejecución candidata con el ranking E1 ya persistido, fuera de FastAPI."""
import argparse
from pathlib import Path
from uuid import uuid4

from research.dq_pilot53_supervisor import _snapshot_ok
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_supervised_ct2l import (
    CT2LSupervisor, DockerCT2LPort, IMAGE_ID, asset_hashes, launch_plan,
)
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require

# Margen absoluto para cosenos FP32. Un cruce solo es admisible dentro del
# mismo margen en ambos rankings; un cruce mayor invalida la comparación.
COSINE_TOLERANCE = 5e-6


def reference(root):
    packet = root/'ct2l-e1-f730b0ec-packet'/'pending.json'
    expected = read(packet)['expected']
    receipt = root/'inbox'/'terminals'/f"{expected['operation_id']}.json"
    terminal = read(receipt)
    require(terminal['status'] == 'SUCCEEDED' and terminal['stage'] == 'E1'
            and expected['ground_truth_used'] is False
            and terminal['ground_truth_used'] is False
            and terminal['operation_sha256'] == digest(expected), 'referencia E1 inválida')
    return read(packet), receipt, terminal


def compare(reference_result, candidate_result):
    ref, cand = (result['retrievals'][0]['results'] for result in (reference_result, candidate_result))
    result = lambda rows: {r['candidate_id']: r for r in rows}
    a, b = result(ref), result(cand)
    require(len(ref) == len(cand) == len(a) == len(b) == 253 and a.keys() == b.keys(),
            'universo de candidatos divergente')
    score = lambda row: row['cosine_similarity']
    max_delta = max(abs(score(a[k])-score(b[k])) for k in a)
    require(all((a[k]['latitude'], a[k]['longitude']) == (b[k]['latitude'], b[k]['longitude']) for k in a),
            'centros de candidatos divergentes')
    candidate_positions = {r['candidate_id']:i for i,r in enumerate(cand)}
    inversions = ties = 0
    for i,left in enumerate(ref):
        x = left['candidate_id']
        for right in ref[i+1:]:
            y = right['candidate_id']
            if candidate_positions[x] > candidate_positions[y]:
                inversions += 1
                if max(abs(score(a[x])-score(a[y])), abs(score(b[x])-score(b[y]))) <= COSINE_TOLERANCE:
                    ties += 1
    return dict(max_absolute_cosine_delta=max_delta, cosine_tolerance=COSINE_TOLERANCE,
                inversions=inversions, tied_inversions=ties,
                equivalent=max_delta <= COSINE_TOLERANCE and inversions == ties)


def prepare(root, packet):
    prior, _, terminal = reference(root)
    session = f'dq-iterative-{uuid4()}'
    expected = dict(prior['expected'], session_id=session, operation_id=str(uuid4()))
    inp = dict(expected['input'], query_id=f'{session}-E1')
    expected.update(input=inp, input_sha256=digest(inp))
    target = dict(prior['target'], output=str(packet/'worker'), loader='direct_mmap')
    packet.mkdir(mode=0o700)
    files = asset_hashes(expected, target)
    changed = {'worker', 'adapter', 'retrieval', 'targets', 'reclaim_policy', 'host'}
    require({k:v for k,v in files.items() if k not in changed} ==
            {k:v for k,v in prior['plan']['files'].items() if k not in changed}, 'recursos E1 divergentes')
    latest = read(root/'ct2l-e2-reclaim-policy-packet'/'pending.json')['plan']['files']
    implementation_changes = {'worker', 'adapter', 'retrieval', 'targets'}
    require({k:v for k,v in files.items() if k not in implementation_changes} ==
            {k:v for k,v in latest.items() if k not in implementation_changes},
            'guardas y activos de la última operación divergentes')
    plan = launch_plan(expected, files=files, image_id=IMAGE_ID)
    # El plan de aprobación cubre además la referencia y el comparador.
    validation = dict(plan=plan, reference_terminal_sha256=digest(terminal),
                      validation_code_sha256=file_digest(Path(__file__).read_bytes()),
                      cosine_tolerance=COSINE_TOLERANCE)
    publish(packet/'pending.json', native_bytes(dict(expected=expected,target=target,validation=validation)))
    print(dict(operation_id=expected['operation_id'], validation_sha256=digest(validation),
               launch_plan_sha256=digest(plan)))


def run(root, packet, action, approval):
    manifest = read(packet/'pending.json')
    expected, target, validation = (manifest[k] for k in ('expected','target','validation'))
    plan = validation['plan']
    prior, _, terminal = reference(root)
    ref = prior['expected']
    bound_input = dict(ref['input'], query_id=f"{expected['session_id']}-E1")
    require(expected == dict(ref, session_id=expected['session_id'], operation_id=expected['operation_id'],
                             input=bound_input, input_sha256=digest(bound_input))
            and expected['session_id'] != ref['session_id']
            and expected['operation_id'] != ref['operation_id'], 'consulta de validación divergente')
    require(validation['reference_terminal_sha256'] == digest(terminal)
            and validation['validation_code_sha256'] == file_digest(Path(__file__).read_bytes())
            and validation['cosine_tolerance'] == COSINE_TOLERANCE
            and target == dict(prior['target'], output=str(packet/'worker'), loader='direct_mmap')
            and plan['files']['targets'] == digest(target)
            and plan['operation_sha256'] == digest(expected), 'validación divergente')
    lease = StageLease.for_host()
    worker = DockerCT2LPort(expected, plan, target, lease=lease,
                            fetch_expected=lambda: read(packet/'pending.json')['expected'])
    supervisor = CT2LSupervisor(state=packet/'state', inbox=packet/'inbox', lease=lease, worker=worker)
    if action == 'preflight':
        with lease._guard(reject_busy=True):
            require(not lease.owner.exists() and not worker.output.exists()
                    and not (lease.root/f'{digest(expected)}.claim.json').exists(),
                    'StageLease ocupado o validación ya iniciada')
            proof = worker.preflight(plan)
            require(_snapshot_ok(proof) and proof['exclusive_pipeline_checked'] is True
                    and proof['expected_operation_sha256'] == digest(expected)
                    and proof['verified_plan_sha256'] == digest(plan), 'preflight no conforme')
            publish(packet/'preflight.json', native_bytes(dict(proof, status='PASS_NO_INFERENCE')))
            print(dict(status='PASS_NO_INFERENCE', host_available_bytes=proof['host_available_bytes'],
                       memory_psi_avg10=proof['memory_psi_avg10']))
        return
    if action == 'reconcile':
        outcome = supervisor.reconcile(expected, output=worker.output)
    else:
        require(approval is not None, 'falta autorización de validación')
        auth = read(approval)
        require(auth.pop('validation_sha256') == digest(validation), 'autorización de otra validación')
        require(auth['plan_sha256'] == digest(plan), 'autorización de otro plan')
        publish(packet/'authorization.json', approval.read_bytes())
        outcome = supervisor.run(expected, plan, authorization=auth,
                                 approved_sha256=file_digest(native_bytes(auth)), output=worker.output)
    print(dict(status=outcome['status']))
    if outcome['status'] == 'SUCCEEDED':
        report = compare(terminal['result'], outcome['result'])
        publish(packet/'comparison.json', native_bytes(report))
        print(report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','preflight','run-authorized','reconcile'))
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--authorization', type=Path)
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.root.resolve(), args.packet.resolve())
    else:
        run(args.root.resolve(), args.packet.resolve(), args.action, args.authorization)
