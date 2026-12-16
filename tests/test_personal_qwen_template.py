"""Un cambio de perfil no puede sustituir la plantilla de una sesión anterior."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import personal_8080_case as cases


class PersonalQwenTemplateTests(unittest.TestCase):
    def test_pins_both_controllers_across_a_profile_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = (Path(tmp) / s for s in ("anterior", "sucesor"))
            for root in (old, new):
                for name in cases.CONTROLLERS:
                    (root / name).mkdir(parents=True)
                    (root / name / "SHA256SUMS").write_text(root.name)
            with patch.object(cases, "TEMPLATE", old), patch.object(cases, "PROPOSITION_TEMPLATE", new):
                self.assertEqual(cases.template_for({}), old)
                first = {"qwen_template": cases.template_receipt(old)}
                second = {"qwen_template": cases.template_receipt(new)}
                self.assertEqual(cases.template_for(first), old)
                self.assertEqual(cases.template_for(second), new)
                (new / cases.CONTROLLERS[1] / "SHA256SUMS").write_text("otra rama")
                with self.assertRaises(ValueError):
                    cases.template_for(second)
                self.assertEqual(cases.template_for(first), old)
