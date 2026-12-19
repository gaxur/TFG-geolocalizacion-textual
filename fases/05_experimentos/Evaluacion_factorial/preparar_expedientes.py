"""Custodia de las 50 plazas. Trabaja fuera del ejecutor y no concede autorizaciones."""
import argparse
from collections import Counter
import csv
from decimal import InvalidOperation
from hashlib import sha256
from importlib import import_module
from itertools import combinations
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.factorial_observer import ObservationArchive, read_observer_json
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion, MAX_DISTANCE, photo_fingerprints

visual = import_module("fases.05_experimentos.Evaluacion_factorial.independencia_visual")
geo = import_module("fases.05_experimentos.Calibraciones.validar_separacion")
matrix = import_module("fases.05_experimentos.Evaluacion_factorial.prepare_factorial_matrix")
MARCO = "b2c9487e4ae840d33b4dd7130a44ee461606560f6026af52f052910cd0a3b838"
CAMPOS = ("plaza", "region", "banda", "id_opaco", "dificultad", "orden_marco", "acta_procedencia",
          "acta_exterior_y_camara", "acta_independencia", "revision_titular", "motivo_sustitucion")


def plazas(marco):
    cuerpo = {k: v for k, v in marco.items() if k != "sha256"}
    if (marco["sha256"] != MARCO or sha256(canonical_bytes(cuerpo)).hexdigest() != MARCO
            or marco["seed"] != 20261129 or marco["minimum_distance_m"] != 100):
        raise ValueError("Marco distinto del orden conservado")
    return [dict(plaza=p["planned_query_id"], region=zona, banda=p["description_length"])
            for zona in matrix.FACTORIAL_REGIONS for p in marco["regions"][zona]["planned_slots"]]


def hoja(marco, entrada):
    tabla = csv.DictReader(entrada, strict=True)
    if tabla.fieldnames != list(CAMPOS):
        raise ValueError("Columnas de custodia incompatibles")
    filas, usados = [], set()
    for sitio, fila in zip(plazas(marco), tabla, strict=True):
        zona = sitio["region"]
        if (None in fila or None in fila.values() or any(not fila[k].strip() for k in CAMPOS[:-1])
                or any(fila[k] != valor for k, valor in sitio.items())
                or fila["id_opaco"] == sitio["plaza"] or fila["revision_titular"].strip().casefold() != "sí"):
            raise ValueError("Revisar el vínculo de la plaza con el expediente")
        if fila["orden_marco"].strip().casefold() == "personal":
            if not fila["motivo_sustitucion"].strip():
                raise ValueError("Falta la procedencia de la elección personal")
            filas.append(fila)
            continue
        orden = int(fila["orden_marco"])
        if (not 1 <= orden <= len(marco["regions"][zona]["spacing_preview"]) or (zona, orden) in usados
                or (orden > 25 and not fila["motivo_sustitucion"].strip())):
            raise ValueError("Revisar reservas y sustituciones en custodia")
        usados.add((zona, orden))
        filas.append(fila)
    return filas


def cotejar(filas, archivo, referencias, exclusiones, regiones, *, posiciones=matrix.clip_positions):
    """Los originales quedan en custodia. La proyección se forma por lista explícita de campos."""
    if (not archivo.production or len(archivo.documents) != 50
            or {fila["id_opaco"] for fila in filas} != set(archivo.documents)):
        raise ValueError("Los expedientes no cubren la hoja completa")
    puntos, fotos, vistas, cohorte = [], set(), [], []
    cobertura = Counter()
    sin_huella = 0
    for fila in filas:
        clave = fila["id_opaco"]
        doc = archivo.documents[clave]
        ref = doc["observer_reference"]
        x, y = wgs84_to_epsg25830(ref["latitude"], ref["longitude"])
        punto = geo.posicion(dict(zip(geo.CAMPOS, ("EPSG:25830", str(x), str(y), str(ref["accuracy_m"])))))
        puntos.append(punto)
        cobertura[geo.situar(punto, regiones[fila["region"].capitalize()])] += 1
        huellas = set()
        for item in doc["evidence"]:
            if item["kind"] == "field_record":
                continue
            sello = item["sha256"]
            if sello in fotos or sello not in exclusiones.hashes:
                raise ValueError("Revisar la identidad de las fotografías y la exclusión global")
            fotos.add(sello)
            raw = archivo._asset(item["path"], sello, archivo.config["max_image_bytes"])
            marcas = {int(h, 16) for h in photo_fingerprints(raw)}
            if not marcas.issubset(exclusiones.fingerprints):
                raise ValueError("Faltan huellas perceptuales en la exclusión")
            sin_huella += not marcas
            huellas.update(marcas)
        vistas.append(huellas)
        cohorte.append(dict(location_id=clave, region=fila["region"], description_length=fila["banda"],
                            description=doc["description"]))
    resumen = matrix.check_cohort(cohorte, positions=posiciones)
    pares = Counter(geo.comparar(a, b) for a, b in combinations(puntos, 2))
    cruce = geo.cruce(puntos, referencias, plazas=50)
    alertas = sum(any((a ^ b).bit_count() <= MAX_DISTANCE for a in una for b in otra)
                  for una, otra in combinations(vistas, 2))
    compatible = (pares["separados"] == 1225 and cruce["separados"] == 50 * cruce["referencias"]
                  and not cobertura["exteriores"])
    resumen.update(pares_internos=dict(pares), cruce_reservado=cruce, cobertura=dict(cobertura),
                   fotos=len(fotos), sin_huella_perceptual=sin_huella, pares_visuales_a_revisar=alertas,
                   compatibilidad_geometrica=compatible, acredita_independencia=False)
    return resumen, cohorte


