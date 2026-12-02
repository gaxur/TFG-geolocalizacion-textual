"""Pruebas sin pesos, modelos ni llamadas externas para la verificación Q1."""
import errno
import hashlib
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import run_dq_checkpoint_verification as validation
from scripts import run_dq_cpu_worker as worker


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.payload = bytes(range(251)) * 11
        self.file = self.root/'shard.safetensors'
        self.file.write_bytes(self.payload)
        self.sha = hashlib.sha256(self.payload).hexdigest()

    def test_complete_and_last_short_block(self):
        with self.file.open('rb') as original:
            expected = hashlib.file_digest(original, 'sha256').hexdigest()
        result = worker.hash_checkpoint_file(self.file, len(self.payload), bytearray(290))
        self.assertEqual((result['sha256'], result['bytes_read']), (expected, len(self.payload)))

    def test_fallback_without_fadvise(self):
        with patch.object(worker.os, 'preadv', side_effect=OSError(errno.EOPNOTSUPP, 'sin flag')):
            with patch.dict(worker.os.__dict__):
                worker.os.__dict__.pop('posix_fadvise', None)
                result = worker.hash_checkpoint_file(self.file, len(self.payload), bytearray(290))
                self.assertEqual((result['strategy'], result['fadvise'], result['sha256']), ('buffered', [], self.sha))

    def test_incomplete_during_read(self):
        with patch.object(worker.os, 'preadv', return_value=0):
            with self.assertRaisesRegex(ValueError, 'incompleto'):
                worker.hash_checkpoint_file(self.file, len(self.payload), bytearray(290))

    def test_incomplete_before_read(self):
        with self.assertRaisesRegex(ValueError, 'tamaño'):
            worker.hash_checkpoint_file(self.file, len(self.payload)+1, bytearray(290))

    def test_read_error_does_not_retry_and_closes_descriptor(self):
        fds = []
        def fail(fd, *_args):
            fds.append(fd)
            raise OSError(errno.EIO, 'fallo sintético')
        with patch.object(worker.os, 'preadv', side_effect=fail):
            with self.assertRaisesRegex(OSError, 'fallo sintético'):
                worker.hash_checkpoint_file(self.file, len(self.payload), bytearray(290))
        self.assertEqual(len(fds), 1)
        with self.assertRaises(OSError) as error:
            os.fstat(fds[0])
        self.assertEqual(error.exception.errno, errno.EBADF)

    def test_manifest_rejects_alteration_and_preserves_receipt(self):
        manifest = self.root/'atlas-checkpoint-manifest.json'
        manifest.write_text(json.dumps({'shards': [
            dict(filename=self.file.name, size_bytes=len(self.payload), sha256=self.sha)]}))
        status = worker.Status(self.root, 'a'*64)
        with patch.object(worker, 'check_checkpoint_files', return_value={}):
            self.assertEqual(worker.verify_shards(self.root, status=status), {self.file.name: self.sha})
            self.assertEqual(worker.read(self.root/'progress.json')['event'], 'complete')
            self.file.write_bytes(b'z'+self.payload[1:])
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                worker.verify_shards(self.root)
        self.assertEqual([row['stage'] for row in map(json.loads, (self.root/'phases.jsonl').read_text().splitlines())],
                         ['CHECKPOINT_VERIFICATION']*3)

    def test_receipt_requires_all_files_and_no_inference(self):
        files = {f'{i}.safetensors': dict(sha256=self.sha, size_bytes=len(self.payload)) for i in range(4)}
        expected = {'files': files}
        receipt = dict(files={name: dict(sha256=self.sha, bytes_read=len(self.payload),
                                        strategy='RWF_DONTCACHE') for name in files},
                       operation_sha256=validation.digest(expected), model_loads=0, generate_calls=0,
                       bytes_verified=4*len(self.payload), shard_count=4, block_bytes=worker.BLOCK_BYTES)
        self.assertTrue(validation.valid_receipt(receipt, expected))
        self.assertFalse(validation.valid_receipt({**receipt, 'generate_calls':1}, expected))
        self.assertFalse(validation.valid_receipt({**receipt, 'files':{}}, expected))

    def test_phases_match_measurement_boundaries(self):
        status = worker.Status(self.root, 'a'*64)
        for stage in ('MODEL_LOADING', 'MODEL_READY', 'PROCESSING', 'GENERATING', 'GENERATION', 'RELEASING'):
            status.emit(stage, {})
        events = list(map(json.loads, (self.root/'phases.jsonl').read_text().splitlines()))
        self.assertEqual([event['stage'] for event in events],
                         ['MODEL_LOADING', 'MODEL_READY', 'VISUAL_PREPROCESSING', 'GENERATION', 'RELEASING'])
        self.assertGreaterEqual(events[1]['weight_load_ns'], 0)

    def test_dispatch_verification_only_requires_armed_and_never_uses_model(self):
        packet = self.root/'packet'
        packet.mkdir()
        control = self.root/'dq56-control'
        control.mkdir()
        path = packet/'plan.pending.json'
        expected = dict(purpose=validation.PURPOSE, checkpoint=str(self.root), supplementary={})
        plan = dict(operation_sha256=validation.digest(expected),
                    files={'cpu_worker':validation.file_digest(Path(worker.__file__).read_bytes())})
        sha = validation.digest(plan)
        path.write_bytes(validation.native_bytes(dict(expected=expected, plan=plan, plan_sha256=sha)))
        args = SimpleNamespace(checkpoint=self.root, control=control, verification_plan=path)
        (control/'armed').write_bytes(validation.native_bytes(dict(operation_sha256=plan['operation_sha256'])))
        with patch.object(worker, 'verify_shards', return_value={}) as verify:
            with patch.object(worker, 'TransformersCPUResident', side_effect=AssertionError('no model')) as model:
                with self.assertRaises(FileNotFoundError):
                    worker.verification_only(args)
                verify.assert_not_called()
                (control/'authorization.json').write_bytes(validation.native_bytes(dict(
                    operation_sha256=plan['operation_sha256'], plan_sha256=sha, purpose=validation.PURPOSE)))
                with patch('builtins.print'):
                    worker.verification_only(args)
                verify.assert_called_once()
                model.assert_not_called()


