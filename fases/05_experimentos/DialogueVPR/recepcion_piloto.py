"""Reúne las dos devoluciones de desarrollo y resume el registro de 36 rondas en lectura."""
import argparse
from collections import Counter
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import unicodedata


PARTES = {
    "testigo": ("perspectiva.csv", ("exterior", "coherencia_camara_y_perspectiva", "relato_sostenible"),
                ("fecha", "referencia_testigo")),
    "custodia": ("cotejo.csv", ("independencia", "ausencia_de_pertenencia", "ausencia_de_solapamiento"),
                 ("fecha", "referencia_custodia", "alcance", "referencia_acta")),
}
PENDIENTES = {"pendiente de custodia", "ampliación condicionada", "pendiente"}


def filas(ruta, clave):
    with ruta.open(encoding="utf-8-sig", newline="") as stream:
        tabla = csv.DictReader(stream, strict=True)
        campos = tabla.fieldnames or []
        if len(campos) != len(set(campos)):
            raise ValueError
        datos = {}
        for fila in tabla:
            if None in fila or None in fila.values() or clave(fila) in datos:
                raise ValueError
            datos[clave(fila)] = fila
        return datos


def dictamenes(lote, **copias):
    decisiones = {}
    for rol, (nombre, juicios, trazas) in PARTES.items():
        original = lote / rol / nombre
        base = filas(original, lambda r: r["codigo"])
        recibidas = filas(copias.get(rol) or original, lambda r: r["codigo"])
        if set(base) != {"A", "B"} or base.keys() != recibidas.keys():
            raise ValueError
        decisiones[rol] = {}
        for codigo, fila in recibidas.items():
            fijos = base[codigo]
            if (fila.keys() != fijos.keys() or any(v and fila[k] != v for k, v in fijos.items())):
                raise ValueError
            for ext, campo in (("png", "vista_sha256"), ("txt", "literal_sha256")):
                if sha256((lote / "testigo" / f"{codigo}.{ext}").read_bytes()).hexdigest() != fila[campo]:
                    raise ValueError
            valores = {unicodedata.normalize("NFC", fila[k].strip().casefold()) for k in juicios}
            if valores - {"", "sí", "si", "no", "indeterminado"}:
                raise ValueError
            if fila["fecha"].strip():
                date.fromisoformat(fila["fecha"].strip())
            completo = all(fila[k].strip() for k in trazas)
            estado = "pendiente"
            if "no" in valores:
                estado = "objeción"
            elif completo and valores <= {"sí", "si"}:
                estado = "favorable declarado"
            decisiones[rol][codigo] = estado
    return decisiones


def balance(ruta):
    registros = filas(ruta, lambda r: (int(r["plaza"]), int(r["ronda"])))
    if set(registros) != {(s, q) for s in range(1, 13) for q in range(1, 4)}:
        raise ValueError
    completos, regiones, total = set(), Counter(), Counter()
    for plaza in range(1, 13):
        zona = registros[plaza, 1]["region"]
        regiones[zona] += 1
        validos = 0
        for ronda in range(1, 4):
            fila = registros[plaza, ronda]
            estado = fila["estado"]
            if fila["region"] != zona:
                raise ValueError
            campos = ("respaldo", "bloqueo", "propia_legitima", "par_nativo_posterior")
            origen = fila["origen_publicado"]
            if estado in PENDIENTES:
                if origen or fila["rechazos"] or any(fila[k] for k in campos):
                    raise ValueError
                total["pendientes"] += 1
                continue
            if estado not in {"admitido", "vetado", "cancelado"} or any(fila[k] not in {"0", "1"} for k in campos):
                raise ValueError
            respaldo, bloqueo, propia, par = (int(fila[k]) for k in campos)
            rechazos = int(fila["rechazos"])
            if (rechazos < 0 or (propia and (origen != "dq_generated" or respaldo or bloqueo or estado != "admitido"))
                    or (par and estado != "admitido")
                    or (estado == "admitido" and (bloqueo or not origen or validos != ronda-1))):
                raise ValueError
            validos += int(estado == "admitido" and par)
            total["pares_piloto"] += par if plaza <= 3 else 0
            total["propias" if plaza != 1 else "propias_previas"] += propia
            total["seleccionadas"] += int(origen == "dq_selected")
            total["respaldos"] += respaldo
            total["bloqueos"] += bloqueo
            total["rechazos"] += rechazos
        if validos == 3:
            completos.add(plaza)
    if regiones != {"Centro": 6, "Retiro": 6}:
        raise ValueError
    piloto = len(completos & {1, 2, 3})
    if piloto != 3 and any(f["estado"] not in PENDIENTES for (s, _), f in registros.items() if s > 3):
        raise ValueError
    faltan = max(0, 18 - total["propias"])
    return dict(total, denominador=36, piloto=piloto, completos=len(completos),
                faltan_con_previas=max(0, faltan-total["propias_previas"]), faltan_sin_previas=faltan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lote", type=Path, required=True)
    parser.add_argument("--rondas", type=Path, required=True)
    for rol in PARTES:
        parser.add_argument("--" + rol, type=Path)
    args = parser.parse_args()
    try:
        juicios = dictamenes(args.lote, testigo=args.testigo, custodia=args.custodia)
        print(json.dumps(dict(devoluciones=juicios, rondas=balance(args.rondas),
                              acredita_independencia=False, autoriza_ampliacion=False), ensure_ascii=False))
    except (OSError, KeyError, TypeError, ValueError, csv.Error):
        parser.exit(2, "Revisar el lote original, las dos hojas y las 36 rondas en custodia.\n")


if __name__ == "__main__":
    main()
