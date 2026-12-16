"""Cuadrícula sintética compartida de 253 celdas, sin referencias de usuarios."""
from pathlib import Path

from src.tfg_phase0.crs import epsg25830_to_wgs84
from src.tfg_phase0.f3_inputs import CandidateInput, CatalogInput


def catalog():
    candidates = []
    for index in range(253):
        x, y = 440000 + index * 50, 4475000
        lat, lon = epsg25830_to_wgs84(x, y)
        candidates.append(CandidateInput(f"c{index:03d}", lat, lon, x, y, 0, index, ()))
    return CatalogInput(
        Path("fixture"), 0, "a" * 64, "fixture", "madrid_pilot", "v", 50, 50,
        "EPSG:4326", "EPSG:25830", "g",
        {"south": 39, "north": 42, "west": -5, "east": -1}, {}, tuple(candidates),
    )
