"""Pruebas con un árbol local aislado y sin dependencias de PGX."""

from importlib import import_module
import json
import os
from pathlib import Path

import pytest

tool = import_module("fases.06_analisis_documentacion.Reproducibilidad.inventariar_runtime")


def test_solo_metadatos_sin_rutas_ni_doble_asignacion(tmp_path, monkeypatch):
    folder = tmp_path / ".runtime"
    folder.mkdir()
    outside = tmp_path / "fuera"
    outside.mkdir()
    (outside / "no_inventariar").write_text("privado")
    link = folder / "acceso"
    link.symlink_to(outside, target_is_directory=True)
    file = folder / "privado.osm"
    file.write_text("contenido")
    os.link(file, folder / "otro_privado.osm")
    os.mkfifo(folder / "fifo")
    (folder / "mapa.pbf").touch()
    (folder / "fuente.py").touch()
    (folder / "informe.md").touch()

    def forbid(*args, **kwargs):
        raise AssertionError("El inventario no debe abrir archivos")

    monkeypatch.setattr(Path, "open", forbid)
    result = tool.inventory(folder)
    assert result == tool.inventory(folder)
    assert result["entries"] == 7
    assert result["errors"] == {}
    assert result["classes"][tool.OPERATIONS]["n"] == 4
    assert result["classes"]["cartografía"]["n"] == 1
    assert result["size"] == file.stat().st_size * 2 + link.lstat().st_size
    assert result["allocated"] == (file.stat().st_blocks + link.lstat().st_blocks) * 512
    assert "privado" not in json.dumps(result)


def test_se_detiene_ante_stagelease_incluso_si_el_enlace_esta_roto(tmp_path):
    folder = tmp_path / ".runtime"
    (folder / "stagelease").mkdir(parents=True)
    (folder / "stagelease/owner.json").symlink_to("ausente")
    with pytest.raises(RuntimeError, match="StageLease"):
        tool.inventory(folder)


def test_no_sigue_el_directorio_raiz_ni_el_indice(tmp_path):
    folder = tmp_path / ".runtime"
    (folder / tool.INDEX.parent).mkdir(parents=True)
    link = tmp_path / "alternativa"
    link.symlink_to(folder, target_is_directory=True)
    with pytest.raises(ValueError, match="directorio"):
        tool.inventory(link)
    index = folder / tool.INDEX
    index.symlink_to("inexistente")
    with pytest.raises(ValueError, match="índice"):
        tool.inventory(folder, compare=True)


def test_comprueba_huella_antes_de_descomprimir(tmp_path):
    folder = tmp_path / ".runtime"
    index = folder / tool.INDEX
    index.parent.mkdir(parents=True)
    index.write_bytes(b"contenido sin verificar")
    with pytest.raises(ValueError, match="Huella"):
        tool.inventory(folder, compare=True)
