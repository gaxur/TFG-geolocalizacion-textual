"""Tests CPU de instrumentación y persistencia; Docker/CUDA se sustituyen por mocks."""
import copy
from datetime import datetime
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts import dq_pilot34_memory_telemetry as telemetry
from scripts import run_dq_pilot32_qwen_e0 as launcher
from scripts.dq_pilot32_e0_contract import IMAGE, RESOURCES, SESSION, write


class SampleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.proc = self.root / 'proc'
        self.cg = self.root / 'cgroup'
        (self.proc / 'pressure').mkdir(parents=True)
        (self.proc / '123').mkdir()
        self.group = self.cg / 'worker.scope'
        self.group.mkdir(parents=True)
        (self.proc / 'meminfo').write_text('MemAvailable: 100000000 kB\nSwapTotal: 1024 kB\nSwapFree: 24 kB\n')
        (self.proc / 'vmstat').write_text('\n'.join(f'{k} 10' for k in launcher.COUNTERS))
        self.pressure = 'some avg10=0.00 avg60=0.00 avg300=0.00 total=10\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=5\n'
        (self.proc / 'pressure/memory').write_text(self.pressure)
        (self.proc / '123/status').write_text('Name: cpu-test\nVmRSS: 100 kB\n')
        (self.proc / '123/cgroup').write_text('0::/worker.scope\n')
        for name, text in {'memory.current': '4096', 'memory.swap.current': '1024', 'memory.max': 'max',
                           'memory.swap.max': 'max', 'memory.stat': 'pgmajfault 3\npgscan_direct 2\n',
                           'memory.events': 'oom 0\noom_kill 0\n', 'memory.events.local': 'oom 0\n',
                           'memory.pressure': self.pressure}.items():
            (self.group / name).write_text(text)

    def sample(self, reference=None, pid=123):
        record = telemetry.collect(pid, phase='container_running', container_id='cpu-test',
                                   proc_root=self.proc, cgroup_root=self.cg)
        record.update(cuda_pids=[], ollama=False)
        return telemetry.complete(record, baseline=reference, previous=reference)

    def test_timestamps_and_scopes(self):
        record = self.sample()
        self.assertIsNotNone(datetime.fromisoformat(record['timestamp']['utc']).tzinfo)
        self.assertGreaterEqual(record['timestamp_end']['monotonic_ns'], record['timestamp']['monotonic_ns'])
        self.assertEqual(record['phase'], 'container_running')
        self.assertEqual(record['worker_pid'], 123)
        self.assertEqual(record['container_id'], 'cpu-test')
        self.assertEqual(record['host']['scope'], 'host_global')
        self.assertEqual(record['cgroup']['scope'], 'worker_cgroup')
        self.assertEqual(record['host']['swap_kib']['used'], 1000)
        self.assertEqual(record['host']['psi']['full']['total'], 5)
        self.assertEqual(record['errors'], [])

    def test_host_swap_delta_rejected_unchanged_gate(self):
        baseline = self.sample()
        (self.proc / 'vmstat').write_text('\n'.join(f'{k} {11 if k == "pswpin" else 10}' for k in launcher.COUNTERS))
        current = self.sample(baseline)
        self.assertEqual(current['delta_from_previous']['swap_logical_bytes']['pswpin'], current['page_size_bytes'])
        self.assertEqual(current['delta_from_baseline']['counters_pages_or_events']['pswpout'], 0)
        with self.assertRaisesRegex(ValueError, 'swap'):
            launcher.gate(current, baseline, 123)

    def test_cgroup_swap_growth_observed_not_new_gate(self):
        baseline = self.sample()
        (self.group / 'memory.swap.current').write_text('5120')
        current = self.sample(baseline)
        delta = current['delta_from_previous']
        self.assertEqual(delta['worker_cgroup']['swap_occupancy_delta_bytes'], 4096)
        self.assertEqual(delta['counters_pages_or_events']['pswpin'], 0)
        launcher.gate(current, baseline, 123)  # Ocupación no es I/O; no añadir umbrales.

    def test_no_pressure(self):
        baseline = self.sample()
        current = self.sample(baseline)
        launcher.gate(current, baseline, 123)
        self.assertEqual(current['delta_from_previous']['psi_total_delta_us'], {'some': 0, 'full': 0})
        self.assertEqual(current['delta_from_previous']['swap_logical_bytes'], {'pswpin': 0, 'pswpout': 0})

    def test_each_mandatory_read_failure_is_preserved_and_rejected(self):
        baseline = self.sample()
        for name in ('meminfo', 'vmstat', 'pressure/memory', '123/status'):
            with self.subTest(name=name):
                path = self.proc / name
                text = path.read_text()
                path.unlink()
                record = self.sample(baseline)
                self.assertTrue(record['errors'])
                self.assertIn('timestamp_end', record)
                with self.assertRaisesRegex(ValueError, 'telemetría'):
                    launcher.gate(record, baseline, 123)
                path.write_text(text)

    def test_malformed_metric_not_silent_zero(self):
        (self.proc / 'vmstat').write_text('pswpin broken\n')
        record = self.sample()
        self.assertTrue(record['errors'])
        self.assertEqual(record['counters'], {})

    def test_optional_cgroup_unavailable_does_not_add_gate(self):
        baseline = self.sample()
        (self.proc / '123/cgroup').unlink()
        record = self.sample(baseline)
        self.assertFalse(record['cgroup']['available'])
        self.assertTrue(record['cgroup']['errors'])
        self.assertEqual(record['errors'], [])
        launcher.gate(record, baseline, 123)

    def test_cgroup_partial_read_has_explicit_error(self):
        (self.group / 'memory.stat').unlink()
        record = self.sample()
        self.assertTrue(record['cgroup']['available'])
        self.assertTrue(any('memory.stat' in error for error in record['cgroup']['errors']))
        self.assertNotIn('memory.stat', record['cgroup']['metrics'])

    def test_no_cgroup_worker_attribution_after_exit(self):
        baseline = self.sample()
        current = self.sample(baseline, pid=None)
        self.assertFalse(current['cgroup']['available'])
        self.assertFalse(current['delta_from_previous']['worker_cgroup']['available'])

    def test_cgroup_identity_mismatch_not_compared(self):
        baseline = self.sample()
        current = self.sample(baseline)
        current['cgroup']['path'] += '-different'
        self.assertFalse(telemetry.delta(current, baseline)['worker_cgroup']['available'])

    def test_counter_reset_and_no_reference(self):
        baseline = self.sample()
        self.assertFalse(baseline['delta_from_previous']['available'])
        current = copy.deepcopy(baseline)
        current['counters']['pswpin'] = 0
        self.assertTrue(telemetry.delta(current, baseline)['counter_reset_detected'])
        with self.assertRaisesRegex(ValueError, 'swap'):
            launcher.gate(current, baseline, 123)

    def test_resource_thresholds_unchanged(self):
        self.assertEqual(RESOURCES, dict(min_available_kib=40*1024**2, max_preflight_spread_kib=1024**2,
                         max_psi_avg10=0.10, max_cuda_allocated_bytes=32*1024**3,
                         max_worker_rss_kib=32*1024**2))

    def test_operation_deadline_not_swallowed_by_metric_reader(self):
        with patch.object(Path, 'read_text', side_effect=telemetry.DeadlineExpired('timeout E0')), \
                self.assertRaisesRegex(TimeoutError, 'timeout E0'):
            self.sample()

    def test_cuda_and_ollama_read_errors_remain_in_sample(self):
        opener = Mock()
        opener.open.side_effect = OSError('local status unavailable')
        with patch.object(launcher, 'collect', return_value=self.sample()), \
                patch.object(launcher, 'command', side_effect=OSError('nvidia-smi unavailable')), \
                patch.object(launcher.urllib.request, 'build_opener', return_value=opener):
            current = launcher.sample()
        self.assertTrue(any('cuda_status' in error for error in current['errors']))
        self.assertTrue(any('ollama_status' in error for error in current['errors']))
        self.assertIn('timestamp_end', current)
        with self.assertRaisesRegex(ValueError, 'telemetría'):
            launcher.gate(current, current)

    def test_full_psi_uses_existing_threshold(self):
        baseline = self.sample()
        (self.proc/'pressure/memory').write_text(self.pressure.replace('full avg10=0.00', 'full avg10=0.10'))
        current = self.sample(baseline)
        self.assertEqual(current['psi'], 0.10)
        with self.assertRaisesRegex(ValueError, 'PSI'):
            launcher.gate(current, baseline, 123)

    def test_cgroup_oom_counter_is_distinct_from_global(self):
        baseline = self.sample()
        (self.group/'memory.events').write_text('oom 1\noom_kill 1\n')
        current = self.sample(baseline)
        self.assertEqual(current['delta_from_previous']['worker_cgroup']['event_deltas']['oom_kill'], 1)
        self.assertEqual(current['delta_from_previous']['counters_pages_or_events']['oom_kill'], 0)