class ReplayTests(unittest.TestCase):
    def test_four_frozen_traces(self):
        trials = [('real','f207d7ee',132,'OK','stable'), ('real','ba746935',200,'OK','stable'),
                  ('real','e9b7e51b',179,'OK','stable'),
                  ('general-development','876700fa',17,'STOP','cgroup_memory_pressure')]
        root = validation.PROJECT/'.runtime'
        for env, prefix, count, verdict, reason in trials:
            with self.subTest(operation=prefix):
                operation = next((root/f'mvp-{env}'/'operations').glob(prefix+'*'))
                raw = (operation/'dq56-control/monitor.jsonl').read_bytes()
                decision = worker.read(next((operation/'state').glob('*/decision.json')))
                self.assertEqual(validation.file_digest(raw),
                                 decision['postflight']['host_snapshot']['memory_monitor']['sha256'])
                plan = worker.read(operation/'packet/plan.pending.json')['plan']
                self.assertEqual(validation.file_digest(validation.host.HOST_CODE.read_bytes()), plan['files']['host_adapter'])
                rows = list(map(json.loads, raw.splitlines()))
                guard = validation.host.CPUMemoryGuard(allow_warning=True)
                self.assertEqual(len(rows), count)
                for row in rows:
                    result = guard.observe(row, exited=row['cgroup_memory'] is None)
                    self.assertEqual(result, {key:row[key] for key in result})
                self.assertEqual((result['memory_guard'], result['memory_guard_reason']), (verdict, reason))


if __name__ == '__main__':
    unittest.main()


class QwenSnapshotTests(unittest.TestCase):
    def setUp(self):
        from scripts import qwen_snapshot_verification as qwen
        from scripts.dq_pilot32_e0_contract import GEN
        from src.tfg_phase0.f5_text_transform import hash_tree_manifest

        self.qwen = qwen
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.shard = self.root / "weights.safetensors"
        self.payload = b"qwen checkpoint fixture" * 250
        self.shard.write_bytes(self.payload)
        (self.root / "config.json").write_text(json.dumps({"max_position_embeddings": GEN["context_tokens"]}))
        (self.root / "generation_config.json").write_text(json.dumps({
            key: GEN[key] for key in ("pad_token_id", "eos_token_id")
        }))
        (self.root / ".cache").mkdir()
        (self.root / ".cache" / "ignored").write_bytes(b"excluded")
        self.manifest = hash_tree_manifest(self.root)

    def test_same_manifest_and_files_for_both_readers(self):
        with patch.dict(self.qwen.MODEL, artifact_manifest_sha256=self.manifest):
            baseline = self.qwen.verify_qwen_snapshot(self.root, strategy="buffered")
            optimized = self.qwen.verify_qwen_snapshot(self.root)
        self.assertEqual(optimized["manifest_sha256"], self.manifest)
        self.assertEqual(optimized["files"], baseline["files"])
        self.assertEqual(optimized["block_bytes"], 1024**2)
        self.assertEqual(len(optimized["files"]), 3)
        self.assertEqual(optimized["model_loads"], 0)

    def test_modified_and_truncated_snapshot_both_fail(self):
        with patch.dict(self.qwen.MODEL, artifact_manifest_sha256=self.manifest):
            for data in (b"x" + self.payload[1:], self.payload[:-1]):
                with self.subTest(size=len(data)):
                    self.shard.write_bytes(data)
                    with self.assertRaisesRegex(ValueError, "manifiesto SHA-256"):
                        self.qwen.verify_qwen_snapshot(self.root)
