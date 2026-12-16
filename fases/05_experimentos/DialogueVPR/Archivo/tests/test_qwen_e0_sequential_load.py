"""Pruebas CPU DQ-PILOT.40: ningún peso Qwen ni acceso a CUDA."""
from concurrent.futures import Future
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from importlib import import_module

experiment = import_module("fases.05_experimentos.Qwen.qwen_e0_sequential_load")


class ExperimentTests(unittest.TestCase):
    def test_flag_restored_on_error(self):
        key = experiment.ASYNC_LOAD_SWITCH
        for prior in (None, '0'):
            with self.subTest(prior=prior), patch.dict(os.environ):
                if prior is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = prior
                with self.assertRaisesRegex(RuntimeError, 'simulated'), experiment.sequential_materialization():
                    self.assertEqual(os.environ[key], '1')
                    raise RuntimeError('simulated')
                self.assertEqual(os.environ.get(key), prior)

    def test_delegates_unchanged_to_original_generator(self):
        request, model, output = {}, Path('model'), Path('output')

        def check(*args):
            self.assertEqual(os.environ[experiment.ASYNC_LOAD_SWITCH], '1')
            self.assertIs(args[0], request)

        with patch('scripts.run_dq_pilot32_qwen_e0_worker.generate', side_effect=check) as original:
            experiment.generate_sequential(request, model, output)
            original.assert_called_once_with(request, model, output)

    @staticmethod
    def cpu_runtime():
        try:
            import torch
            import transformers
        except ImportError as error:
            raise unittest.SkipTest('requiere dependencias locales de la imagen E0') from error
        if transformers.__version__ != '5.9.0':
            raise unittest.SkipTest('prueba del loader exacto de Transformers 5.9.0')
        return torch, transformers

    def test_real_sharded_loader_uses_futures_or_deferred_callables(self):
        torch, transformers = self.cpu_runtime()
        from transformers import core_model_loading as loader

        # Modelo sintético diminuto no-Qwen; guarda safetensors BF16 en varios shards.
        with tempfile.TemporaryDirectory() as tmp, torch.random.fork_rng(devices=[]), patch.dict(os.environ):
            torch.random.default_generator.manual_seed(0)
            config = transformers.GPT2Config(vocab_size=32, n_positions=16, n_embd=16,
                                             n_head=2, n_layer=1, bos_token_id=1, eos_token_id=2)
            source = transformers.GPT2LMHeadModel(config).to(dtype=torch.bfloat16).eval()
            source.save_pretrained(tmp, max_shard_size='1KB', safe_serialization=True)
            self.assertGreater(len(list(Path(tmp).glob('model-*.safetensors'))), 1)
            original = loader.spawn_materialize
            kwargs = dict(torch_dtype='auto', local_files_only=True, trust_remote_code=False, device_map='cpu')

            def traced_load(expected_async):
                pending = []

                def record(*args, **kw):
                    work = original(*args, **kw)
                    self.assertEqual(isinstance(work, Future), expected_async)
                    self.assertEqual(callable(work), not expected_async)
                    pending.append(work)
                    return work

                with patch.object(loader, 'spawn_materialize', side_effect=record):
                    result = transformers.AutoModelForCausalLM.from_pretrained(tmp, **kwargs)
                self.assertGreater(len(pending), 1)
                return result

            os.environ.pop(experiment.ASYNC_LOAD_SWITCH, None)
            baseline = traced_load(True)
            with experiment.sequential_materialization():
                candidate = traced_load(False)
            a, b = baseline.state_dict(), candidate.state_dict()
            self.assertEqual(a.keys(), b.keys())
            for name, value in a.items():
                self.assertEqual(b[name].dtype, value.dtype, name)
                self.assertEqual(b[name].device.type, 'cpu', name)
                self.assertTrue(torch.equal(value, source.state_dict()[name]), name)
                self.assertTrue(torch.equal(value, b[name]), name)
            self.assertEqual(baseline.generation_config.to_dict(), candidate.generation_config.to_dict())
            inputs = torch.tensor([[1, 4, 7]])
            with torch.inference_mode():
                greedy = dict(max_new_tokens=2, do_sample=False, pad_token_id=2,
                              attention_mask=torch.ones_like(inputs))
                self.assertTrue(torch.equal(baseline.generate(inputs, **greedy), candidate.generate(inputs, **greedy)))

    @unittest.skipUnless(os.environ.get('DQ40_TOKENIZER') and os.environ.get('DQ40_REQUEST'),
                         'requiere archivos locales de tokenizer y request histórico')
    def test_real_e0_tokenizer_and_generation_contract_without_weights(self):
        torch, transformers = self.cpu_runtime()
        from scripts.run_dq_pilot32_qwen_e0_worker import GEN, digest, tokenize

        folder = Path(os.environ['DQ40_TOKENIZER'])
        self.assertFalse(list(folder.glob('*.safetensors')))
        request = json.loads(Path(os.environ['DQ40_REQUEST']).read_bytes())
        self.assertEqual(request['generation'], GEN)
        self.assertEqual(digest(request['prompt'].encode()), request['prompt_sha256'])

        def encode():
            tokenizer = transformers.AutoTokenizer.from_pretrained(folder, local_files_only=True,
                                                                      trust_remote_code=False)
            return tokenize(tokenizer, request)

        a, size = encode()
        with experiment.sequential_materialization():
            b, candidate_size = encode()
        self.assertEqual((size, candidate_size), (203, 203))
        self.assertEqual(a.keys(), b.keys())
        for key in a:
            self.assertTrue(torch.equal(a[key], b[key]), key)
