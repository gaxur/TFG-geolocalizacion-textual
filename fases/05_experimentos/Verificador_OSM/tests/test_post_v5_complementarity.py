import json
from importlib import import_module
import tempfile
import unittest
from pathlib import Path

audit = import_module("fases.05_experimentos.Verificador_OSM.Analisis.build_post_v5_complementarity_audit")
ROOT = Path(__file__).resolve().parents[4]
AUDIT = ROOT / "results/generated/post-v5-complementarity-audit"


class PostV5ComplementarityTests(unittest.TestCase):
    def test_generated_contracts(self):
        if not AUDIT.exists():
            self.skipTest("auditoría no materializada")
        cases = (
            ("complementarity-audit.json", audit.validate_complementarity_audit),
            ("aligned-ablation-plan.json", audit.validate_ablation_plan),
            ("independent-transfer-protocol.json", audit.validate_independent_protocol),
            ("alternative-matrix.json", audit.validate_alternative_matrix),
        )
        for name, validator in cases:
            with self.subTest(name=name):
                validator(json.loads((AUDIT / name).read_text()))

    def test_manifest_keeps_experiments_blocked_and_heldout_closed(self):
        if not (AUDIT / "manifest.json").exists():
            self.skipTest("auditoría no materializada")
        document = json.loads((AUDIT / "manifest.json").read_text())
        self.assertEqual(document["status"], "completed_audit_experiments_blocked")
        self.assertFalse(document["execution"]["gpu_used"])
        self.assertFalse(document["execution"]["network_used"])
        self.assertFalse(document["execution"]["heldout_opened"])
        self.assertEqual(document["decision"]["confirmed_eligible_local_observations"], 0)
        self.assertFalse(document["decision"]["currently_executable"])

    def test_explicit_sources_without_local_data(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            sources = [dest / name for name in ("f3.json", "f4.json", "v5.json")]
            for index, file in enumerate(sources):
                file.write_text(json.dumps({"fixture": index}))
            self.assertEqual(audit.generate(dest, *sources), 0)
            for name, validator in (
                ("complementarity-audit.json", audit.validate_complementarity_audit),
                ("aligned-ablation-plan.json", audit.validate_ablation_plan),
                ("independent-transfer-protocol.json", audit.validate_independent_protocol),
                ("alternative-matrix.json", audit.validate_alternative_matrix),
            ):
                validator(json.loads((dest / name).read_bytes()))
            manifest = json.loads((dest / "manifest.json").read_bytes())
            self.assertEqual(manifest["status"], "completed_audit_experiments_blocked")
            self.assertFalse(manifest["decision"]["currently_executable"])
            self.assertFalse(manifest["execution"]["heldout_opened"])


if __name__ == "__main__":
    unittest.main()
