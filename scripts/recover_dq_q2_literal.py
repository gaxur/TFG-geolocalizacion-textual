"""Excepción administrativa local y acotada a la Q2 autorizada; no lanza workers."""
import argparse
import json
from pathlib import Path
import re

from backend.atlas_api.dq_iterative_sessions import IterativeDialogueSessionService, utcnow
from backend.atlas_api.dq_supervised_sessions import Terminal, _read_document
from backend.atlas_api.dq_supervised_visual import LITERAL_RECOVERY_CONTRACT
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_visual_v1 import digest, file_digest, require, visual_operation
from research.dq_pilot_zero_shot_v1 import parse_native_output
from scripts.reissue_dq_q1 import _closed, _read, _verify_cpu_context

SESSION_ID = 'dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51'
OPERATION_ID = '12c0bd04-9eb7-41b8-8b87-73b0b674d955'
OPERATION_SHA = 'ea92cdaf08617eb9d30272abf56057bb0a8e9b966bb51eb351fafd8477a67dca'
TERMINAL_SHA = 'a6f1d37e8d46415f77c964ca5dc1ac670a8fd0931346247027f08d32f27e6896'
PLAN_SHA = 'ddabf532207e231d0b511cd0699bfaa9cf0f718ce4bfcde54b1510c001c432f2'
REQUEST_ID = '7fb3012a-d0fe-421e-9656-c9c620a1d63e'
RELEASE_SHA = '156552c7861814e4d53d370e601258b70d83570e6ccc2d6ca1c986869680e9c4'
RAW_SHA = '32b3dfb0fbcdb12f7da39482a5e0ddd820fa6df350ca56d13d42216ef22e30c8'
QUESTION_SHA = 'f3b949abd621dff71a8e60e2c073c50a9f04ac63d2b7451cf17cb86d244d2a3b'
QUESTION = '¿Qué material se usa para el pavimento en la plaza?'
SPAN = (1933, 1986)
REASON = 'question:not_single_complete'

# Huellas de los artefactos fallidos, no de una proyección aceptada.
FILES = {
    'private/native-output.json': '557e6583951aedc3cf56c3b87ccf790aaeb33ba74169d24fc5fe8af5ad67567e',
    'private/raw-commit.json': '8c8ec98b75c30b55789290a13ed3b4f81ad101b7602553b122d16b88caf91d07',
    'private/generation-metadata.json': '078817ec002a92909d93775ae6cdf29e24697eb50b2c475301ad7051dc505539',
    'host-decision.json': 'd7ec7dbfd673742834a4c51d9fcf66d7d09c6816902845bc1250dcc9f3643c14',
    'failure.json': 'e5987610b5c8ada4dce420c32dd793cc7a7aad6a97352dd8dc9fb728a47840c3',
    'terminal-commit.json': '54480c424e6d79e02a419358ea1ff487042d46f6306864bbc24986e4e0151f6c',
    'release.json': 'd7c7c7d832c4b86a509ff1904498477acb66cdd53a69aafe65bd4be6ae30dd02',
    'request-journal.json': '35333aa74b68a011ae00415bd028fcd671722b9a1dd24de398ec3c513140a733',
}


def literal(raw):
    blob = raw.encode('utf-8')
    require(file_digest(blob) == RAW_SHA, 'SHA-256 de la salida original divergente')
    block = re.fullmatch(rb'\s*<think>([^<>]+)</think>\s*<question>([^<>]+)</question>\s*', blob)
    require(block is not None and parse_native_output(raw)['question'].count('?') == 2,
            'envoltura rechazada divergente')
    first = re.match(rb'\s*([^?]+\?)', block[2])
    require(first is not None and tuple(block.start(2) + n for n in first.span(1)) == SPAN,
            'offsets del primer fragmento divergentes')
    selected = blob[slice(*SPAN)]
    text = selected.decode('utf-8', errors='strict')
    require(file_digest(selected) == QUESTION_SHA and text == QUESTION, 'fragmento no autorizado')
    return text


def verify_native(execution, operation):
    docs = {}
    for name, sha in FILES.items():
        path = Path(name)
        blob = _read_document(execution / path.parent, path.name)
        require(file_digest(blob) == sha, f'artefacto nativo divergente: {name}')
        docs[name] = json.loads(blob)
    request = operation['input']
    require(all(doc['request_sha256'] == request['request_sha256'] for k, doc in docs.items() if k != 'release.json'),
            'artefacto nativo ajeno a la solicitud')
    raw = docs['private/native-output.json']
    host, terminal = (docs[key] for key in ('host-decision.json', 'terminal-commit.json'))
    refs = dict(raw_output_sha256=RAW_SHA, raw_commit_sha256=FILES['private/raw-commit.json'],
                host_decision_sha256=FILES['host-decision.json'])
    commit = docs['private/raw-commit.json']
    journal, failure, release = (docs[key] for key in ('request-journal.json', 'failure.json', 'release.json'))
    require(raw['raw_output_sha256'] == commit['raw_output_sha256'] == RAW_SHA and raw['public'] is False
            and commit['native_output_file_sha256'] == FILES['private/native-output.json']
            and commit['generation_metadata_sha256'] == FILES['private/generation-metadata.json']
            and host['raw_commit_sha256'] == refs['raw_commit_sha256'] and host['decision'] == 'REJECT'
            and host['reason_codes'] == [REASON] and host['publishable'] is False and host['public_question'] is None
            and terminal['status'] == 'HOST_REJECTED' and terminal['automatic_retry_permitted'] is False
            and terminal['refs'] == refs and journal['state'] == 'TERMINAL_COMMITTED'
            and journal['request_id'] == request['request']['request_id']
            and journal['refs'] == dict(**refs, terminal_status='HOST_REJECTED', terminal_commit_sha256=FILES['terminal-commit.json'])
            and failure['code'] == 'PUBLIC_OUTPUT_INVALID' and failure['message'] == REASON and failure['retry_permitted'] is False
            and release['device'] == 'cpu' and release['runtime_state'] == 'CLOSED', 'cadena privada de rechazo divergente')
    return literal(raw['raw_output'])