def control_visual(filas, archivo, politica, galeria, sello, marco, regiones):
    """Última criba en custodia, sobre la galería cerrada y las cámaras reales."""
    recogida = import_module("fases.05_experimentos.Evaluacion_factorial.recogida_titular")
    zonas = {}
    for zona, region in marco["regions"].items():
        pin = region["snapshot_sha256"]
        zonas[zona] = dict(ventana=recogida.ambito(zona, pin), limites=regiones[zona.capitalize()],
                           contorno=recogida.cartografia(zona, pin)[0] if zona == "retiro" else [])
    vistos, series = set(), set()
    pendientes = {}
    for fila in filas:
        doc = archivo.documents[fila["id_opaco"]]
        ref = doc["observer_reference"]
        lat, lon, radio = ref["latitude"], ref["longitude"], ref["accuracy_m"]
        alertas = set(recogida.alertas_posicion(lat, lon, radio, zonas[fila["region"]]))
        if alertas.intersection({"fuera_del_ambito", "fuera_o_borde_del_parque"}):
            raise ValueError("Cámara fuera del ámbito exterior")
        identificadores, secuencias = set(), set()
        for item in doc["evidence"]:
            if item["kind"] == "field_record":
                continue
            ids, grupos, incidencias = visual.procedencia(item["source"])
            if (incidencias or not all(("mapillary", i) in politica.asset_ids for i in ids)
                    or not all(("mapillary", i) in politica.sequence_ids for i in grupos)
                    or ids & vistos or grupos & series):
                raise ValueError("Procedencia, serie o exclusión de referencia inválida")
            identificadores.update(ids)
            secuencias.update(grupos)
            raw = archivo._asset(item["path"], item["sha256"], archivo.config["max_image_bytes"])
            vista = visual.vista(raw, ids, grupos, wgs84_to_epsg25830(lat, lon))
            cruces = visual.revisar_galeria(vista, galeria, radio)
            if cruces - {"revisar_perspectiva"}:
                raise ValueError("Conflicto visual con la galería")
            alertas.update(cruces)
        vistos.update(identificadores)
        series.update(secuencias)
        if alertas:
            # Una alerta de borde o proximidad no decide la admisión. Vincular
            # la revisión específica a la cámara, la galería y las vistas cotejadas.
            clave = sha256(canonical_bytes([doc, sello, sorted(alertas)])).hexdigest()
            acta, _, vinculo = fila["acta_independencia"].strip().rpartition("#")
            if not acta.strip() or vinculo != clave:
                pendientes[fila["plaza"]] = dict(motivos=sorted(alertas), vinculo=clave)
    return pendientes


def main():
    os.umask(0o077)
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--marco", required=True, type=Path)
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("--plantilla", type=Path)
    modo.add_argument("--hoja", type=Path)
    parser.add_argument("--originales", type=Path)
    parser.add_argument("--referencias", type=Path)
    parser.add_argument("--exclusiones", type=Path)
    parser.add_argument("--sello-exclusiones")
    parser.add_argument("--cohorte", type=Path, help="Destino nuevo solo después de admitir las 50 plazas")
    parser.add_argument("--galeria", type=Path)
    parser.add_argument("--sello-galeria")
    parser.add_argument("--objetos", type=Path)
    args = parser.parse_args()
    fuentes = (args.galeria, args.objetos, args.sello_galeria)
    if (args.cohorte or any(fuentes)) and not all(fuentes):
        parser.error("Para exportar se requiere la galería de campaña, su huella y los objetos")
    privados = (args.originales, args.referencias, args.exclusiones, args.sello_exclusiones)
    if args.plantilla and (any(privados) or any(fuentes) or args.cohorte):
        parser.error("La plantilla no requiere originales ni genera consultas")
    if args.hoja and not all(privados):
        parser.error("Se requieren originales, referencias, exclusiones y su sello")
    marco = read_observer_json(args.marco.read_bytes())
    if args.plantilla:
        filas = plazas(marco)
        with args.plantilla.open("x", encoding="utf-8", newline="") as destino:
            csv_out = csv.DictWriter(destino, fieldnames=CAMPOS)
            csv_out.writeheader()
            csv_out.writerows(filas)
        print(json.dumps(dict(plazas=len(filas), expedientes_admitidos=0, consultas_generadas=0)))
        return
    with args.hoja.open(encoding="utf-8-sig", newline="") as entrada:
        filas = hoja(marco, entrada)
    config = read_observer_json((args.originales / "config.json").read_bytes())
    archivo = ObservationArchive(args.originales, config, generate=None)
    politica = PhotoExclusion.load(args.exclusiones, args.sello_exclusiones)
    regiones = geo.cobertura_madrid()
    with args.referencias.open(encoding="utf-8-sig", newline="") as ref:
        resumen, cohorte = cotejar(filas, archivo, ref, politica, regiones)
    if all(fuentes):
        galeria = visual.galeria(*fuentes, exclusion=politica.seal)
        resumen["revisiones_pendientes"] = control_visual(
            filas, archivo, politica, galeria, args.sello_galeria, marco, regiones)
        resumen["vistas_galeria"] = len(galeria)
    print(json.dumps(resumen, sort_keys=True))
    if (not resumen["compatibilidad_geometrica"] or resumen["pares_visuales_a_revisar"]
            or resumen["sin_huella_perceptual"] or resumen.get("revisiones_pendientes")):
        sys.exit(2)
    if args.cohorte:
        with args.cohorte.open("xb") as salida:
            salida.write(canonical_bytes(cohorte) + b"\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, InvalidOperation, ValueError, TypeError, KeyError, csv.Error, AttributeError, OverflowError):
        sys.exit("Comprobar el marco, la hoja, el archivo y las exclusiones en custodia.")
