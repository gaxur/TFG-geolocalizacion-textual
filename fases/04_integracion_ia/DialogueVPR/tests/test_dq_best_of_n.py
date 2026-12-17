"""Pruebas del estado por fila sin importar modelos ni reservar dispositivos."""
from importlib import import_module
from types import SimpleNamespace
import unittest

import numpy as np

dq_best_of_n = import_module("fases.04_integracion_ia.DialogueVPR.scripts.dq_best_of_n")
_Branches = dq_best_of_n._Branches
_Prefix = dq_best_of_n._Prefix
_identical_chunk = dq_best_of_n._identical_chunk


class Tensor(np.ndarray):
    device = "fixture"

    def size(self, dim):
        return self.shape[dim]

    def chunk(self, n, dim):
        return np.split(self, n, axis=dim)

    def stride(self, dim):
        return self.strides[dim]

    def repeat_interleave(self, n, dim):
        return self.repeat(n, axis=dim)


def tensor(value, **_):
    return np.asarray(value).view(Tensor)


fixture = SimpleNamespace(is_tensor=lambda x: isinstance(x, Tensor), tensor=tensor, equal=np.array_equal)


class Cache:
    def __init__(self):
        self.layers = []

    def get_seq_length(self):
        return self.layers[0].keys.shape[-2] if self.layers else 0

    def batch_repeat_interleave(self, n):
        for layer in self.layers:
            layer.keys = layer.keys.repeat(n, axis=0)
            layer.values = layer.values.repeat(n, axis=0)


class PrefixTests(unittest.TestCase):
    def setUp(self):
        self.prefix = _Prefix(fixture, 2, True)
        self.data = dict(input_ids=tensor([[1, 2], [1, 2]]),
                         image_grid_thw=tensor([[1, 2, 2], [1, 2, 2]]),
                         pixel_values=tensor([[3], [4], [3], [4]]),
                         position_ids=tensor(np.ones((4, 2, 2))),
                         attention_mask=tensor([[1, 1], [1, 1]]),
                         past_key_values=Cache())

    def test_share_only_identical_inputs(self):
        for key in self.data:
            if key == "past_key_values":
                continue
            with self.subTest(key=key):
                modified = self.data[key].copy()
                modified.flat[-1] += 1
                with self.assertRaises(ValueError):
                    _Prefix(fixture, 2, True).before(None, (), {**self.data, key: modified})

    def test_bad_expansion(self):
        with self.assertRaises(ValueError):
            _identical_chunk(fixture, tensor([1, 1, 1]), 2, 0)
        with self.assertRaises(ValueError):
            self.prefix.before(None, (), {**self.data, "unknown": tensor([1, 1])})

    def test_prefix_is_shared_once_then_kv_is_independent(self):
        _, reduced = self.prefix.before(None, (), self.data)
        self.assertEqual(reduced["position_ids"].shape, (4, 1, 2))
        self.assertEqual(reduced["pixel_values"].shape, (2, 1))
        self.assertEqual(self.data["pixel_values"].shape, (4, 1))
        cache = reduced["past_key_values"]
        layer = SimpleNamespace(keys=tensor(np.ones((1, 4, 2, 8))), values=tensor(np.ones((1, 4, 2, 8))))
        cache.layers.append(layer)
        output = SimpleNamespace(past_key_values=cache, logits=tensor([[0.5, 0.1]]))
        self.prefix.after(None, (), output)
        self.assertEqual(output.logits.shape[0], 2)
        layer.keys[0].fill(0)
        self.assertTrue(layer.keys[1].all())
        self.prefix.before(None, (), dict(input_ids=tensor([[9], [7]]), past_key_values=cache))
        self.assertEqual(self.prefix.stats["decode_steps"], 1)
        with self.assertRaises(ValueError):
            self.prefix.before(None, (), self.data)

    def test_observation_preserves_input(self):
        _, rows = _Prefix(fixture, 2, False).before(None, (), self.data)
        self.assertEqual(rows["input_ids"].shape, (2, 2))


class Mask:
    def __init__(self):
        self.tokens = []

    def observe(self, token):
        self.tokens.append(token)

    def __call__(self, ids, scores):
        if self.tokens:
            scores[0, self.tokens[-1]] = -1
        return scores


class Stop:
    prompt_tokens = 1

    def __call__(self, ids, scores):
        return tensor([ids[0, -1] == 3])


class BranchTests(unittest.TestCase):
    def test_padding_and_mask_independence(self):
        masks = [Mask(), Mask()]
        branch = _Branches(fixture, masks, [Stop(), Stop()], SimpleNamespace(put=lambda value: None), {5})
        branch.put(tensor([[1]]))
        branch.put(tensor([3, 2]))
        ids = tensor([[1, 3], [1, 2]])
        self.assertEqual(branch.stop(ids, None).tolist(), [True, False])
        scores = branch.logits(ids, tensor(np.zeros((2, 6))))
        self.assertEqual(scores[1, 2], -1)
        self.assertEqual(scores[0, 3], 0)
        branch.put(tensor([5, 5]))
        self.assertTrue(branch.stop(tensor([[1, 3, 5], [1, 2, 5]]), None).all())
        self.assertEqual(branch.ends, [1, 2])
        self.assertEqual(masks[0].tokens, [3])
        self.assertEqual(masks[1].tokens, [2, 5])
