"""Comprobaciones del entorno original de los expedientes DQ-DEV de H26 y H27."""
import subprocess

import pytest


@pytest.fixture
def verificar_atlas_historico():
    """Comprueba el estado en cada llamada. No inicia ni detiene servicios."""
    def verificar():
        ids = ["f8d9f5e13bd5", "01465c8a4c70", "c924cd13ecd6"]
        result = subprocess.run(
            ["docker", "inspect", "-f", "{{.State.Status}}", *ids],
            capture_output=True, text=True, check=True,
        )
        assert result.stdout.split() == ["exited"] * len(ids)
        result = subprocess.run(
            ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True,
        )
        assert not result.stdout.strip()

    return verificar