def recover(supervisor, lease, run):
    require(lease.host and supervisor.mode == 'real' and supervisor.host_lease_receipts == lease.root,
            'StageLease de host no acreditado')

    def apply(meta, bridge):
        state, visual = bridge['state'], bridge['visual']['E1']
        # La excepción es única por sesión: repetir el mismo CLI no vuelve a publicar.
        existing = visual.get('generation') or {}
        if existing.get('contract_version') == LITERAL_RECOVERY_CONTRACT:
            require(existing['administrative_id'] == REQUEST_ID and existing['failed_operation_id'] == OPERATION_ID,
                    'recuperación administrativa divergente')
            return False
        require(meta['status'] == 'failed' and meta['current_stage'] == 'DQ_E1'
                and meta['stop_reason'] == 'supervised_dq_pilot_failed' and state['controller_state'] == 'FAILED'
                and state['round_index'] == len(state['turns']) == 1 and bridge['expected'] is None
                and not state.get('pending_question') and not meta.get('current_question')
                and not existing and not visual.get('dq_terminal_sha256') and not visual.get('question_review'),
                'Q2 no está en fallo elegible')
        require(not lease.owner.exists(), 'StageLease ocupado')
        receipt = bridge['receipts'][OPERATION_ID]
        operation, terminal = receipt['operation'], receipt['terminal']
        require(receipt['terminal_sha256'] == TERMINAL_SHA and digest(operation) == OPERATION_SHA and operation['session_id'] == SESSION_ID
                and operation['operation_id'] == OPERATION_ID and operation['stage'] == 'E1'
                and operation['component'] == 'dq_pilot' and terminal['status'] == 'FAILED'
                and terminal['result'] is None and terminal['process']['exit_code'] == 1
                and supervisor._file('terminals', f'{OPERATION_ID}.json', Terminal) == terminal,
                'terminal consumido divergente')
        require(digest(_read(run/'state'/OPERATION_SHA, 'intent.json')['plan']) == PLAN_SHA, 'plan CPU divergente')
        proof, post_sha = _closed(operation, receipt, run, lease, cpu=True)
        cgroup = Path('/sys/fs/cgroup')
        require((cgroup/'cgroup.controllers').is_file() and not (cgroup/proof['cgroup_path'].lstrip('/')).exists()
                and file_digest(_read_document(lease.root, f'{OPERATION_SHA}.release.json')) == RELEASE_SHA,
                'cgroup no retirado o recibo divergente')
        context = supervisor._visual_context(bridge)
        require(state['original_description'] == meta['description_es'] and visual['panel_review']['approved'] is True
                and visual['approved_panel']['panel_review_sha256'] == digest(visual['panel_review'])
                and operation == visual_operation(bridge['registration'], state, 'dq_pilot', OPERATION_ID,
                                                  context=context, visual=visual), 'contexto sellado E1 divergente')
        _verify_cpu_context(supervisor, bridge, operation, context, visual, run)
        for row in visual['rows']:
            supervisor._read_visual_blob(row)
        text = verify_native(run/'execution', operation)
        visual['generation'] = dict(contract_version=LITERAL_RECOVERY_CONTRACT,
            administrative_id=REQUEST_ID, recorded_at_utc=utcnow(), session_id=SESSION_ID, stage='E1',
            failed_operation_id=OPERATION_ID, failed_operation_sha256=OPERATION_SHA, failed_terminal_status='FAILED',
            failed_terminal_sha256=receipt['terminal_sha256'], native_terminal_status='HOST_REJECTED',
            rejection_reason=REASON, postflight_sha256=post_sha, lease_release_file_sha256=RELEASE_SHA,
            original_output_sha256=RAW_SHA, utf8_byte_range=list(SPAN), question=text, question_sha256=QUESTION_SHA,
            ranking_sha256=context['ranking_sha256'], approved_panel_sha256=digest(visual['approved_panel']),
            original_artifact_sha256s=FILES.copy(), ground_truth_used=False,
            approval=dict(source='owner_conversation', textual_selection_approved=True, native_es_confirmed=True,
                          perceptual_review_approved=False, inference_authorized=False))
        supervisor._status(meta, state, 'AWAITING_QUESTION_REVIEW', 'waiting_review', 'QUESTION_E1')
        supervisor._event(bridge, 'E1_q2_literal_recovery', 'waiting_review',
            'Q2: fragmento literal recuperado de una salida rechazada. Falta la revisión perceptual.', 'DQ_Q2_LITERAL_RECOVERED')
        return True

    with lease._guard(reject_busy=True):
        meta, applied = supervisor._change(SESSION_ID, apply)
    record = meta['supervised']['visual']['E1']['generation']
    return dict(applied=applied, administrative_id=REQUEST_ID, recovery_sha256=digest(record),
                failed_terminal_sha256=record['failed_terminal_sha256'], status=meta['status'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-root', type=Path, required=True)
    parser.add_argument('--apply-authorized-recovery', action='store_true', required=True)
    args = parser.parse_args()
    root = args.runtime_root.resolve(strict=True)
    lease = StageLease.for_host()
    service = IterativeDialogueSessionService(session_root=root/'sessions', enabled=True,
        supervised_inbox=root/'inbox', host_lease_receipts=lease.root)
    print(json.dumps(recover(service.supervisor, lease, root/f'dialoguevpr-q2-{OPERATION_ID}'), sort_keys=True))


if __name__ == '__main__':
    main()
