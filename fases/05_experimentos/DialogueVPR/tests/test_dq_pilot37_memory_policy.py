"""Políticas/ciclo de vida CPU. Mocks NO acreditan GPU ni autorizaciones humanas."""
from importlib import import_module
import copy
from datetime import datetime, timedelta, timezone
import inspect
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import dq_pilot37_memory_policy as memory
from scripts import dq_pilot37_e0_lifecycle as lifecycle
from scripts import run_dq_pilot35_qwen_e0 as launcher
from scripts import run_dq_pilot32_qwen_e0 as original
from scripts.dq_pilot32_e0_contract import canonical, digest, hashes, write
recovery_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot35_e0_recovery")


class TelemetryMixin:
    @classmethod
    def setUpClass(cls):
        if not os.environ.get('DQ_PILOT36_TELEMETRY'):
            raise unittest.SkipTest("Falta la telemetría histórica DQ36")
        cls.telemetry = json.loads(Path(os.environ['DQ_PILOT36_TELEMETRY']).read_text())
        cls.baseline = cls.telemetry['preflight'][0]
        cls.points = cls.telemetry['during']
        cls.container = cls.points[-1]['container_id']

    def armed(self):
        policy = memory.PolicyB(self.baseline,start_ns=self.points[0]['timestamp']['monotonic_ns'],container_id=self.container)
        for point in self.points[1:-1]:
            policy.evaluate(point)
        return policy

    def advance(self,point,seconds):
        p=copy.deepcopy(point)
        for key in ('timestamp','timestamp_end'):
            p[key]['monotonic_ns'] += int(seconds*1e9)
            p[key]['utc']=(datetime.fromisoformat(p[key]['utc'])+timedelta(seconds=seconds)).isoformat()
        return p

    def neutral(self):
        p=copy.deepcopy(self.points[-1])
        p['counters']=copy.deepcopy(self.points[-2]['counters'])
        return p


