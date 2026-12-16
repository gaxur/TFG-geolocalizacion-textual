"""Verificar el mismo formato PBF que consume la cartografía local."""

from contextlib import redirect_stdout
from hashlib import sha256
from importlib.util import find_spec
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.verify_f4_osm_pbf import main


@unittest.skipUnless(find_spec("osmium"), "requiere requirements-cartography.txt")
class VerifyF4OsmPbfTests(unittest.TestCase):
    def verify(self, ids, **changes):
        import osmium

        with tempfile.TemporaryDirectory() as directory:
            pbf = Path(directory) / "source.osm.pbf"
            timestamp = "2026-10-14T20:21:12Z"
            header = osmium.io.Header()
            header.add_box(osmium.osm.Box(-4.0, 39.0, -3.0, 41.0))
            header.set("osmosis_replication_timestamp", timestamp)
            with osmium.SimpleWriter(str(pbf), header=header) as writer:
                for node_id in ids:
                    writer.add_node(osmium.osm.mutable.Node(id=node_id, location=(-3.5, 40.0)))
            digest = sha256(pbf.read_bytes()).hexdigest()
            metadata = {
                "bbox": {"west": -4.0, "south": 39.0, "east": -3.0, "north": 41.0},
                "data_timestamp_utc": timestamp,
                "raw_size_bytes": pbf.stat().st_size,
                "raw_sha256": digest,
                "source_id": "test-sha256-" + digest,
                "license": "ODbL-1.0",
                "raw_format": "osmpbf",
            }
            provenance = pbf.with_name("provenance.json")
            provenance.write_text(json.dumps({**metadata, **changes}), encoding="utf-8")
            output = StringIO()
            args = ["verify_f4_osm_pbf.py", "--pbf", str(pbf), "--provenance", str(provenance)]
            with patch("sys.argv", args), redirect_stdout(output):
                self.assertEqual(main(), 0)
            return json.loads(output.getvalue())

    def test_accepts_matching_ordered_pbf_metadata(self):
        actual = self.verify([1, 2])
        self.assertEqual(actual["objects"], {"node": 2, "way": 0, "relation": 0})
        self.assertTrue(actual["objects_ordered_by_type"])

    def test_rejects_unordered_pbf(self):
        with self.assertRaisesRegex(ValueError, "violaciones de orden"):
            self.verify([2, 1])

    def test_rejects_other_snapshot(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.verify([1], raw_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "timestamp"):
            self.verify([1], data_timestamp_utc="2026-10-13T20:21:12Z")
