"""Preparación intento 3 y ciclo simulado CPU; ningún resultado acredita inferencia."""
from importlib import import_module
import copy
from datetime import datetime, timezone
import inspect
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from scripts import dq_pilot38_e0_attempt3 as contract
from scripts import run_dq_pilot38_qwen_e0 as launcher
from scripts import run_dq_pilot38_qwen_e0_worker as worker
from scripts import run_dq_pilot32_qwen_e0_worker as original_worker
from scripts.dq_pilot32_e0_contract import canonical, digest, hashes, write
fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot35_e0_recovery")
policy_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot37_memory_policy")


class AttemptTests(unittest.TestCase):
    def setUp(self):
        f = fixtures.RecoveryTests(); f.setUp(); self.addCleanup(f.doCleanups)
        self.f = f
        self.package = f.root/'attempt3'; self.package.mkdir(mode=0o700)
        self.history = dict(contract_version=contract.VERSION+'-previous-attempts-v1', session_id=contract.SESSION,
            attempts=[dict(attempt_number=i, previous_output=str(root), container_name=name, container_id=ident,
                files_sha256=sha, container_state=f.stopped, cuda_compute_pids=[], status='FAILED',
                authorization_reusable=False, execution_reserved=True)
                for i, (root, name, ident, sha) in enumerate(contract.PREDECESSORS, 1)])
        self.attempt = dict(contract_version=contract.VERSION+'-attempt-v1', attempt_id=contract.attempt_id(),
            attempt_number=3, session_id=contract.SESSION, stage='QWEN_E0', description_sha256=contract.DESCRIPTION_HASH,
            kind='MANUAL_OPERATOR_REQUESTED_THIRD_ATTEMPT', automatic_retry=False, gpu_authorized=False,
            status='PREPARED_WAITING_OPERATOR_AUTHORIZATION', created_at_utc='2026-11-20T18:00:00+00:00',
            previous_attempts_sha256=digest(canonical(self.history)), memory_policy=launcher.memory.binding())
        self.code = contract.code_hashes(launcher.ROOT)
        self.request = contract.request_for(f.legacy, f.session, self.attempt, self.history, self.code)
        for name, value in (('session', f.session), ('legacy-request', f.legacy), ('attempt', self.attempt),
                            ('previous-attempts', self.history), ('request', self.request)):
            write(self.package/f'{name}.json', value)
        self.plan = contract.plan_for(self.package, f.model, self.code,
            digest((self.package/'request.json').read_bytes()), self.attempt, self.history, f.state)
        write(self.package/'plan.json', self.plan)
        write(self.package/'authorization.pending.json', contract.pending(self.package))

    def replace(self, name, value):
        (self.package/f'{name}.json').write_bytes(canonical(value)+b'\n')

    def validate(self):
        with patch.object(contract, 'STATE', self.f.state), patch.object(contract, 'verify_snapshot'):
            return contract.validate(self.package, self.f.model)

    def approval(self):
        return {**contract.pending(self.package), 'approved': True, 'gpu_authorized': True,
                'status': 'OPERATOR_AUTHORIZED', 'expires_at_utc': '2099-11-20T00:00:00Z'}  # Solo fixture CPU.

    def test_valid_contract_and_exact_inference_semantics(self):
        self.assertEqual(self.validate(), self.request)
        self.assertIs(worker.generate, original_worker.generate)
        self.assertIs(worker.tokenize, original_worker.tokenize)
        for key in ('prompt', 'prompt_sha256', 'transcript', 'transcript_sha256', 'model', 'generation', 'limits'):
            self.assertEqual(self.request[key], self.f.request[key])
        self.assertEqual(self.plan['memory_policy'], self.request['memory_policy'])
        self.assertEqual(contract.pending(self.package)['memory_policy'], launcher.memory.binding())

    def test_policy_A_remains_default_B_requires_explicit_selection(self):
        self.assertEqual(launcher.memory.DEFAULT_POLICY, 'A')
        self.assertEqual(inspect.signature(launcher.execute).parameters['memory_policy'].default, 'A')
        with self.assertRaises(ValueError):launcher.memory.authorize_selection(self.plan, 'A')
        with self.assertRaises(ValueError):launcher.prepare(self.f.root/'never-created')
        self.assertFalse((self.f.root/'never-created').exists())

    def test_policy_version_code_window_and_limits_rejected(self):
        for key, value in [('version', 'wrong'), ('module_sha256', '0'*64), ('id', 'A'), ('window_ns', 11_000_000_000)]:
            self.replace('request', {**self.request, 'memory_policy': {**self.request['memory_policy'], key:value}})
            with self.subTest(key=key), self.assertRaises(ValueError):self.validate()

    def test_wrong_identity_and_old_attempt_rejected(self):
        for mutation in ({'attempt_id': contract.SECOND_ID}, {'attempt_number': 2}, {'session_id': 'other'},
                         {'automatic_retry': True}, {'gpu_authorized': True}, {'previous_attempts_sha256': '0'*64}):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                contract.identity({**self.attempt, **mutation}, self.history)

    def test_cancelled_changed_or_wrong_hash_session(self):
        for mutation in ({'session_id':'other'}, {'status':'cancelled'}, {'description_es':'changed'},
                         {'description_sha256':'0'*64}, {'current_stage':'CT2L_E0'}):
            session={**self.f.session,**mutation}
            session['session_sha256']=digest(canonical({k:v for k,v in session.items() if k!='session_sha256'}))
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                contract.request_for(self.f.legacy,session,self.attempt,self.history,self.code)

    def test_prompt_transcript_model_manifest_and_generation_changes(self):
        for key,value in [('prompt','changed'),('prompt_sha256','0'*64),('transcript','changed'),
            ('transcript_sha256','0'*64),('model',{**contract.MODEL,'revision':'wrong'}),
            ('model',{**contract.MODEL,'artifact_manifest_sha256':'0'*64}),
            ('generation',{**contract.GEN,'temperature':0.0}),('generation',{**contract.GEN,'seed':1}),
            ('generation',{**contract.GEN,'max_new_tokens':257}),('generation',{**contract.GEN,'enable_thinking':True})]:
            self.replace('request',{**self.request,key:value})
            with self.subTest(key=key),self.assertRaises(ValueError):self.validate()

    def test_code_hashes_rejected_before_checkpoint_read(self):
        self.replace('request',{**self.request,'execution_code_sha256':{**self.code,'scripts/run_dq_pilot38_qwen_e0_worker.py':'0'*64}})
        with patch.object(contract,'verify_snapshot') as snapshot,self.assertRaisesRegex(ValueError,'código'):
            contract.validate(self.package,self.f.model)
        snapshot.assert_not_called()

    def test_plan_policy_A_paths_timeout_next_stage_and_network_rejected(self):
        changes=[{'memory_policy':{'id':'A'}},{'lifecycle_sha256':'0'*64},
                 {'paths':{**self.plan['paths'],'host_output':str(contract.SECOND_ROOT)}},
                 {'limits':{**contract.LIMITS,'timeout_seconds':361}},
                 {'limits':{**contract.LIMITS,'next_stage':'CT2L_E0'}},
                 {'limits':{**contract.LIMITS,'network_permitted':True}},
                 {'limits':{**contract.LIMITS,'automatic_retries':1}}]
        for mutation in changes:
            self.replace('plan',{**self.plan,**mutation})
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):self.validate()

    def test_both_predecessors_preserved_and_not_reusable(self):
        contract.validate_history(self.history)
        for number in (0,1):
            for mutation in ({'status':'COMPLETED'},{'authorization_reusable':True},
                             {'container_state':{**self.f.stopped,'Running':True}},
                             {'files_sha256':{}},{'cuda_compute_pids':[123]}):
                history=copy.deepcopy(self.history);history['attempts'][number].update(mutation)
                with self.subTest(number=number,mutation=mutation),self.assertRaises((ValueError,KeyError)):
                    contract.validate_history(history)

    def test_old_authorizations_expiry_consumption_and_policy_rejected(self):
        contract.validate_authorization(self.package,self.approval())
        for mutation in ({'attempt_id':contract.SECOND_ID},{'attempt_number':2},{'authorization_consumed':True},
            {'memory_policy':{'id':'A'}},{'plan_sha256':'0'*64},{'expires_at_utc':'2026-01-01T00:00:00Z'},
            {'contract_version':'dq-pilot35-qwen-e0-authorization-v1'}):
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                contract.validate_authorization(self.package,{**self.approval(),**mutation})
        with self.assertRaises(ValueError):contract.validate_authorization(self.package,self.f.approval())

    def test_pending_is_not_approval_and_changes_rejected(self):
        with self.assertRaises(ValueError):contract.validate_authorization(self.package,contract.pending(self.package))
        self.replace('authorization.pending',{**contract.pending(self.package),'approved':True})
        with self.assertRaises(ValueError):self.validate()

    def test_checkpoint_validation_required(self):
        with patch.object(contract,'STATE',self.f.state),patch.object(contract,'verify_snapshot',side_effect=ValueError('manifest invalid')) as snapshot,self.assertRaisesRegex(ValueError,'manifest'):
            contract.validate(self.package,self.f.model)
        snapshot.assert_called_once_with(self.f.model,full=True)

    def test_runtime_validation_and_claim_cpu(self):
        payload={p.name:json.loads(p.read_text()) for p in self.package.iterdir()}
        approval=self.approval();approved_bytes=canonical(approval)+b'\n';package_hashes=hashes(self.package)
        payload['authorization.approved.json']=approval
        payload['claim.json']=dict(session_id=contract.SESSION,attempt_id=self.attempt['attempt_id'],attempt_number=3,
            **package_hashes,authorization_sha256=digest(approved_bytes))
        with patch.object(contract,'STATE',self.f.state),patch.object(contract,'read',side_effect=lambda p:payload[p.name]),\
             patch.object(contract,'hashes',return_value=package_hashes),patch.object(contract,'code_hashes',return_value=self.code),\
             patch.object(launcher.memory,'binding',return_value=self.request['memory_policy']),\
             patch.object(Path,'read_bytes',return_value=approved_bytes),patch.object(contract,'verify_snapshot'):
            self.assertEqual(contract.validate(Path('/pilot'),Path('/model'),execute=True),self.request)
            payload['claim.json']['attempt_id']=contract.SECOND_ID
            with self.assertRaises(ValueError):contract.validate(Path('/pilot'),Path('/model'),execute=True)

    def test_registry_and_session_live_binding(self):
        with patch.object(launcher,'STATE',self.f.state), patch.object(launcher.base,'STATE',self.f.root):
            (self.f.state/contract.SESSION).mkdir(mode=0o700)
            write(launcher.registry(),launcher.registration(self.package))
            with patch.object(contract,'STATE',self.f.state),patch.object(contract,'verify_snapshot'),\
                 patch.object(launcher.base,'MODEL_PATH',self.f.model),\
                 patch.object(launcher.base,'durable',return_value=(self.package/'session.json').read_bytes()),\
                 patch.object(launcher,'previous_history',return_value=self.history):
                self.assertEqual(launcher.validate_package(self.package,memory_policy='B'),self.request)
                with patch.object(launcher.base,'durable',return_value=b'changed'),self.assertRaises(ValueError):
                    launcher.validate_package(self.package,memory_policy='B')
            with self.assertRaisesRegex(ValueError,'ya preparado'):launcher.prepare(self.f.root/'never',memory_policy='B')

    def test_docker_only_Qwen_no_network_full_readonly_code(self):
        args=launcher.docker_create('CPU',self.package,self.f.root/'output')
        self.assertIn('--pull=never',args);self.assertIn('--network=none',args)
        self.assertIn('scripts.run_dq_pilot38_qwen_e0_worker',args)
        self.assertFalse(any('ct2l' in arg.lower() or 'dlgpr' in arg.lower() for arg in args))
        for name in self.code:
            if name.startswith('scripts/'):
                self.assertTrue(any(f'dst=/code/{name},readonly' in arg for arg in args),name)

    def test_cpu_worker_does_not_generate(self):
        with patch('sys.argv',['worker','--validate-only']),\
             patch.dict(worker.os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',NVIDIA_VISIBLE_DEVICES='void',CUDA_VISIBLE_DEVICES=''),\
             patch.object(worker.contract,'validate',return_value=self.request),patch.object(worker,'generate') as generate,\
             patch('sys.stdout',new_callable=io.StringIO) as out:
            worker.main()
        generate.assert_not_called();result=json.loads(out.getvalue())
        self.assertFalse(result['model_loaded']);self.assertFalse(result['gpu_executed'])

    def test_cpu_worker_rejects_nonisolated_validation(self):
        with patch('sys.argv',['worker','--validate-only']),patch.dict(worker.os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',NVIDIA_VISIBLE_DEVICES='all'),\
             patch.object(worker,'generate') as generate,self.assertRaises(ValueError):worker.main()
        generate.assert_not_called()

    def test_concurrent_launch_shared_lock(self):
        def nested(*args,**kwargs):
            with self.assertRaises(BlockingIOError):launcher.execute(self.package,Path('CPU'),memory_policy='B')
        with patch.object(launcher,'STATE',self.f.state),patch.object(launcher.base,'STATE',self.f.root),patch.object(launcher,'once',side_effect=nested) as once:
            launcher.execute(self.package,Path('CPU'),memory_policy='B')
        once.assert_called_once()

    def test_preflight_failure_does_not_reserve_or_launch(self):
        approval=self.f.root/'CPU-approved.json';write(approval,self.approval())
        with patch.object(launcher,'STATE',self.f.state),patch.object(launcher,'validate_package',return_value=self.request),\
             patch.object(launcher.base,'command',return_value=(contract.IMAGE+' arm64').encode()) as command,\
             patch.object(launcher,'preflight',side_effect=ValueError('swap gate')),self.assertRaises(ValueError):
            launcher.once(self.package,approval,memory_policy='B')
        self.assertEqual(command.call_count,1)
        self.assertFalse((self.f.state/contract.SESSION/'attempts'/self.attempt['attempt_id']).exists())
        self.assertTrue((self.package.parent/'execution-preflight-failed.json').exists())

    def test_reserved_attempt_rejected_no_docker(self):
        output=self.f.state/contract.SESSION/'attempts'/self.attempt['attempt_id'];output.mkdir(parents=True)
        approval=self.f.root/'CPU-approved.json';write(approval,self.approval())
        with patch.object(launcher,'STATE',self.f.state),patch.object(launcher,'validate_package',return_value=self.request),\
             patch.object(launcher.base,'command') as command,self.assertRaisesRegex(ValueError,'retry'):
            launcher.once(self.package,approval,memory_policy='B')
        command.assert_not_called()

    def test_timeout_persists_postflight_terminal_and_never_continues(self):
        approval=self.f.root/'CPU-approved.json';write(approval,self.approval())
        def preflight(samples):samples.append(self.f.baseline)
        def command(*args,**kwargs):
            return (contract.IMAGE+' arm64').encode() if args[:3]==('docker','image','inspect') else b'f'*64
        with patch.object(launcher,'STATE',self.f.state),patch.object(launcher,'validate_package',return_value=self.request),\
             patch.object(launcher,'preflight',side_effect=preflight),patch.object(launcher.base,'command',side_effect=command),\
             patch.object(launcher.base,'durable',return_value=(self.package/'session.json').read_bytes()),\
             patch.object(launcher.memory,'PolicyB',return_value=None),\
             patch.object(launcher.lifecycle,'start_with_policy',side_effect=TimeoutError('CPU timeout')) as start,\
             patch.object(launcher.lifecycle,'finish',side_effect=ValueError('CPU termination failed')) as finish,\
             self.assertRaisesRegex(ValueError,'CPU timeout'):
            launcher.once(self.package,approval,memory_policy='B')
        output=self.f.state/contract.SESSION/'attempts'/self.attempt['attempt_id']
        self.assertEqual(json.loads((output/'terminal-commit.json').read_text())['status'],'FAILED')
        self.assertFalse(json.loads((output/'postflight.json').read_text())['container_termination_verified'])
        self.assertTrue((output/'runtime-telemetry.json').exists());start.assert_called_once();finish.assert_called_once()

    def test_modules_do_not_import_models_and_uuid_unique(self):
        self.assertNotIn('torch',sys.modules);self.assertNotIn('transformers',sys.modules)
        self.assertNotEqual(contract.attempt_id(),contract.attempt_id())

    def test_prepare_uses_durable_description_no_gpu_or_approval(self):
        target=self.f.root/'new-pending'
        old=self.f.root/'legacy.json';write(old,self.f.legacy)
        session_bytes=(self.package/'session.json').read_bytes()
        def preflight(samples,count=3):samples.extend([self.f.baseline]*count)
        with patch.object(launcher,'STATE',self.f.state),patch.object(contract,'STATE',self.f.state),\
             patch.object(launcher.base,'STATE',self.f.root),patch.object(launcher.base,'OLD',old),\
             patch.object(launcher.base,'MODEL_PATH',self.f.model),patch.object(launcher.base,'durable',return_value=session_bytes),\
             patch.object(launcher.base,'command',return_value=(contract.IMAGE+' arm64').encode()) as command,\
             patch.object(launcher,'previous_history',return_value=self.history),patch.object(launcher,'preflight',side_effect=preflight),\
             patch.object(contract,'verify_snapshot'),\
             patch.object(worker,'generate') as generate:
            result=launcher.prepare(target,memory_policy='B')
        generate.assert_not_called();self.assertEqual(command.call_count,1)
        self.assertEqual((target/'session.json').read_bytes(),session_bytes)
        self.assertEqual(result['attempt_number'],3)
        self.assertFalse((target/'authorization.approved.json').exists())
        self.assertFalse((self.f.state/contract.SESSION/'attempts').exists())
        self.assertFalse(json.loads((target/'authorization.pending.json').read_text())['gpu_authorized'])

    def test_prepare_preflight_failure_no_package_or_registry(self):
        old=self.f.root/'legacy.json';write(old,self.f.legacy)
        target=self.f.root/'never-pending'
        with patch.object(launcher,'STATE',self.f.state),patch.object(launcher.base,'STATE',self.f.root),\
             patch.object(launcher.base,'OLD',old),patch.object(launcher.base,'durable',return_value=(self.package/'session.json').read_bytes()),\
             patch.object(launcher,'previous_history',return_value=self.history),\
             patch.object(launcher.base,'command',return_value=(contract.IMAGE+' arm64').encode()),\
             patch.object(launcher,'preflight',side_effect=ValueError('preflight failed')),self.assertRaises(ValueError):
            launcher.prepare(target,memory_policy='B')
        self.assertFalse(target.exists());self.assertFalse((self.f.state/contract.SESSION/'attempt-3.prepared.json').exists())

    def test_cli_default_A_not_implicitly_promoted(self):
        with patch('sys.argv',['launcher','validate','--package','/cpu/package']),patch.object(launcher,'validate_package') as validate:
            launcher.main()
        self.assertEqual(validate.call_args.kwargs,{'memory_policy':'A'})


class ReplayTests(policy_fixtures.TelemetryMixin,unittest.TestCase):
    def test_real_attempt2_A_STOP_B_WATCH_unchanged(self):
        with self.assertRaises(ValueError):launcher.base.gate(self.points[-1],self.baseline,self.points[-1]['worker_pid'])
        self.assertEqual(self.armed().evaluate(self.points[-1])['decision'],'WATCH_GLOBAL_RECLAIM')

    def test_attempt3_integrated_warning_postflight_binding_CPU(self):
        fixture=AttemptTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        approval=fixture.f.root/'CPU-only-approved.json';write(approval,fixture.approval())
        output=fixture.f.state/contract.SESSION/'attempts'/fixture.attempt['attempt_id']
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
                write(output/'attempt-result-binding.json',dict(contract_version=contract.VERSION+'-result-binding-v1',
                    session_id=contract.SESSION,attempt_id=fixture.attempt['attempt_id'],attempt_number=3,
                    **hashes(output/'bound-inputs'),result_sha256=digest((output/'qwen-e0.json').read_bytes())))
            return state
        def command(*args,**kwargs):
            return (contract.IMAGE+' arm64').encode() if args[:3]==('docker','image','inspect') else container.encode()
        def preflight(samples):samples.append(self.baseline)
        with patch.object(launcher,'STATE',fixture.f.state),patch.object(launcher,'validate_package',return_value=fixture.request),\
             patch.object(launcher,'preflight',side_effect=preflight),patch.object(launcher.base,'durable',return_value=(fixture.package/'session.json').read_bytes()),\
             patch.object(launcher.base,'command',side_effect=command),patch.object(launcher.base,'info',side_effect=info),\
             patch.object(launcher.base,'stop',return_value=stopped),patch.object(launcher.base,'sample',side_effect=points+[final]),\
             patch.object(launcher.lifecycle.time,'sleep'),patch.object(launcher.time,'monotonic_ns',return_value=self.points[0]['timestamp']['monotonic_ns']):
            launcher.once(fixture.package,approval,memory_policy='B')
        terminal=json.loads((output/'terminal-commit.json').read_text())
        postflight=json.loads((output/'postflight.json').read_text())
        self.assertEqual(terminal['status'],'COMPLETED_WITH_MEMORY_WARNING')
        self.assertEqual(terminal['attempt_number'],3);self.assertTrue(postflight['verified'])
        self.assertEqual(postflight['memory_policy']['episodes'][0]['status'],'CLOSED_WORKER_TERMINATED')
        self.assertEqual(postflight['memory_policy']['version'],launcher.memory.VERSION)


if __name__ == '__main__':
    unittest.main()
