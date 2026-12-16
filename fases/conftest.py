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
