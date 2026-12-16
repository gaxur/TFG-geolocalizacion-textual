"""Fixtures pequeños de la ruta G1. Ejecutables con el runtime fijado y CUDA oculta."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.dq_pilot_generation_transaction_v1 import sha_file
from research.dq_pilot_supervised_visual_v1 import ContractError
from scripts.dq_gb10_g1_worker import copy_parameter
from scripts.dq_gb10_verified_shards import verify_shard


class G1LoaderTests(unittest.TestCase):
    def setUp(self):
        try:
            import torch
            from safetensors import safe_open
            from safetensors.torch import save_file
        except ImportError as exc:
            self.skipTest(str(exc))
        self.torch = torch
        self.safe_open = safe_open
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)/'fixture.safetensors'
        self.expected = torch.arange(28,dtype=torch.bfloat16).reshape(4,7)
        save_file({'block.weight':self.expected},self.path)

    def test_verified_descriptor_and_chunked_parameter_assignment(self):
        torch = self.torch
        model = torch.nn.Module()
        model.add_module('block',torch.nn.Linear(7,4,device='meta',bias=False))
        with self.path.open('rb') as f:
            manifest = dict(size_bytes=self.path.stat().st_size,sha256=sha_file(self.path))
            verify_shard(f,manifest)
            with self.safe_open(f'/proc/self/fd/{f.fileno()}',framework='pt',device='cpu') as mapped:
                actual = mapped.get_tensor('block.weight')
                self.assertEqual(copy_parameter(torch,model,'block.weight',actual,'cpu',chunk_bytes=12),56)
                self.assertNotEqual(model.block.weight.data_ptr(),actual.data_ptr())
        self.assertFalse(model.block.weight.is_meta)
        self.assertEqual(model.block.weight.dtype,torch.bfloat16)
        self.assertTrue(torch.equal(model.block.weight,self.expected))
        self.assertFalse(torch.cuda.is_initialized())

    def test_rejects_bad_digest_and_non_bf16_source(self):
        torch = self.torch
        with self.path.open('rb') as f:
            with self.assertRaises(ContractError):
                verify_shard(f,dict(size_bytes=self.path.stat().st_size,sha256='0'*64))
        model = torch.nn.Module()
        model.add_module('block',torch.nn.Linear(7,4,device='meta',bias=False))
        with self.assertRaises(ContractError):
            copy_parameter(torch,model,'block.weight',self.expected.float(),'cpu',chunk_bytes=12)
        self.assertTrue(model.block.weight.is_meta)

    def test_reusable_staging_trace_tracks_offsets_and_tail(self):
        from io import BytesIO
        import json

        from scripts.dq_gb10_g1_worker import TransferTrace

        torch = self.torch
        model = torch.nn.Module()
        model.add_module('block', torch.nn.Linear(7, 4, device='meta', bias=False))
        staging = torch.empty(6, dtype=torch.bfloat16)
        log = BytesIO()
        trace = TransferTrace(log, None, 'a'*64)
        self.assertEqual(copy_parameter(torch, model, 'block.weight', self.expected, 'cpu',
                                        chunk_bytes=12, staging=staging, event=trace.write), 56)
        rows = [json.loads(line) for line in log.getvalue().splitlines()]
        before = [x for x in rows if x['phase'] == 'h2d_before']
        after = [x for x in rows if x['phase'] == 'h2d_after']
        self.assertEqual([x['offset_bytes'] for x in before], [0,12,24,36,48])
        self.assertEqual([x['bytes_transferred'] for x in after], [12,24,36,48,56])
        self.assertEqual(after[-1]['block_bytes'], 8)
        self.assertTrue(torch.equal(model.block.weight,self.expected))
        self.assertFalse(torch.cuda.is_initialized())

    def test_interrupted_block_retains_start_and_committed_byte_count(self):
        from io import BytesIO
        import json

        from scripts.dq_gb10_g1_worker import TransferTrace

        torch = self.torch
        model = torch.nn.Module()
        model.add_module('block', torch.nn.Linear(7, 4, device='meta', bias=False))
        log = BytesIO()
        trace = TransferTrace(log, None, 'b'*64)

        def interrupt(phase, **fields):
            trace.write(phase, **fields)
            if phase == 'h2d_before' and fields['offset_bytes'] == 12:
                raise RuntimeError('fixture_stop')

        with self.assertRaisesRegex(RuntimeError, 'fixture_stop'):
            copy_parameter(torch, model, 'block.weight', self.expected, 'cpu',
                           chunk_bytes=12, staging=torch.empty(6,dtype=torch.bfloat16), event=interrupt)
        last = json.loads(log.getvalue().splitlines()[-1])
        self.assertEqual((last['phase'],last['offset_bytes'],last['bytes_transferred']), ('h2d_before',12,12))
        self.assertTrue(model.block.weight.is_meta)

    def test_cuda_copy_protocol_waits_before_reusing_staging(self):
        from contextlib import contextmanager
        from unittest.mock import patch

        torch = self.torch
        calls = []

        class Stream:
            def synchronize(self):
                calls.append('wait')

        stream = Stream()

        class FakeCuda:
            @contextmanager
            def stream(self, current):
                self_outer.assertIs(current, stream)
                yield

        class TorchWithFakeCuda:
            bfloat16, device, nn = torch.bfloat16, torch.device, torch.nn
            cuda = FakeCuda()

            @staticmethod
            def empty(shape, *, dtype, device):
                return torch.empty(shape, dtype=dtype, device='cpu')

        self_outer = self
        model = torch.nn.Module()
        model.add_module('block', torch.nn.Linear(7, 4, device='meta', bias=False))
        with patch.object(torch.Tensor, 'is_pinned', return_value=True):
            copy_parameter(TorchWithFakeCuda, model, 'block.weight', self.expected, 'cuda:0',
                           chunk_bytes=12, staging=torch.empty(6,dtype=torch.bfloat16), stream=stream,
                           event=lambda phase, **fields: calls.append(phase))
        self.assertEqual(calls, ['allocate_before','allocate_after']+
                         ['stage_before','h2d_before','wait','h2d_after']*5)
        self.assertTrue(torch.equal(model.block.weight, self.expected))
        self.assertFalse(torch.cuda.is_initialized())

    def test_verified_descriptor_maps_and_fails_closed_on_path_replacement(self):
        from scripts.dq_gb10_verified_shards import verified_shards
        manifest = {'shards': [dict(filename=self.path.name, size_bytes=self.path.stat().st_size,
                                    sha256=sha_file(self.path))]}
        record = None
        with self.assertRaisesRegex(ContractError, 'identidad'):
            with verified_shards(self.path.parent, manifest) as source:
                record = source[self.path.name]
                with self.safe_open(record.fd_path, framework='pt', device='cpu') as mapped:
                    self.assertTrue(self.torch.equal(mapped.get_tensor('block.weight'), self.expected))
                self.path.rename(self.path.with_suffix('.original'))
                self.path.write_bytes(b'substituted')
                record.check()
        self.assertIsNotNone(record)
        self.assertTrue(record.stream.closed)

    def test_prewritable_file_or_break_cannot_be_consumed(self):
        import os
        from scripts.dq_gb10_verified_shards import verified_shards
        shard = dict(filename=self.path.name, size_bytes=self.path.stat().st_size, sha256=sha_file(self.path))
        with self.path.open('r+b'):
            with self.assertRaises(BlockingIOError):
                with verified_shards(self.path.parent, {'shards':[shard]}):
                    self.fail('preexisting writer allowed')
        with self.assertRaisesRegex(ContractError, 'SIGIO'):
            with verified_shards(self.path.parent, {'shards':[shard]}) as source:
                record = source[self.path.name]
                with self.assertRaises(BlockingIOError):
                    os.open(self.path, os.O_WRONLY | os.O_NONBLOCK)
                record.check_lease()
        self.assertTrue(record.stream.closed)
        with self.path.open('r+b'):
            pass

    def test_all_sha_before_materialization_and_no_redundant_hash(self):
        from io import BytesIO
        import json
        from unittest.mock import patch
        from scripts import dq_gb10_g1_worker as loader
        from scripts import dq_gb10_verified_shards as leases
        from scripts.prepare_dq_pilot52_visual import digest, file_digest

        second = self.path.with_name('second.safetensors')
        from safetensors.torch import save_file
        save_file({'other.weight':self.expected}, second)
        files = (self.path, second)
        manifest = dict(shards=[dict(filename=p.name, size_bytes=p.stat().st_size, sha256=sha_file(p)) for p in files])
        index = dict(weight_map={'block.weight':self.path.name,'other.weight':second.name})
        root = self.path.parent
        contents = {'atlas-checkpoint-manifest.json':manifest, 'model.safetensors.index.json':index, 'config.json':{}}
        for name, data in contents.items():
            (root/name).write_text(json.dumps(data))
        calls, captured, io = [], [], BytesIO()
        real_verify = leases.verify_shard

        def verify(fp, shard):
            calls.append(shard['filename'])
            return real_verify(fp, shard)

        def fake_materialize(_manifest, keys, _config, shapes, records, trace):
            self.assertEqual(calls, [p.name for p in files])
            self.assertEqual(keys,index['weight_map'])
            self.assertEqual(shapes, dict.fromkeys(keys, [4,7]))
            self.assertEqual([json.loads(r)['phase'] for r in io.getvalue().splitlines()],
                             ['verify_shard_before','verify_shard_after']*2+['all_shards_preverified'])
            captured.extend(records.values())
            raise RuntimeError('materialization fixture failed')

        trace = loader.TransferTrace(io, None, 'a'*64)
        hashes = {name:file_digest((root/name).read_bytes()) for name in contents}
        with patch.object(loader,'CHECKPOINT_MANIFEST',hashes['atlas-checkpoint-manifest.json']),                 patch.object(loader,'AUXILIARY',hashes), patch.object(loader,'EXPECTED_TENSORS',2),                 patch.object(loader,'materialize_verified',side_effect=fake_materialize),                 patch.object(leases,'verify_shard',side_effect=verify):
            with self.assertRaisesRegex(RuntimeError,'fixture failed'):
                loader.load_progressive(root, trace, digest(dict.fromkeys(index['weight_map'], [4,7])))
        self.assertEqual(len(captured), 2)
        self.assertTrue(all(record.stream.closed for record in captured))
        self.assertEqual(len(calls),2)

        # Un SHA incorrecto falla sin llegar a la frontera de materialización.
        manifest['shards'][1]['sha256'] = '0'*64
        (root/'atlas-checkpoint-manifest.json').write_text(json.dumps(manifest))
        with patch.object(loader,'CHECKPOINT_MANIFEST',sha_file(root/'atlas-checkpoint-manifest.json')),                 patch.object(loader,'AUXILIARY',hashes), patch.object(loader,'materialize_verified') as materialize:
            with self.assertRaisesRegex(ContractError, 'sha256'):
                loader.load_progressive(root, loader.TransferTrace(BytesIO(),None,'b'*64), 'c'*64)
            materialize.assert_not_called()
        for path in files:
            with path.open('r+b'):
                pass
