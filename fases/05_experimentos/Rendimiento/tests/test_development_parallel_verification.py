"""Contraste de las dos verificaciones con bytes sintéticos sin cargar modelos."""
from hashlib import sha256
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.development_parallel_verification import ordered_snapshot_hash, parallel_dq_verification
from src.tfg_phase0.f5_text_transform import hash_tree_manifest


def read_file(path, size):
    raw = path.read_bytes()
    return {"bytes_read": len(raw), "sha256": sha256(raw).hexdigest()}


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        tree = tempfile.TemporaryDirectory()
        self.addCleanup(tree.cleanup)
        self.root = Path(tree.name)
        for i, name in enumerate(("b.bin", "a.bin", ".cache/ignored", "folder/c.bin", "empty")):
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(bytes([65+i]) * (9-i*2 if i < 4 else 0))

    def test_hash_order_and_cache_exclusion(self):
        old, new = [], []
        self.assertEqual(hash_tree_manifest(self.root, report=old.append),
                         ordered_snapshot_hash(self.root, hash_tree_manifest, read_file, new.append))
        self.assertEqual(old, new)
        self.assertEqual([r["path"] for r in new], ["a.bin", "b.bin", "empty", "folder/c.bin"])

    def test_mutation_or_short_read(self):
        for mode in ("truncated", "replaced"):
            def bad(path, size):
                data = read_file(path, size)
                if mode == "truncated":
                    data["bytes_read"] -= 1
                elif path.name == "b.bin":
                    sibling = path.with_suffix(".new")
                    sibling.write_bytes(path.read_bytes())
                    sibling.replace(path)
                return data
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                ordered_snapshot_hash(self.root, hash_tree_manifest, bad, None)

    def test_tree_must_remain_identical(self):
        def changed(root, **kwargs):
            digest = hash_tree_manifest(root, **kwargs)
            (root / "added.bin").write_bytes(b"added")
            return digest
        with self.assertRaises(ValueError):
            ordered_snapshot_hash(self.root, changed, read_file, None)


class ShardTests(unittest.TestCase):
    def setUp(self):
        self.payload = [b"a" * 17, b"b" * 49, b"cd", b"e" * 29]
        self.hashes = [{"filename": str(i), "size_bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                       for i, raw in enumerate(self.payload)]
        self.entries = {str(i): SimpleNamespace(
            stream=SimpleNamespace(fileno=lambda i=i: i), check=lambda: None, check_lease=lambda: None)
            for i in range(len(self.payload))}
        self.trace = []

    def verify(self):
        def read(fd, view, offset, flags):
            self.assertEqual(flags, 128)
            view[:] = self.payload[fd][offset:offset+len(view)]
        def require(condition, message):
            if not condition:
                raise ValueError(message)
        helper = SimpleNamespace(BLOCK_BYTES=4, RWF_DONTCACHE=128, read_exact=read, require=require)
        with patch.dict("sys.modules", {"scripts.dq_gb10_ats_q1": helper}):
            parallel_dq_verification(self.entries, {"shards": self.hashes},
                                     lambda phase, **meta: self.trace.append((phase, meta)))

    def test_all_shards_and_partial_blocks(self):
        self.verify()
        self.assertEqual([r[1]["shard"] for r in self.trace], ["0", "1", "2", "3"])
        self.assertTrue(all(phase=="shard_verified" and meta["verification_workers"]==4
                            for phase, meta in self.trace))

    def test_bad_digest(self):
        self.hashes[-1]["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            self.verify()
        self.assertEqual(self.trace, [])

    def test_lease_interrupted(self):
        def broken():
            raise ValueError("Broken lease")
        self.entries["1"].check_lease = broken
        with self.assertRaisesRegex(ValueError, "Broken lease"):
            self.verify()
        self.assertEqual(self.trace, [])

    def test_duplicated_filename(self):
        self.hashes[-1]["filename"] = "0"
        with self.assertRaises(ValueError):
            self.verify()


def test_generated_probe_binds_verification_before_cli_entrypoint():
    import ast
    from scripts.development_parallel_verification import render_qwen_probe
    from scripts.personal_8080_case import substitute_once

    source = Path(__file__).resolve().parents[4]/"scripts/run_gb10_ats_probe.py"
    tree = ast.parse(render_qwen_probe(source.read_text(), substitute_once))
    entries = [item.lineno for item in tree.body if isinstance(item, ast.If) and "__name__" in ast.unparse(item.test)]
    assert len(entries) == 1
    helpers = {item.name:item.lineno for item in tree.body if isinstance(item, ast.FunctionDef)}
    assert helpers["ordered_snapshot_hash"] < helpers["parallel_qwen_verification"] < entries[0]
