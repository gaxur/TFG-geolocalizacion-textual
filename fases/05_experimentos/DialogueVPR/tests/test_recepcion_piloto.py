"""Devoluciones por código y denominador fijo del piloto."""
import csv
from hashlib import sha256
from importlib import import_module

import pytest

piloto = import_module("fases.05_experimentos.DialogueVPR.recepcion_piloto")


def escribir(path, filas):
    with path.open("w", newline="", encoding="utf-8") as salida:
        csv_out = csv.DictWriter(salida, fieldnames=filas[0])
        csv_out.writeheader()
        csv_out.writerows(filas)


def test_version_y_alcance_de_las_dos_hojas(tmp_path):
    copias = {}
    for rol, (nombre, juicios, trazas) in piloto.PARTES.items():
        (tmp_path / rol).mkdir()
        filas = []
        for codigo in "AB":
            fila = {"codigo": codigo, **dict.fromkeys((*juicios, *trazas), "")}
            for ext, campo in (("png", "vista_sha256"), ("txt", "literal_sha256")):
                raw = (codigo+ext).encode()
                if rol == "testigo":
                    (tmp_path / rol / f"{codigo}.{ext}").write_bytes(raw)
                fila[campo] = sha256(raw).hexdigest()
            filas.append(fila)
        escribir(tmp_path / rol / nombre, filas)
        for fila in filas:
            fila.update(dict.fromkeys(trazas, "registro"), fecha="2026-12-19")
            fila.update(dict.fromkeys(juicios, "sí"))
        filas[1][juicios[0]] = "indeterminado" if rol == "testigo" else "no"
        copias[rol] = tmp_path / nombre
        escribir(copias[rol], filas[::-1])
    assert piloto.dictamenes(tmp_path)["custodia"]["A"] == "pendiente"
    result = piloto.dictamenes(tmp_path, **copias)
    assert result["testigo"] == {"A": "favorable declarado", "B": "pendiente"}
    assert result["custodia"]["B"] == "objeción"
    (tmp_path / "testigo/A.txt").write_text("otra versión")
    with pytest.raises(ValueError):
        piloto.dictamenes(tmp_path, **copias)


def test_sin_credito_por_seleccion_o_veto(tmp_path):
    ruta = tmp_path / "piloto.csv"
    filas = [dict(plaza=p, ronda=r, region="Centro" if p % 2 else "Retiro", estado="pendiente",
                  origen_publicado="", rechazos="", respaldo="", bloqueo="", propia_legitima="",
                  par_nativo_posterior="") for p in range(1, 13) for r in range(1, 4)]
    for fila in filas[:3]:
        fila.update(estado="admitido", origen_publicado="dq_generated", rechazos=0, respaldo=0,
                    bloqueo=0, propia_legitima=1, par_nativo_posterior=1)
    filas[1].update(origen_publicado="dq_selected", propia_legitima=0)
    filas[3].update(estado="vetado", rechazos=0, respaldo=0, bloqueo=1, propia_legitima=0, par_nativo_posterior=0)
    escribir(ruta, filas)
    balance = piloto.balance(ruta)
    assert (balance["denominador"], balance["pendientes"], balance["piloto"]) == (36, 32, 1)
    assert balance["faltan_con_previas"] == 16 and balance["faltan_sin_previas"] == 18
    filas[3]["par_nativo_posterior"] = 1
    escribir(ruta, filas)
    with pytest.raises(ValueError):
        piloto.balance(ruta)
    filas[3]["par_nativo_posterior"] = 0
    for indice in (1, 3):
        filas[indice]["propia_legitima"] = 1
        escribir(ruta, filas)
        with pytest.raises(ValueError):
            piloto.balance(ruta)
        filas[indice]["propia_legitima"] = 0
    filas[9].update({k: v for k, v in filas[0].items() if k not in ("plaza", "region")})
    escribir(ruta, filas)
    with pytest.raises(ValueError):
        piloto.balance(ruta)
