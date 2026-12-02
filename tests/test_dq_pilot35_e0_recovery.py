"""Recuperación contractual CPU: sin modelos, GPU o contenedores reales."""
import copy
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import dq_pilot35_e0_recovery as contract
from scripts import run_dq_pilot35_qwen_e0 as launcher
from scripts import run_dq_pilot35_qwen_e0_worker as worker
from scripts import run_dq_pilot32_qwen_e0_worker as old_worker
from scripts.dq_pilot32_e0_contract import (
    GEN, LIMITS, MODEL, SESSION, adapt, canonical, digest, hashes, write,
)
from src.tfg_phase0.dialogue_freetext_v1 import build_freetext_prompt, render_literal_transcript


class RecoveryTests(unittest.TestCase):
    baseline = dict(available_kib=100*1024**2, psi=0, ollama=False, cuda_pids=[], worker_rss_kib=0,
                    counters={k: 0 for k in launcher.base.COUNTERS})
    stopped = dict(Running=False, Restarting=False, Pid=0, ExitCode=137, OOMKilled=False)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.package = self.root/'pending'
        self.package.mkdir()
        self.state = self.root/'state'
        self.state.mkdir(mode=0o700)
        self.model = self.root/'model'
        self.model.mkdir()
        self.session = dict(session_id=SESSION, description_es='Estoy en una plaza amplia rodeado de edificios',
                            description_sha256=contract.DESCRIPTION_HASH, status='waiting_authorization',
                            current_stage='QWEN_E0', gpu_used=False, search_executed=False, controller_root=None)
        self.session['session_sha256'] = digest(canonical(self.session))
        transcript = render_literal_transcript(self.session['description_es'], [])
        prompt = build_freetext_prompt(transcript)
        self.legacy = dict(schema_version='1.0', contract_version='dq-pilot28-qwen-e0-request-v1',
            session_id=SESSION, stage='E0', description_sha256=contract.DESCRIPTION_HASH,
            transcript=transcript, transcript_sha256=digest(transcript.encode()), prompt=prompt,
            prompt_sha256=digest(prompt.encode()), model=MODEL, prompt_version=MODEL['prompt_version'],
            generation=dict(do_sample=False, temperature=None, max_new_tokens=256, enable_thinking=False),
            constraints=dict(ground_truth_used=False, network_permitted=False, downloads_permitted=False,
                             training_permitted=False, automatic_retries=0, fallbacks=0))
        self.history = dict(contract_version=contract.VERSION+'-previous-attempt-v1', session_id=SESSION,
            previous_output=str(contract.PREVIOUS), status='FAILED', container_name=contract.PREVIOUS_CONTAINER,
            container_id=contract.PREVIOUS_CONTAINER_ID, container_state=self.stopped,
            cuda_compute_pids=[], files_sha256=contract.PREVIOUS_HASHES)
        self.attempt = dict(contract_version=contract.VERSION+'-attempt-v1', attempt_id=contract.attempt_id(),
            attempt_number=2, session_id=SESSION, stage='QWEN_E0', description_sha256=contract.DESCRIPTION_HASH,
            kind='MANUAL_OPERATOR_REQUESTED_SECOND_ATTEMPT', automatic_retry=False, gpu_authorized=False,
            status='PREPARED_WAITING_OPERATOR_AUTHORIZATION', created_at_utc='2026-11-20T16:00:00+00:00',
            previous_attempt_sha256=digest(canonical(self.history)))
        self.code = {'scripts/dq_pilot32_e0_contract.py': 'a'*64, 'scripts/dq_pilot35_e0_recovery.py': 'b'*64}
        self.request = contract.request_for(self.legacy, self.session, self.attempt, self.history)
        for name, obj in [('session', self.session), ('legacy-request', self.legacy), ('attempt', self.attempt),
                          ('previous-attempt', self.history), ('request', self.request)]:
            write(self.package/f'{name}.json', obj)
        self.plan = contract.plan_for(self.package, self.model, self.code, digest((self.package/'request.json').read_bytes()),
                                      self.attempt, self.history, self.state)
        write(self.package/'plan.json', self.plan)
        write(self.package/'authorization.pending.json', contract.pending(self.package))

    def approval(self):
        return {**contract.pending(self.package), 'approved': True, 'gpu_authorized': True,
                'status': 'OPERATOR_AUTHORIZED', 'expires_at_utc': '2099-11-20T00:00:00Z'}

    def register(self):
        with patch.object(launcher, 'STATE', self.state):
            (self.state/SESSION).mkdir(mode=0o700)
            write(launcher.registry(), launcher.registration(self.package))

    def test_worker_contract_valid_without_model(self):
        with patch.object(contract, 'verify_snapshot') as snapshot:
            actual = contract.validate(self.package, self.model)
        self.assertEqual(actual, self.request)
        snapshot.assert_called_once_with(self.model, full=True)

    def test_inference_semantics_identical(self):
        previous = adapt(self.legacy, self.session)
        for key in ('generation', 'prompt', 'prompt_sha256', 'transcript', 'transcript_sha256', 'model', 'limits'):
            self.assertEqual(self.request[key], previous[key])
        self.assertIs(worker.generate, old_worker.generate)
        self.assertIs(worker.tokenize, old_worker.tokenize)
        self.assertEqual(self.request['generation'], GEN)
        self.assertEqual(self.plan['limits'], LIMITS)

    def test_modified_session_or_description_rejected(self):
        for key, value in [('session_id', 'another'), ('status', 'cancelled'), ('description_es', 'otra descripción')]:
            changed = {**self.session, key: value}
            changed['session_sha256'] = digest(canonical({k:v for k,v in changed.items() if k != 'session_sha256'}))
            with self.subTest(key=key), self.assertRaises(ValueError):
                contract.request_for(self.legacy, changed, self.attempt, self.history)

    def test_wrong_attempt_and_automatic_retry_rejected(self):
        for mutation in ({'attempt_number': 1}, {'attempt_id': 'old-id'}, {'automatic_retry': True},
                         {'gpu_authorized': True}, {'previous_attempt_sha256': '0'*64}):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                contract.identity({**self.attempt, **mutation}, self.history)

    def test_predecessor_not_closed_or_changed_rejected(self):
        for mutation in ({'status': 'COMPLETED'}, {'files_sha256': {**contract.PREVIOUS_HASHES, 'terminal-commit.json': '0'*64}},
                         {'container_state': {**self.stopped, 'Running': True, 'Pid': 123}}, {'cuda_compute_pids': [123]}):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                contract.validate_history({**self.history, **mutation})

    def test_altered_request_rejected_before_snapshot(self):
        for key, value in [('attempt_id', contract.attempt_id()), ('prompt', 'alterado'),
                           ('generation', {**GEN, 'max_new_tokens': 257}), ('model', {**MODEL, 'revision': 'wrong'})]:
            (self.package/'request.json').write_bytes(canonical({**self.request, key: value}))
            with self.subTest(key=key), patch.object(contract, 'verify_snapshot') as snapshot, self.assertRaises(ValueError):
                contract.validate(self.package, self.model)
            snapshot.assert_not_called()

    def test_plan_path_and_timeout_changes_rejected(self):
        for changed in ({**self.plan, 'paths': {**self.plan['paths'], 'host_output': str(contract.PREVIOUS)}},
                        {**self.plan, 'limits': {**LIMITS, 'timeout_seconds': 361}},
                        {**self.plan, 'inference_contract_sha256': '0'*64}):
            (self.package/'plan.json').write_bytes(canonical(changed))
            with self.assertRaises(ValueError), patch.object(contract, 'verify_snapshot'):
                contract.validate(self.package, self.model)

    def test_authorization_is_attempt_specific_single_use(self):
        approval = self.approval()
        contract.validate_authorization(self.package, approval)
        for changed in ({'attempt_id': contract.attempt_id()}, {'attempt_number': 1}, {'authorization_consumed': True},
                        {'expires_at_utc': '2026-01-01T00:00:00Z'}, {'plan_sha256': 'wrong'},
                        {'contract_version': 'dq-pilot32-qwen-e0-authorization-v1'}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                contract.validate_authorization(self.package, {**approval, **changed})

    def test_wrong_worker_runtime_paths_rejected(self):
        with patch.object(contract, 'verify_snapshot') as snapshot, self.assertRaisesRegex(ValueError, 'rutas runtime'):
            contract.validate(self.package, self.model, execute=True)
        snapshot.assert_not_called()

    def test_authorized_worker_validation_and_claim_binding_cpu(self):
        approval = self.approval()  # Fixture CPU; no aprobación del operador ni ejecución real.
        payload = {p.name: json.loads(p.read_text()) for p in self.package.iterdir()}
        package_hashes = hashes(self.package)
        payload['authorization.approved.json'] = approval
        approved_bytes = canonical(approval)+b'\n'
        payload['claim.json'] = dict(session_id=SESSION, attempt_id=self.request['attempt_id'], attempt_number=2,
                                    **package_hashes, authorization_sha256=digest(approved_bytes))
        with patch.object(contract, 'read', side_effect=lambda p: payload[p.name]), \
                patch.object(contract, 'hashes', return_value=package_hashes), \
                patch.object(Path, 'read_bytes', return_value=approved_bytes), \
                patch.object(contract, 'verify_snapshot') as snapshot:
            self.assertEqual(contract.validate(Path('/pilot'), Path('/model'), execute=True), self.request)
            snapshot.assert_called_once()
            payload['claim.json']['attempt_id'] = contract.attempt_id()
            with self.assertRaisesRegex(ValueError, 'reserva de intento'):
                contract.validate(Path('/pilot'), Path('/model'), execute=True)

    def test_docker_layout_new_worker_same_safety(self):
        args = launcher.docker_create('new-attempt', self.package, self.root/'output')
        self.assertIn('--network=none', args)
        self.assertIn('--pull=never', args)
        self.assertIn('scripts.run_dq_pilot35_qwen_e0_worker', args)
        self.assertTrue(any('run_dq_pilot32_qwen_e0_worker.py' in a for a in args))
        self.assertTrue(any('dq_pilot35_e0_recovery.py' in a for a in args))
        self.assertFalse(any('ct2l' in a.lower() for a in args))

    def test_missing_registry_rejected(self):
        with patch.object(launcher, 'STATE', self.state), patch.object(contract, 'verify_snapshot'), \
                patch.object(launcher.base, 'MODEL_PATH', self.model), \
                patch.object(launcher, 'code_hashes', return_value=self.code), self.assertRaises(FileNotFoundError):
            launcher.validate_package(self.package)

    def test_registry_binds_package_and_attempt(self):
        self.register()
        with patch.object(launcher, 'STATE', self.state), patch.object(contract, 'verify_snapshot'), \
                patch.object(launcher.base, 'MODEL_PATH', self.model), \
                patch.object(launcher, 'code_hashes', return_value=self.code), \
                patch.object(launcher.base, 'durable', return_value=(self.package/'session.json').read_bytes()), \
                patch.object(launcher, 'previous_history', return_value=self.history):
            self.assertEqual(launcher.validate_package(self.package), self.request)
        other = self.root/'other'
        other.mkdir()
        for p in self.package.iterdir():
            (other/p.name).write_bytes(p.read_bytes())
        with self.assertRaisesRegex(ValueError, 'rutas host'), patch.object(contract, 'verify_snapshot'):
            contract.validate(other, self.model)

    def test_second_preparation_not_duplicated(self):
        self.register()
        with patch.object(launcher, 'STATE', self.state), self.assertRaisesRegex(ValueError, 'ya preparado'):
            launcher.prepare(self.root/'new-pending')

    def test_preflight_stops_at_first_swap_divergence(self):
        bad = {**self.baseline, 'counters': {**self.baseline['counters'], 'pswpin': 1}}
        samples = []
        with patch.object(launcher.time, 'sleep'), patch.object(launcher.base, 'sample', side_effect=[self.baseline, bad]) as read_sample, \
                self.assertRaisesRegex(ValueError, 'swap'):
            launcher.preflight(samples, count=10)
        self.assertEqual(read_sample.call_count, 2)
        self.assertEqual(len(samples), 2)

    def test_preflight_keeps_stability_limit(self):
        samples = []
        bad = {**self.baseline, 'available_kib': self.baseline['available_kib']+2*1024**2}
        with patch.object(launcher.time, 'sleep'), patch.object(launcher.base, 'sample', side_effect=[self.baseline, bad]), \
                self.assertRaisesRegex(ValueError, 'inestable'):
            launcher.preflight(samples, count=2)

    def test_reexecution_of_same_attempt_rejected_before_docker(self):
        (self.state/SESSION/'attempts'/self.request['attempt_id']).mkdir(parents=True)
        approval_path = self.root/'approval.json'
        write(approval_path, self.approval())
        with patch.object(launcher, 'STATE', self.state), patch.object(launcher, 'validate_package', return_value=self.request), \
                patch.object(launcher.base, 'command') as command, self.assertRaisesRegex(ValueError, 'retry'):
            launcher.once(self.package, approval_path)
        command.assert_not_called()

    def test_result_binding_and_failed_attempt_durable(self):
        approval_path = self.root/'approval.json'
        write(approval_path, self.approval())
        def preflight(samples):
            samples.append(self.baseline)
        def command(*args, **kwargs):
            return (contract.IMAGE+' arm64').encode() if args[:3] == ('docker', 'image', 'inspect') else b'f'*64
        with patch.object(launcher, 'STATE', self.state), patch.object(launcher, 'validate_package', return_value=self.request), \
                patch.object(launcher, 'preflight', side_effect=preflight), \
                patch.object(launcher.base, 'durable', return_value=(self.package/'session.json').read_bytes()), \
                patch.object(launcher.base, 'command', side_effect=command), \
                patch.object(launcher.base, 'start_and_watch', side_effect=TimeoutError('timeout E0')), \
                patch.object(launcher.base, 'finish', return_value={'verified': True}), \
                self.assertRaisesRegex(ValueError, 'timeout E0'):
            launcher.once(self.package, approval_path)
        output = self.state/SESSION/'attempts'/self.request['attempt_id']
        terminal = json.loads((output/'terminal-commit.json').read_text())
        self.assertEqual(terminal['status'], 'FAILED')
        self.assertEqual(terminal['attempt_id'], self.request['attempt_id'])
        self.assertTrue((output/'bound-inputs/claim.json').exists())

    def test_cpu_worker_validation_never_generates(self):
        with patch('sys.argv', ['worker', '--validate-only']), patch.dict(worker.os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1'), \
                patch.object(worker, 'validate', return_value=self.request), patch.object(worker, 'generate') as generate, \
                patch('sys.stdout', new_callable=io.StringIO) as out:
            worker.main()
        generate.assert_not_called()
        self.assertFalse(json.loads(out.getvalue())['model_loaded'])

    def test_new_attempt_uuid_unique(self):
        self.assertNotEqual(contract.attempt_id(), contract.attempt_id())

    def test_gpu_lock_shared_with_previous_launcher(self):
        def competing_launcher(*args):
            with self.assertRaises(BlockingIOError):
                launcher.base.execute(Path('.'), Path('.'))
        with patch.object(launcher, 'STATE', self.state), patch.object(launcher.base, 'STATE', self.root), \
                patch.object(launcher, 'once', side_effect=competing_launcher) as once:
            launcher.execute(self.package, Path('cpu-fixture-approval'))
        once.assert_called_once()


if __name__ == '__main__':
    unittest.main()
