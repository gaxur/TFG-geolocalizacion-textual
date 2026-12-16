"""Pruebas de simulación, sin ejecutar el worker ni modificar el gate vivo."""
import copy
import importlib
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from scripts import run_dq_pilot32_qwen_e0 as live

sim = importlib.import_module("fases.05_experimentos.DialogueVPR.Archivo.simulate_dq_pilot36_reclaim_policy")


class ReclaimProposalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get('DQ_PILOT36_TELEMETRY'):
            raise unittest.SkipTest("Falta la telemetría histórica DQ36")
        cls.path = Path(os.environ['DQ_PILOT36_TELEMETRY'])
        cls.t = json.loads(cls.path.read_text())
        cls.cases = sim.scenarios(cls.t)

    def decision(self, name, policy):
        c = self.cases[name]
        return sim.replay(c['points'], self.t['preflight'][0], policy)[-1]

    def test_actual_strict_gate_reproduces_failure(self):
        baseline = self.t['preflight'][0]
        for i, p in enumerate(self.t['during']):
            if i == len(self.t['during'])-1:
                with self.assertRaisesRegex(ValueError, 'reclaim'):
                    live.gate(p, baseline, p['worker_pid'])
            else:
                live.gate(p, baseline, p['worker_pid'])
        self.assertEqual(self.decision('real_censored_trace','A')['decision'],'STOP')

    def test_real_last_sample_is_watch_not_proof_of_isolation(self):
        d = self.decision('real_censored_trace','B')
        self.assertEqual(d['decision'],'WATCH_GLOBAL_RECLAIM')
        self.assertLess(d['recent_host_psi_percent'], sim.RESOURCES['max_psi_avg10'])
        first = sim.replay(self.t['during'],self.t['preflight'][0],'B')[0]
        self.assertIsNone(first['recent_host_psi_percent'])
        self.assertIsNone(first['recent_cgroup_psi_percent'])

    def test_synthetic_quiet_vs_sustained(self):
        self.assertEqual(self.decision('isolated_then_quiet','B')['decision'],'CONTINUE')
        self.assertEqual(self.decision('sustained_reclaim','B')['reason'],'REPEATED_GLOBAL_RECLAIM')
        self.assertEqual(self.decision('isolated_then_quiet','A')['decision'],'STOP')

    def test_shared_immediate_stops(self):
        for name in ('host_psi_some','host_psi_full','swap_in','swap_out','global_oom',
                     'insufficient_memory','telemetry_failure','foreign_cuda','timeout'):
            for policy in ('A','B'):
                with self.subTest(name=name,policy=policy):
                    self.assertEqual(self.decision(name,policy)['decision'],'STOP')

    def test_cgroup_is_not_protected_by_original_gate(self):
        for name in ('cgroup_reclaim','cgroup_swap','cgroup_oom','cgroup_psi'):
            with self.subTest(name=name):
                self.assertEqual(self.decision(name,'A')['decision'],'CONTINUE')
                self.assertEqual(self.decision(name,'B')['decision'],'STOP')

    def test_missing_cgroup_cannot_enable_exception(self):
        points=copy.deepcopy(self.t['during'])
        points[-1]['cgroup']={'available':False,'errors':[]}
        self.assertEqual(sim.replay(points,self.t['preflight'][0],'B')[-1]['reason'],
                         'GLOBAL_RECLAIM_WITHOUT_LIVE_CGROUP')

    def test_incomplete_and_nonfinite_readings_fail_closed(self):
        for mutate in (lambda p:p['cgroup']['metrics']['memory.stat'].pop('pswpin'),
                       lambda p:p.__setitem__('available_kib',float('nan')),
                       lambda p:p['host']['psi'].pop('full'),
                       lambda p:p['counters'].pop('pgscan_direct')):
            points=copy.deepcopy(self.t['during']);mutate(points[-1])
            self.assertEqual(sim.replay(points,self.t['preflight'][0],'B')[-1]['decision'],'STOP')

    def test_psi_totals_detect_recent_pressure_without_avg10(self):
        points=copy.deepcopy(self.t['during'])
        points[-1]['counters']=copy.deepcopy(points[-2]['counters'])
        # Doble del presupuesto derivado del 0,10 % existente sobre 10 s.
        points[-1]['host']['psi']['full']['total'] += int(
            sim.RESOURCES['max_psi_avg10']/100*10*1_000_000*2)
        d=sim.replay(points,self.t['preflight'][0],'B')[-1]
        self.assertEqual(d['reason'],'RECENT_PSI_TOTAL_PRESSURE')

    def test_prestart_still_strict(self):
        p=copy.deepcopy(self.t['during'][-1]);p['phase']='container_pre_start'
        self.assertEqual(sim.replay([p],self.t['preflight'][0],'B')[-1]['decision'],'STOP')

    def test_counter_reset_and_time_reversal_stop(self):
        for mutate in (lambda p:p['counters'].__setitem__('pswpin',0),
                       lambda p:p['timestamp'].__setitem__('monotonic_ns',0)):
            points=copy.deepcopy(self.t['during']);mutate(points[-1])
            self.assertEqual(sim.replay(points,self.t['preflight'][0],'B')[-1]['decision'],'STOP')

    def test_cpu_only_no_live_sampling_or_model_imports(self):
        with patch.object(live,'sample',side_effect=AssertionError('no live sample')), \
             patch.object(live,'command',side_effect=AssertionError('no process')):
            for c in self.cases.values():
                sim.replay(c['points'],self.t['preflight'][0],'B')
        self.assertNotIn('torch',sys.modules)
        self.assertNotIn('transformers',sys.modules)


class ArchivedProposalTests(unittest.TestCase):
    def test_simulator_not_consumed_by_launcher(self):
        # Importar/reproducir no parchea ningún símbolo del runtime.
        gate=live.gate
        importlib.reload(sim)
        self.assertIs(live.gate,gate)
        self.assertNotIn('simulate_dq_pilot36',Path(live.__file__).read_text())


if __name__ == '__main__':
    unittest.main()
