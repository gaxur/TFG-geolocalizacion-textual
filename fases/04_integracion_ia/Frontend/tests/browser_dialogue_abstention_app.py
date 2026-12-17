"""Aplicación de prueba para Chromium, con cartografía local y tres decisiones simuladas."""
from importlib import import_module
from dataclasses import replace
from pathlib import Path
from tempfile import mkdtemp

from backend.atlas_api.main import create_app
from backend.atlas_api.settings import Settings
_fixture_dialogue_abstention = import_module("fases.04_integracion_ia.DialogueVPR.tests.test_dialogue_abstention")
DecisionWorkers = _fixture_dialogue_abstention.DecisionWorkers


class BrowserDecisions(DecisionWorkers):
    def run(self, operation, payload, cancelled):
        if operation["stage"] == "question":
            case = payload["original"].split(".", 1)[0]
            self.abstain_at = {"Caso simulado E0": 0, "Caso simulado E1": 1, "Caso simulado E2": 2}[case]
        return super().run(operation, payload, cancelled)


def application():
    settings = replace(Settings.from_env(), dialogue_root=Path(mkdtemp(prefix="atlas-abstention-browser-")),
                       dialogue_automatic_abstention=True)
    return create_app(settings=settings, dialogue_workers=BrowserDecisions(settings.region_bbox(), 0))
