"""Insumos de desarrollo compartidos entre las fases de evaluación y análisis."""

from pathlib import Path

import pytest


@pytest.fixture
def calendario_tres_variantes():
    """Calendario congelado. Nunca generar una sustitución al ejecutar una prueba."""
    root = Path(__file__).resolve().parents[1]
    folder = root / "results/generated/dialogue-vpr-three-variants-three-lengths-operational-v1"
    path = folder / "TASK_SCHEDULE.json"
    if path.is_symlink() or path.parent.resolve() != folder:
        raise ValueError("El calendario debe ser local")
    if not path.exists():
        pytest.skip("Falta el calendario histórico de tres variantes")
    return path


@pytest.fixture(scope="session")
def archivo_dq():
    """Abrir solo el lote histórico que solicita la comprobación."""
    import os
    from tempfile import gettempdir

    configured = os.environ.get("TFG_DQ_ARCHIVE")
    root = Path(configured) if configured else Path(gettempdir()) / "opencode"

    def folder(name):
        target = root / name
        if not configured and not os.path.lexists(target):
            pytest.skip(f"Falta el lote histórico de desarrollo {name}")
        if not target.is_dir() or target.is_symlink():
            pytest.fail(f"Directorio histórico de desarrollo incorrecto para {name}")
        return target

    return folder


@pytest.fixture(scope="session")
def salida_visual_dq(archivo_dq):
    """Metadatos y ruta del trabajador del mismo piloto histórico."""
    import json

    def load(version):
        pilot = archivo_dq(f"dq-dev{version}-h26-visual-pilot-v1")
        worker = archivo_dq(f"dq-dev{version}-h26-visual-run-v1") / "worker"
        aliases = json.loads((pilot / "aliases.json").read_text(encoding="utf-8"))
        schema = json.loads((pilot / "decision-schema.json").read_text(encoding="utf-8"))
        return worker, aliases, schema

    return load