class LifecycleTests(unittest.TestCase):
    baseline = dict(available_kib=100*1024**2, psi=0, ollama=False, cuda_pids=[], worker_rss_kib=0,
                    counters={k: 0 for k in launcher.COUNTERS})
    stopped = dict(Running=False, Restarting=False, Pid=0, ExitCode=137, OOMKilled=False)
    running = dict(Running=True, Restarting=False, Pid=123, ExitCode=0, OOMKilled=False)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_postflight_persisted_despite_gate_failure(self):
        current = copy.deepcopy(self.baseline)
        current['counters']['pswpin'] = 1
        with patch.object(launcher, 'stop', return_value=self.stopped), \
                patch.object(launcher, 'sample', return_value=current), \
                self.assertRaisesRegex(ValueError, 'swap'):
            launcher.finish('cpu-id', self.baseline, self.root, 'gate', current)
        record = json.loads((self.root / 'postflight.json').read_text())
        self.assertFalse(record['verified'])
        self.assertTrue(record['container_termination_verified'])
        self.assertTrue(record['cuda_release_observed'])
        self.assertEqual(record['host']['counters']['pswpin'], 1)
        self.assertEqual(record['last_sample_before_stop'], current)

    def test_metric_failure_postflight_persisted(self):
        current = {**self.baseline, 'errors': ['vmstat: denied']}
        with patch.object(launcher, 'stop', return_value=self.stopped), \
                patch.object(launcher, 'sample', return_value=current), self.assertRaisesRegex(ValueError, 'telemetría'):
            launcher.finish('cpu-id', self.baseline, self.root, 'read failure')
        self.assertEqual(json.loads((self.root/'postflight.json').read_text())['host']['errors'], current['errors'])

    def test_postflight_even_if_container_refuses_stop(self):
        with patch.object(launcher, 'stop', side_effect=ValueError('no liberado')), \
                patch.object(launcher, 'info', return_value=self.running), \
                patch.object(launcher, 'sample', return_value=self.baseline), self.assertRaisesRegex(ValueError, 'stop'):
            launcher.finish('cpu-id', self.baseline, self.root, 'timeout')
        record = json.loads((self.root/'postflight.json').read_text())
        self.assertFalse(record['container_termination_verified'])
        self.assertEqual(record['state']['Pid'], 123)
        self.assertIsNotNone(record['host'])

    def test_stop_called_before_any_new_sample(self):
        calls = []
        with patch.object(launcher, 'stop', side_effect=lambda *_: calls.append('stop') or self.stopped), \
                patch.object(launcher, 'sample', side_effect=lambda *a, **kw: calls.append('sample') or self.baseline):
            launcher.finish('cpu-id', self.baseline, self.root, 'gate')
        self.assertEqual(calls, ['stop', 'sample'])

    def test_successful_postflight_still_checks_worker_release(self):
        write(self.root/'worker-release.json', {'allocated_bytes': 0, 'reserved_bytes': 0})
        write(self.root/'qwen-e0.json', {'cpu_fixture': True})
        with patch.object(launcher, 'stop', return_value={**self.stopped, 'ExitCode': 0}), \
                patch.object(launcher, 'sample', return_value=self.baseline):
            result = launcher.finish('cpu-id', self.baseline, self.root, None)
        self.assertTrue(result['verified'])
        self.assertTrue(json.loads((self.root/'postflight.json').read_text())['container_termination_verified'])

    def test_pre_start_sample_and_failure_before_start(self):
        samples = []
        current = {**self.baseline, 'errors': ['cuda_status: failed']}
        with patch.object(launcher, 'sample', return_value=current) as sample, \
                patch.object(launcher, 'command') as command, self.assertRaisesRegex(ValueError, 'telemetría'):
            launcher.start_and_watch('cpu-id', self.baseline, samples)
        self.assertEqual(sample.call_args.kwargs['phase'], 'container_pre_start')
        command.assert_not_called()
        self.assertEqual(samples, [current])

    def test_timeout_in_status_query_not_swallowed(self):
        with patch.object(launcher, 'collect', return_value={**self.baseline, 'errors': []}), \
                patch.object(launcher, 'command', side_effect=telemetry.DeadlineExpired('timeout E0')), \
                self.assertRaisesRegex(TimeoutError, 'timeout E0'):
            launcher.sample()

    def test_watch_has_running_identity_and_records_before_gate(self):
        samples = []
        current = copy.deepcopy(self.baseline)
        current['counters']['pswpout'] = 1
        with patch.object(launcher.time, 'monotonic', return_value=0), \
                patch.object(launcher, 'info', return_value=self.running), \
                patch.object(launcher, 'sample', return_value=current) as sample, self.assertRaisesRegex(ValueError, 'swap'):
            launcher.watch('cpu-id', self.baseline, samples, 360)
        self.assertEqual(sample.call_args.args[0], 123)
        self.assertEqual(sample.call_args.kwargs['container_id'], 'cpu-id')
        self.assertEqual(sample.call_args.kwargs['phase'], 'container_running')
        self.assertEqual(samples, [current])

    def test_full_failure_preserves_release_and_terminal(self):
        package = self.root / 'package'
        package.mkdir()
        for name in ('request', 'legacy-request', 'session', 'approval'):
            write(package/f'{name}.json', {})
        write(package/'plan.json', {'code_sha256': {}, 'paths': {'model': str(launcher.MODEL_PATH)}})
        current = copy.deepcopy(self.baseline)
        current['counters']['pswpin'] = 1
        def command(*args, **kwargs):
            if args[:3] == ('docker', 'image', 'inspect'):
                return (IMAGE+' arm64').encode()
            return b'a'*64
        def start(name, baseline, samples):
            samples.append(current)
            launcher.gate(current, baseline)
        with patch.object(launcher, 'STATE', self.root), patch.object(launcher, 'validate_authorization'), \
                patch.object(launcher, 'validate'), patch.object(launcher, 'code_hashes', return_value={}), \
                patch.object(launcher, 'durable', return_value=(package/'session.json').read_bytes()), \
                patch.object(launcher, 'command', side_effect=command), patch.object(launcher.time, 'sleep'), \
                patch.object(launcher, 'sample', side_effect=[self.baseline]*3+[current]), \
                patch.object(launcher, 'start_and_watch', side_effect=start), \
                patch.object(launcher, 'stop', return_value=self.stopped), self.assertRaisesRegex(ValueError, 'swap'):
            launcher.once(package, package/'approval.json')
        out = self.root/SESSION
        self.assertEqual(json.loads((out/'terminal-commit.json').read_text())['status'], 'FAILED')
        self.assertFalse(json.loads((out/'release.json').read_text())['verified'])
        self.assertEqual(json.loads((out/'runtime-telemetry.json').read_text())['postflight']['host'], current)
        self.assertTrue((out/'bound-inputs/claim.json').exists())


if __name__ == '__main__':
    unittest.main()
