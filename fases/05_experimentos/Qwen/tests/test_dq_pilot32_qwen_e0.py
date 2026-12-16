"""Pruebas de contrato y ciclo de vida; no se importa Torch ni se invoca Docker."""
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import run_dq_pilot32_qwen_e0 as launcher
from scripts import run_dq_pilot32_qwen_e0_worker as worker
from scripts.dq_pilot32_e0_contract import (
    GEN, MODEL, SESSION, adapt, canonical, digest, pending, plan_for, validate_authorization, write,
)
from src.tfg_phase0.dialogue_freetext_v1 import build_freetext_prompt, render_literal_transcript


class ContractTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        description = 'Estoy en una plaza amplia rodeado de edificios'
        self.session = {'session_id': SESSION, 'description_es': description,
                        'description_sha256': digest(description.encode()), 'status': 'waiting_authorization',
                        'current_stage': 'QWEN_E0', 'gpu_used': False, 'search_executed': False,
                        'controller_root': None}
        self.session['session_sha256'] = digest(canonical(self.session))
        transcript = render_literal_transcript(description, [])
        prompt = build_freetext_prompt(transcript)
        self.legacy = dict(schema_version='1.0', contract_version='dq-pilot28-qwen-e0-request-v1',
                           session_id=SESSION, stage='E0', description_sha256=self.session['description_sha256'],
                           transcript=transcript, transcript_sha256=digest(transcript.encode()),
                           prompt=prompt, prompt_sha256=digest(prompt.encode()), model=MODEL,
                           prompt_version=MODEL['prompt_version'],
                           generation=dict(do_sample=False, temperature=None, max_new_tokens=256, enable_thinking=False),
                           constraints=dict(ground_truth_used=False, network_permitted=False,
                                            downloads_permitted=False, training_permitted=False,
                                            automatic_retries=0, fallbacks=0))

    def package(self):
        for name, value in (('session', self.session), ('legacy-request', self.legacy),
                            ('request', adapt(self.legacy, self.session))):
            write(self.root / f'{name}.json', value)
        write(self.root / 'plan.json', plan_for(self.root, {}, digest((self.root / 'request.json').read_bytes())))

    def test_contract_and_snapshot_seam(self):
        self.package()
        with patch.object(worker, 'verify_snapshot') as manifest:
            self.assertEqual(worker.validate(self.root, self.root)['generation'], GEN)
            manifest.assert_called_once_with(self.root, full=True)

    def test_wrong_session(self):
        for changes in ({'session_id': 'other'}, {'status': 'cancelled'}, {'description_es': 'modificada'},
                        {'description_sha256': 'incorrecto'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                changed = {**self.session, **changes}
                changed.pop('session_sha256')
                changed['session_sha256'] = digest(canonical(changed))
                adapt(self.legacy, changed)
        with self.assertRaisesRegex(ValueError, 'hash de sesión'):
            adapt(self.legacy, {**self.session, 'session_sha256': 'incorrecto'})

    def test_invalid_request(self):
        for key, val in (('contract_version', 'legacy?'), ('session_id', 'other'), ('prompt', 'otro'),
                         ('prompt_sha256', '0'), ('transcript_sha256', '0'), ('stage', 'CT2L_E0'),
                         ('model', {**MODEL, 'revision': 'wrong'}),
                         ('model', {**MODEL, 'artifact_manifest_sha256': 'wrong'}),
                         ('generation', {**self.legacy['generation'], 'max_new_tokens': 257}),
                         ('constraints', {**self.legacy['constraints'], 'automatic_retries': 1}),
                         ('constraints', {**self.legacy['constraints'], 'network_permitted': True})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                adapt({**self.legacy, key: val}, self.session)

    def test_worker_tampering(self):
        self.package()
        req_path = self.root / 'request.json'
        valid = adapt(self.legacy, self.session)
        for key, value in (('generation', {**GEN, 'eos_token_id': [0]}), ('outputs', ['ct2l.json']),
                           ('limits', {**valid['limits'], 'next_stage': 'CT2L'})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                req_path.write_bytes(canonical({**valid, key: value}))
                worker.validate(self.root, self.root)

    def test_manifest_actual_mismatch(self):
        self.package()
        write(self.root / 'config.json', {'max_position_embeddings': GEN['context_tokens']})
        write(self.root / 'generation_config.json', {k: GEN[k] for k in ('eos_token_id', 'pad_token_id')})
        with self.assertRaisesRegex(ValueError, 'manifiesto'):
            worker.validate(self.root, self.root)

    def test_authorization(self):
        self.package()
        now = datetime(2026, 11, 20, tzinfo=timezone.utc)
        auth = {**pending(self.root), 'status': 'OPERATOR_AUTHORIZED', 'approved': True,
                'gpu_authorized': True, 'expires_at_utc': '2026-11-21T00:00:00Z'}
        validate_authorization(self.root, auth, now)
        for mutation in ({'authorization_consumed': True}, {'expires_at_utc': '2026-11-19T00:00:00Z'},
                         {'request_sha256': 'wrong'}, {'approved': False}):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                validate_authorization(self.root, {**auth, **mutation}, now)

    def test_template_fails_closed(self):
        tokenizer = Mock()
        tokenizer.apply_chat_template.side_effect = TypeError('enable_thinking')
        with self.assertRaises(TypeError):
            worker.tokenize(tokenizer, adapt(self.legacy, self.session))
        tokenizer.apply_chat_template.assert_called_once()

    def test_output_permissions_and_no_overwrite(self):
        target = self.root / 'claim.json'
        write(target, {'first': True})
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            write(target, {})


class LifecycleTests(unittest.TestCase):
    baseline = dict(available_kib=100*1024**2, psi=0, ollama=False, cuda_pids=[], worker_rss_kib=0,
                    counters={k: 0 for k in launcher.COUNTERS})
    running = dict(Running=True, Restarting=False, Pid=321, ExitCode=0, OOMKilled=False)
    stopped = dict(Running=False, Restarting=False, Pid=0, ExitCode=0, OOMKilled=False)

    def test_timeout_and_forced_stop(self):
        with patch.object(launcher.time, 'monotonic', return_value=10), self.assertRaises(TimeoutError):
            launcher.watch('id', self.baseline, [], 10)
        with patch.object(launcher, 'info', side_effect=[self.running, self.running, self.stopped]), \
                patch.object(launcher, 'command') as run:
            self.assertEqual(launcher.stop('id'), self.stopped)
            self.assertEqual([c.args[1] for c in run.call_args_list], ['stop', 'kill'])

    def test_deadline_interrupts_blocking_start(self):
        with patch.dict(launcher.LIMITS, timeout_seconds=0.02), \
                patch.object(launcher, 'sample', return_value=self.baseline), \
                patch.object(launcher, 'command', side_effect=lambda *args: time.sleep(1)), \
                self.assertRaisesRegex(TimeoutError, 'timeout E0'):
            launcher.start_and_watch('id', self.baseline, [])

    def test_container_refuses_to_stop(self):
        with patch.object(launcher, 'info', return_value=self.running), patch.object(launcher, 'command'), \
                self.assertRaisesRegex(ValueError, 'no liberado'):
            launcher.stop('id')

    def test_release_gate_rejects_associated_cuda(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(launcher, 'stop', return_value=self.stopped), \
                patch.object(launcher, 'sample', return_value={**self.baseline, 'cuda_pids': [321]}), \
                self.assertRaisesRegex(ValueError, 'CUDA'):
            launcher.finish('id', self.baseline, Path(temp), 'timeout')

    def test_host_gates(self):
        for mutation in ({'ollama': True}, {'psi': 0.1}, {'available_kib': 0}, {'worker_rss_kib': 99*1024**2},
                         *({'counters': {**self.baseline['counters'], k: 1}} for k in launcher.COUNTERS)):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                launcher.gate({**self.baseline, **mutation}, self.baseline)

    def test_double_launch_and_no_retry(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(launcher, 'STATE', Path(temp)):
            def competitor(*args):
                with self.assertRaises(BlockingIOError):
                    launcher.execute(Path('.'), Path('.'))
            with patch.object(launcher, 'once', side_effect=competitor) as once:
                launcher.execute(Path('.'), Path('.'))
                once.assert_called_once()
            (Path(temp) / SESSION).mkdir()
            with self.assertRaisesRegex(ValueError, 'reintento'):
                launcher.execute(Path('.'), Path('.'))

    def test_create_is_offline_and_e0_only(self):
        args = launcher.docker_create('test', Path('/inputs'), Path('/output'))
        self.assertIn('--network=none', args)
        self.assertIn('--pull=never', args)
        self.assertIn('readonly', next(a for a in args if 'dst=/model' in a))
        self.assertEqual(args[-1], 'scripts.run_dq_pilot32_qwen_e0_worker')
        self.assertFalse(any('ct2l' in a.lower() for a in args))


if __name__ == '__main__':
    unittest.main()
