"""Transición excepcional del piloto funcional Q3, sin ejecución de modelos."""
import json
from pathlib import Path

from research.dq_pilot_generation_transaction_v1 import GenerationTransaction
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_visual_v1 import digest, digest_text, file_digest, require, visual_operation
from research.dq_pilot_zero_shot_v1 import parse_native_output, validate_native_question
from .dq_iterative_sessions import utcnow
from .dq_supervised_sessions import Terminal, _read_document
from scripts.reissue_dq_q1 import _closed, _read
from scripts.run_dq_cpu_resident import validate_cpu_context

SESSION = 'dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51'
OPERATION = 'bdef5167-0e28-432f-9a70-6f716ba3701a'
ORIGINAL = '¿Cuáles son los tipos de ventanas en las construcciones de la imagen?'
ORIGINAL_SHA = '9f7fe4156c82e3d8712c3c313c95cd3a49b6baf39189d095380e2c9d89d6a207'
RAW_SHA = '20b3617a912dfb978e4cd23139655b2898a007a71e103dc8a84f478098e2aee0'
REFORMULATION = '¿Cómo son las ventanas de los edificios que ves?'
PROVENANCE = 'administrative_reformulation'


def verify_native(run, operation):
    root = run/'execution'
    inp = operation['input']
    tx = GenerationTransaction(root, request_sha256=inp['request_sha256'], request_id=inp['request']['request_id'])
    raw, _, _ = tx.read_private()
    journal = tx.journal()
    documents = {}
    hashes = {}
    for name in ('host-decision.json', 'terminal-commit.json', 'failure.json', 'release.json', 'private/raw-commit.json'):
        path = Path(name)
        blob = _read_document(root/path.parent, path.name)
        documents[name], hashes[name] = json.loads(blob), file_digest(blob)
    host, terminal, failure, release, commit = documents.values()
    refs = dict(raw_output_sha256=RAW_SHA, raw_commit_sha256=hashes['private/raw-commit.json'],
                host_decision_sha256=hashes['host-decision.json'])
    require(digest_text(raw) == RAW_SHA and parse_native_output(raw)['question'] == ORIGINAL
            and digest_text(ORIGINAL) == ORIGINAL_SHA
            and all(doc['request_sha256'] == inp['request_sha256'] for doc in (host, terminal, failure, commit, journal))
            and journal['request_id'] == inp['request']['request_id']
            and journal['state'] == 'TERMINAL_COMMITTED'
            and journal['refs'] == dict(**refs, terminal_status='HOST_REJECTED', terminal_commit_sha256=hashes['terminal-commit.json'])
            and terminal['status'] == 'HOST_REJECTED' and terminal['refs'] == refs
            and host['decision'] == 'REJECT' and host['publishable'] is False and host['public_question'] is None
            and host['raw_commit_sha256'] == refs['raw_commit_sha256']
            and host['reason_codes'] == ['question:internal_reference']
            and failure['code'] == 'PUBLIC_OUTPUT_INVALID' and failure['generate_calls'] == 1
            and failure['retry_permitted'] is False and release['device'] == 'cpu'
            and release['runtime_state'] == 'CLOSED', 'cadena original de rechazo divergente')
    return hashes


def reformulate(supervisor, session_id, request):
    require(session_id == SESSION and request['failed_operation_id'] == OPERATION
            and request['original_question_sha256'] == ORIGINAL_SHA
            and request['original_output_sha256'] == RAW_SHA
            and request['reformulated_question'] == REFORMULATION, 'autorización textual divergente')
    lease = StageLease.for_host()
    run = supervisor.service.session_root.parent/f'dialoguevpr-q3-{OPERATION}'
    require(supervisor.mode == 'real' and supervisor.host_lease_receipts == lease.root, 'StageLease no acreditado')

    def apply(meta, bridge):
        state = bridge['state']
        visual = bridge['visual']['E2']
        require((meta['status'], meta['current_stage'], meta['stop_reason']) ==
                ('failed', 'DQ_E2', 'supervised_dq_pilot_failed')
                and state['controller_state'] == 'FAILED'
                and state['round_index'] == len(state['turns']) == 2
                and bridge['expected'] is None and not state.get('pending_question')
                and not visual.get('generation') and not visual.get('administrative_reformulation'),
                'Q3 fuera de la transición administrativa')
        receipt = bridge['receipts'][OPERATION]
        op, terminal = receipt['operation'], receipt['terminal']
        require(op['session_id'] == SESSION and op['operation_id'] == OPERATION
                and op['stage'] == 'E2' and op['component'] == 'dq_pilot'
                and terminal['status'] == 'FAILED' and terminal['result'] is None
                and terminal == supervisor._file('terminals', f'{OPERATION}.json', Terminal),
                'terminal fallido divergente')
        proof, post_sha = _closed(op, receipt, run, lease, cpu=True, approval_name="operator-authorization.json")
        require(not (Path('/sys/fs/cgroup')/proof['cgroup_path'].lstrip('/')).exists(), 'cgroup anterior sigue presente')
        context = supervisor._visual_context(bridge)
        panel = visual['approved_panel']
        require(panel['panel_review_sha256'] == digest(visual['panel_administrative_authorization'])
                and op == visual_operation(bridge['registration'], state, 'dq_pilot', OPERATION,
                                           context=context, visual=visual), 'contexto E2 divergente')
        validate_cpu_context(op, context, panel)
        require(context == _read(run, 'context.json') and panel == _read(run, 'panel.json'),
                'contexto CPU anterior divergente')
        for row in visual['rows']:
            supervisor._read_visual_blob(row)
        hashes = verify_native(run, op)
        schema_path = Path(__file__).resolve().parents[2]/'schemas/dq_pilot_host_outcome_v1.schema.json'
        # Validación formal del texto administrativo, sin alterar el terminal nativo.
        validate_native_question(f'<think>Administrative text validation.</think><question>{REFORMULATION}</question>',
                                 history_questions=op['input']['request']['history']['prior_questions'],
                                 outcome_schema=json.loads(schema_path.read_text()))
        new_sha = digest_text(REFORMULATION)
        record = dict(contract_version='atlas-dq-admin-reformulation-v1', kind=PROVENANCE,
                      administrative_id=request['client_operation_id'], created_at_utc=utcnow(),
                      source='owner_conversation', approved_textually=True, perceptual_human_review=False,
                      ground_truth_used=False, inference_authorized=False, language='es',
                      original_question=ORIGINAL, original_question_sha256=ORIGINAL_SHA, original_output_sha256=RAW_SHA,
                      failed_operation_id=OPERATION, failed_terminal_sha256=receipt['terminal_sha256'],
                      native_status='HOST_REJECTED', rejection_reason='question:internal_reference',
                      original_artifact_sha256s=hashes, postflight_sha256=post_sha,
                      ranking_sha256=context['ranking_sha256'], panel_sha256=digest(panel),
                      question=REFORMULATION, question_sha256=new_sha)
        visual['administrative_reformulation'] = record
        supervisor._admit_question(meta, bridge, 'E2', dict(source_question=REFORMULATION,
            translated_question=REFORMULATION, translated_question_sha256=new_sha,
            origin=PROVENANCE, administrative_sha256=digest(record)), provenance=PROVENANCE)
        state['turns'][-1]['question_provenance'] = PROVENANCE
        return True

    with lease._guard(reject_busy=True):
        require(not lease.owner.exists(), 'StageLease ocupado')
        return supervisor._change(session_id, apply, operation_id=request['client_operation_id'],
                                  body=[PROVENANCE, request])[0]