class PolicyTests(TelemetryMixin,unittest.TestCase):
    def test_real_replay_original_A_stops_implemented_B_watches(self):
        for point in self.points[:-1]:
            original.gate(point,self.baseline,point['worker_pid'])
        with self.assertRaisesRegex(ValueError,'reclaim'):
            original.gate(self.points[-1],self.baseline,self.points[-1]['worker_pid'])
        p=self.armed();d=p.evaluate(self.points[-1])
        self.assertEqual(d['decision'],'WATCH_GLOBAL_RECLAIM')
        self.assertEqual(d['deltas']['pgscan_direct'],67)
        self.assertAlmostEqual(d['recent_host_psi']['percent']['some'],0.0209551287610542)
        self.assertEqual(p.report()['episodes'][0]['metrics'],self.points[-1])

    def test_accumulated_values_not_new_increment_and_episode_closes(self):
        p=self.armed();p.evaluate(self.points[-1])
        for i in range(1,21):
            d=p.evaluate(self.advance(self.points[-1],i/2))
        self.assertEqual(d['decision'],'CONTINUE')
        self.assertEqual(p.episodes[0]['status'],'CLOSED_QUIET_WINDOW')
        self.assertEqual(p.baseline['counters']['pgscan_direct'],self.baseline['counters']['pgscan_direct'])
        self.assertEqual(d['deltas']['pgscan_direct'],0)
        later=self.advance(self.points[-1],10.5)
        later['counters']['pgscan_direct']+=1
        self.assertEqual(p.evaluate(later)['decision'],'WATCH_GLOBAL_RECLAIM')
        self.assertEqual(len(p.episodes),2)
        self.assertEqual(p.episodes[1]['deltas']['pgscan_direct'],1)

    def test_second_interval_before_ten_seconds_and_boundary(self):
        for seconds,should_stop in ((0.55,True),(9.999,True),(10,False)):
            p=self.armed();p.evaluate(self.points[-1])
            raw=self.advance(self.points[-1],seconds);raw['counters']['pgsteal_direct']+=1
            if should_stop:
                with self.assertRaisesRegex(memory.PolicyStop,'segundo reclaim'):p.evaluate(raw)
                self.assertEqual(p.episodes[0]['status'],'STOPPED_POLICY')
            else:
                self.assertEqual(p.evaluate(raw)['decision'],'WATCH_GLOBAL_RECLAIM')
                self.assertEqual(len(p.episodes),2)

    def test_all_hard_stops(self):
        mutations=[]
        for key in ('pswpin','pswpout','oom_kill'):
            mutations.append(lambda p,key=key:p['counters'].__setitem__(key,p['counters'][key]+1))
        for key in (*memory.RECLAIM,*memory.SWAP):
            mutations.append(lambda p,key=key:p['cgroup']['metrics']['memory.stat'].__setitem__(key,1))
        mutations += [lambda p:p['cgroup']['metrics']['memory.events'].__setitem__('oom_kill',1),
            lambda p:p['cgroup']['metrics'].__setitem__('memory.swap.current',4096),
            lambda p:p.__setitem__('available_kib',memory.RESOURCES['min_available_kib']-1),
            lambda p:p.__setitem__('worker_rss_kib',memory.RESOURCES['max_worker_rss_kib']+1),
            lambda p:p.__setitem__('ollama',True),lambda p:p['cuda_pids'].append(p['worker_pid']+1),
            lambda p:p['errors'].append('vmstat: CPU simulated failure')]
        for i,mutate in enumerate(mutations):
            p=self.armed();raw=self.neutral();mutate(raw)
            with self.subTest(i=i),self.assertRaises(memory.PolicyStop):p.evaluate(raw)

    def test_psi_percent_and_total_units(self):
        for scope in ('host','cgroup'):
            for kind in ('some','full'):
                p=self.armed();raw=self.neutral()
                pressure=raw['host']['psi'] if scope=='host' else raw['cgroup']['metrics']['memory.pressure']
                pressure[kind]['avg10']=0.10  # 0,10 POR CIENTO, no fracción 0,10=10 %.
                with self.assertRaisesRegex(memory.PolicyStop,'PSI avg10'):p.evaluate(raw)
        p=self.armed();raw=self.neutral()
        raw['host']['psi']['full']['total']+=20_000
        with self.assertRaisesRegex(memory.PolicyStop,'PSI reciente'):p.evaluate(raw)
        p=self.armed();raw=self.neutral();raw['host']['psi']['some']['avg10']=0.0001
        self.assertEqual(p.evaluate(raw)['decision'],'CONTINUE')
        # Ventana controlada 1 s, 900 us: 0,09 %; 1.000 us: 0,10 %.
        for total,expected in ((900,0.09),(1000,0.10)):
            a=copy.deepcopy(p.previous);b=copy.deepcopy(a);b['ns']+=1_000_000_000
            b['psi']['some']['total']+=total;p.history=[a]
            self.assertAlmostEqual(p.recent(b)['percent']['some'],expected)

    def test_missing_cgroup_or_pressure_reference_never_enables_exception(self):
        for mutate in (lambda p:p.__setitem__('cgroup',dict(available=False,errors=[])),
                       lambda p:p['cgroup']['metrics']['memory.stat'].pop('pswpin'),
                       lambda p:p['cgroup']['errors'].append('denied')):
            p=self.armed();raw=copy.deepcopy(self.points[-1]);mutate(raw)
            with self.assertRaises(memory.PolicyStop):p.evaluate(raw)
        p=memory.PolicyB(self.baseline,start_ns=self.points[0]['timestamp']['monotonic_ns'],container_id=self.container)
        with self.assertRaisesRegex(memory.PolicyStop,'referencia cgroup'):p.evaluate(self.points[-1])

    def test_counter_time_identity_and_metric_errors_fail_closed(self):
        mutations=[lambda p:p['counters'].__setitem__('pgscan_direct',0),
            lambda p:p['timestamp'].__setitem__('monotonic_ns',0),
            lambda p:p['host']['psi']['full'].__setitem__('total',0),
            lambda p:p.__setitem__('container_id','another'),
            lambda p:p.__setitem__('worker_pid',p['worker_pid']+1),
            lambda p:p.__setitem__('available_kib',float('nan')),
            lambda p:p.__setitem__('errors',None)]
        for i,mutate in enumerate(mutations):
            p=self.armed();raw=self.neutral();mutate(raw)
            with self.subTest(i=i),self.assertRaises(memory.PolicyStop):p.evaluate(raw)

    def test_timeout_and_latched_stop(self):
        p=self.armed();raw=self.advance(self.neutral(),360)
        with self.assertRaisesRegex(memory.PolicyStop,'timeout'):p.evaluate(raw)
        with self.assertRaisesRegex(memory.PolicyStop,'timeout'):p.evaluate(self.neutral())


class LifecycleTests(TelemetryMixin,unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        self.stopped=dict(Running=False,Restarting=False,Pid=0,ExitCode=0,OOMKilled=False)

    def output(self):
        write(self.root/'worker-release.json',dict(allocated_bytes=0,reserved_bytes=0))
        write(self.root/'worker-telemetry.json',dict(model_loads=1,inferences=1,peak_cuda_allocated_bytes=4096,load_ms=10,inference_ms=5))
        write(self.root/'qwen-e0.json',dict(cpu_fixture=True))

    def finish(self,p,raw=None,failure=None,state=None):
        raw=raw or self.telemetry['postflight']['host']
        with patch.object(original,'stop',return_value=state or self.stopped),patch.object(original,'sample',return_value=raw):
            return lifecycle.finish(self.container,self.baseline,self.root,failure,p,self.points[-1])

    def test_postflight_permitted_event_is_not_cumulative_failure(self):
        self.output();p=self.armed();p.evaluate(self.points[-1])
        r=self.finish(p)
        self.assertTrue(r['verified']);self.assertTrue(r['policy_compliant'])
        self.assertTrue(r['resource_release_verified']);self.assertEqual(r['status'],'COMPLETED_WITH_MEMORY_WARNING')
        self.assertEqual(r['memory_policy']['episodes'][0]['status'],'CLOSED_WORKER_TERMINATED')

    def test_postflight_missing_torch_evidence_not_release_verified(self):
        p=self.armed();p.evaluate(self.points[-1])
        with self.assertRaises(ValueError):self.finish(p)
        r=json.loads((self.root/'postflight.json').read_text())
        self.assertTrue(r['container_termination_verified']);self.assertTrue(r['cuda_release_observed'])
        self.assertFalse(r['worker_release_verified']);self.assertFalse(r['resource_release_verified']);self.assertFalse(r['verified'])

    def test_postflight_latched_failure_new_swap_and_new_reclaim(self):
        for key in ('pswpin','pgscan_direct'):
            p=self.armed();p.evaluate(self.points[-1]);raw=copy.deepcopy(self.telemetry['postflight']['host'])
            raw['counters'][key]+=1
            with tempfile.TemporaryDirectory() as tmp,patch.object(original,'stop',return_value=self.stopped),patch.object(original,'sample',return_value=raw),self.assertRaises(ValueError):
                lifecycle.finish(self.container,self.baseline,Path(tmp),'CPU failure',p,self.points[-1])
                self.fail('must stop')
        p=self.armed();p.evaluate(self.points[-1]);bad=self.advance(self.points[-1],0.5);bad['counters']['pgscan_direct']+=1
        with self.assertRaises(memory.PolicyStop):p.evaluate(bad)
        with self.assertRaises(ValueError):self.finish(p,failure='gate')
        self.assertFalse(json.loads((self.root/'postflight.json').read_text())['policy_compliant'])

    def test_failed_stop_and_cuda_query_do_not_claim_release(self):
        p=self.armed();p.evaluate(self.points[-1]);raw=copy.deepcopy(self.telemetry['postflight']['host']);raw['errors']=['cuda_status: denied']
        with self.assertRaises(ValueError):self.finish(p,raw=raw)
        self.assertFalse(json.loads((self.root/'postflight.json').read_text())['cuda_release_observed'])
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(original,'stop',side_effect=ValueError('still running')),patch.object(original,'info',return_value=dict(Running=True,Pid=123)),patch.object(original,'sample',return_value=raw),self.assertRaises(ValueError):
                lifecycle.finish(self.container,self.baseline,Path(tmp),'timeout',p,self.points[-1])
            self.assertFalse(json.loads((Path(tmp)/'postflight.json').read_text())['container_termination_verified'])

    def test_stop_precedes_new_sampling(self):
        self.output();p=self.armed();p.evaluate(self.points[-1]);calls=[]
        with patch.object(original,'stop',side_effect=lambda *_:calls.append('stop') or self.stopped),patch.object(original,'sample',side_effect=lambda *a,**k:calls.append('sample') or self.telemetry['postflight']['host']):
            lifecycle.finish(self.container,self.baseline,self.root,None,p,self.points[-1])
        self.assertEqual(calls,['stop','sample'])

    def test_missing_policy_state_still_stops_and_persists_failure(self):
        with self.assertRaises(ValueError):self.finish(None,failure='construction failed')
        r=json.loads((self.root/'postflight.json').read_text())
        self.assertTrue(r['container_termination_verified'])
        self.assertFalse(r['verified']);self.assertFalse(r['policy_compliant'])
        self.assertIsNone(r['memory_policy'])

    def test_prestart_strict_A_and_timeout_signal_cleanup(self):
        samples=[];bad=copy.deepcopy(self.baseline);bad['counters']['pgscan_direct']+=1
        with patch.object(original,'sample',return_value=bad),patch.object(original,'command') as command,self.assertRaises(ValueError):
            lifecycle.start_with_policy(self.container,self.baseline,samples,self.armed())
        command.assert_not_called()
        with patch.object(original,'sample',return_value=self.baseline),patch.object(original,'command'),patch.object(original,'info',side_effect=TimeoutError('CPU deadline')),patch.object(lifecycle.signal,'setitimer') as timer,self.assertRaises(TimeoutError):
            lifecycle.start_with_policy(self.container,self.baseline,[],self.armed())
        self.assertEqual(timer.call_args.args,(lifecycle.signal.ITIMER_REAL,0))


class SelectionTests(unittest.TestCase):
    def test_default_A_and_exact_B_binding(self):
        memory.authorize_selection({})
        self.assertEqual(inspect.signature(launcher.once).parameters['memory_policy'].default,'A')
        memory.authorize_selection(dict(memory_policy=memory.binding()),'B')
        for plan,selection in (({},'B'),(dict(memory_policy=memory.binding()),'A'),(dict(memory_policy={**memory.binding(),'window_ns':1}),'B')):
            with self.assertRaises(ValueError):memory.authorize_selection(plan,selection)

    def test_old_real_package_rejected_before_gpu_or_session_access(self):
        if not os.environ.get('DQ_PILOT37_OLD_PACKAGE'):
            self.skipTest("Falta el paquete histórico anterior a DQ37")
        package=Path(os.environ['DQ_PILOT37_OLD_PACKAGE'])
        with self.assertRaisesRegex(ValueError,'vinculada'):memory.authorize_selection(json.loads((package/'plan.json').read_text()),'B')
        with patch.object(launcher.contract,'verify_snapshot'),patch.object(original,'command') as command,patch.object(original,'durable') as durable,self.assertRaisesRegex(ValueError,'código'):
            launcher.validate_package(package)
        command.assert_not_called();durable.assert_not_called()
        with self.assertRaises(ValueError):launcher.contract.validate_authorization(package,json.loads((package.parent/'authorization.approved.json').read_text()),now=datetime(2099,1,1,tzinfo=timezone.utc))

    def test_B_mount_is_readonly_A_layout_unchanged(self):
        a=launcher.docker_create('CPU',Path('/cpu/input'),Path('/cpu/output'))
        b=launcher.docker_create('CPU',Path('/cpu/input'),Path('/cpu/output'),memory_policy='B')
        self.assertFalse(any('dq_pilot37_memory_policy.py' in x for x in a))
        self.assertTrue(any('dq_pilot37_memory_policy.py' in x and x.endswith(',readonly') for x in b))
        self.assertIn('--network=none',b);self.assertFalse(any('ct2l' in x.lower() for x in b))

    def test_shared_concurrency_lock_for_A_and_B(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);state=root/'state';state.mkdir(mode=0o700)
            def nested(*args,**kwargs):
                with self.assertRaises(BlockingIOError):launcher.execute(Path('CPU'),Path('CPU'),memory_policy='B')
            with patch.object(launcher,'STATE',state),patch.object(original,'STATE',root),patch.object(launcher,'once',side_effect=nested) as once:
                launcher.execute(Path('CPU'),Path('CPU'),memory_policy='B')
            once.assert_called_once()

    def test_worker_validates_B_plan_CPU_without_model(self):
        fixture=recovery_fixtures.RecoveryTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.plan['memory_policy']=memory.binding()
        (fixture.package/'plan.json').write_bytes(canonical(fixture.plan)+b'\n')
        with patch.object(launcher.contract,'verify_snapshot') as snapshot:
            self.assertEqual(launcher.contract.validate(fixture.package,fixture.model),fixture.request)
        snapshot.assert_called_once()

    def test_cli_defaults_A_without_executing(self):
        with patch('sys.argv',['launcher','execute','--package','/cpu/package','--approval','/cpu/approval']),patch.object(launcher,'execute') as execute:
            launcher.main()
        self.assertEqual(execute.call_args.kwargs,dict(memory_policy='A'))
        self.assertNotIn('torch',sys.modules);self.assertNotIn('transformers',sys.modules)


class IntegratedTests(TelemetryMixin,unittest.TestCase):
    def test_explicit_B_lifecycle_persists_warning_and_terminal_CPU(self):
        fixture=recovery_fixtures.RecoveryTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.plan['memory_policy']=memory.binding()
        (fixture.package/'plan.json').write_bytes(canonical(fixture.plan)+b'\n')
        approval=fixture.root/'CPU-approval.json';write(approval,fixture.approval())
        output=fixture.state/fixture.request['session_id']/'attempts'/fixture.request['attempt_id']
        container='f'*64
        points=copy.deepcopy(self.points)
        for p in points:p['container_id']=container
        final=copy.deepcopy(self.telemetry['postflight']['host']);final['container_id']=container
        running=dict(Running=True,Restarting=False,Pid=points[-1]['worker_pid'],OOMKilled=False)
        stopped=dict(Running=False,Restarting=False,Pid=0,ExitCode=0,OOMKilled=False)
        states=iter([running]*(len(points)-1)+[stopped])
        def info(_):
            state=next(states)
            if not state['Running']:
                write(output/'qwen-e0.json',dict(cpu_fixture=True,not_real_inference=True))
                write(output/'worker-release.json',dict(allocated_bytes=0,reserved_bytes=0))
                write(output/'worker-telemetry.json',dict(model_loads=1,inferences=1,load_ms=10,inference_ms=5,peak_cuda_allocated_bytes=4096))
                write(output/'attempt-result-binding.json',dict(contract_version=launcher.contract.VERSION+'-result-binding-v1',
                    session_id=fixture.request['session_id'],attempt_id=fixture.request['attempt_id'],attempt_number=2,
                    **hashes(output/'bound-inputs'),result_sha256=digest((output/'qwen-e0.json').read_bytes())))
            return state
        def command(*args,**kwargs):
            return (launcher.contract.IMAGE+' arm64').encode() if args[:3]==('docker','image','inspect') else container.encode()
        def preflight(samples):samples.append(self.baseline)
        with patch.object(launcher,'STATE',fixture.state),patch.object(launcher,'validate_package',return_value=fixture.request),\
             patch.object(launcher,'preflight',side_effect=preflight),patch.object(original,'durable',return_value=(fixture.package/'session.json').read_bytes()),\
             patch.object(original,'command',side_effect=command),patch.object(original,'info',side_effect=info),\
             patch.object(original,'stop',return_value=stopped),patch.object(original,'sample',side_effect=points+[final]),\
             patch.object(lifecycle.time,'sleep'),patch.object(lifecycle.time,'monotonic',return_value=0),\
             patch.object(launcher.time,'monotonic_ns',return_value=self.points[0]['timestamp']['monotonic_ns']):
            launcher.once(fixture.package,approval,memory_policy='B')
        terminal=json.loads((output/'terminal-commit.json').read_text())
        self.assertEqual(terminal['status'],'COMPLETED_WITH_MEMORY_WARNING')
        self.assertTrue(json.loads((output/'postflight.json').read_text())['verified'])
        self.assertEqual(len(json.loads((output/'runtime-telemetry.json').read_text())['memory_policy']['episodes']),1)
        self.assertNotIn('torch',sys.modules);self.assertNotIn('transformers',sys.modules)


if __name__=='__main__':
    unittest.main()
