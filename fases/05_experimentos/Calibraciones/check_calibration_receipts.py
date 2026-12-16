"""Diagnóstico en custodia de las 21 filas de calibración. No admite expedientes.

Entrada sin coordenadas, testimonios, imágenes ni identificadores personales.
Las huellas referencian las lecturas y los controles en poder del custodio.
"""
from argparse import ArgumentParser
from decimal import Decimal, InvalidOperation, localcontext
from hashlib import sha256
import json
from pathlib import Path
import re

VERSION = "calibration-receipts-diagnostic/v1"
GROUPS = (
    ("Plaza de España", range(1, 5)), ("Puerta Cerrada", range(5, 10)),
    ("Plaza de la Paja", range(10, 13)), ("Estanque Grande", range(13, 16)),
    ("Don Enrique II", range(16, 19)), ("Palacio de Cristal", range(19, 22)),
)
RESERVED = {3, 4, 8, 9, 12, 15, 18, 21}
# El borde de la jardinera (3) y la cúpula (4) no entran en el ajuste de M2.
MAXIMUM = {2: ("rms_px", "20"), 4: ("residuo_px", "60"), 8: ("residuo_remate_px", "200"),
           15: ("residuo_angular_grados", "1.50")}
MEASUREMENTS = {n: [label] for n, (label, _) in MAXIMUM.items()}
MEASUREMENTS[13] = ["distancia_marco_m", "incertidumbre_distancia_m"]
MEASUREMENTS[16] = ["distancia_plaza24_m", "radio_plaza24_m"]
RECEIPTS = ("pose", "procedencia_y_licencia", "correspondencia_temporal", "separacion",
            "exclusion_fotografica", "revision_de_custodia")


def template():
    return {"version": VERSION, "expedientes": [
        {"lugar": name, "incertidumbre_horizontal_m": None,
         "actas": {name: None for name in RECEIPTS},
         "filas": [{"fila": n, "control_reservado": n in RESERVED, "lectura_sha256": None,
                    "cotejo_sha256": None, "correspondencia_confirmada": None,
                    "usada_en_ajuste": None, **{k: None for k in MEASUREMENTS.get(n, ())}} for n in numbers]}
        for name, numbers in GROUPS]}


def number(value):
    if type(value) not in (int, float, str, Decimal):
        raise ValueError("Valor numérico no admisible")
    try:
        n = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError("Valor numérico inválido") from error
    if not n.is_finite() or n < 0:
        raise ValueError("Se requiere una magnitud finita no negativa")
    if len(n.as_tuple().digits) > 48 or abs(n.as_tuple().exponent) > 48:
        raise ValueError("Convertir la lectura a las unidades de la plantilla")
    return n


def distance_bounds(distance, *radii):
    with localcontext() as ctx:
        # Preserva incluso la última cifra cuando un intervalo roza un umbral.
        ctx.prec = 160
        delta = sum(map(number, radii))
        d = number(distance)
        return max(Decimal(0), d - delta), d + delta


def separation(distance, first, second):
    low, high = distance_bounds(distance, first, second)
    return "separado" if low >= 100 else "conflicto" if high < 100 else "indeterminado"


def check_keys(value, expected):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError("Faltan campos o hay datos ajenos a la hoja de diagnóstico")


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def audit(data):
    reference = template()
    check_keys(data, reference)
    if data["version"] != VERSION or not isinstance(data["expedientes"], list):
        raise ValueError("Formato de hoja no reconocido")
    dossiers, counts = [], {"sin_lectura": 0, "sin_cotejo": 0, "fuera_de_tolerancia": 0}
    uses = {}
    for actual, expected in zip(data["expedientes"], reference["expedientes"], strict=True):
        check_keys(actual, expected)
        if actual["lugar"] != expected["lugar"] or not isinstance(actual["filas"], list):
            raise ValueError("Identidad u orden de calibración incorrecto")
        check_keys(actual["actas"], expected["actas"])
        issues = [f"acta_pendiente.{key}" for key, value in actual["actas"].items() if not valid_hash(value)]
        radius = actual["incertidumbre_horizontal_m"]
        if radius is None:
            issues.append("incertidumbre_no_documentada")
        elif number(radius) > 25:
            issues.append("incertidumbre_superior_25m")
        row_issues = {}
        adjustment, reserved = set(), set()
        for row, pattern in zip(actual["filas"], expected["filas"], strict=True):
            check_keys(row, pattern)
            n = row["fila"]
            if type(n) is not int or n != pattern["fila"] or row["control_reservado"] is not pattern["control_reservado"]:
                raise ValueError("Numeración o función del control modificada")
            problems = []
            for field, failure in (("lectura_sha256", "sin_lectura"), ("cotejo_sha256", "sin_cotejo")):
                if not valid_hash(row[field]):
                    problems.append(failure)
                    counts[failure] += 1
                else:
                    # La identidad se coteja entre todas las fichas. Un acta
                    # de cotejo sí puede cubrir varias filas de la misma sesión.
                    uses.setdefault(row[field], []).append(
                        (len(dossiers), n, field, row["usada_en_ajuste"] is True))
            if valid_hash(row["lectura_sha256"]) and row["lectura_sha256"] == row["cotejo_sha256"]:
                problems.append("lectura_y_cotejo_identicos")
            if row["correspondencia_confirmada"] is not True:
                problems.append("correspondencia_pendiente")
            if type(row["usada_en_ajuste"]) is not bool:
                problems.append("uso_sin_declarar")
            elif row["usada_en_ajuste"]:
                if n in RESERVED:
                    problems.append("control_introducido_en_ajuste")
                if valid_hash(row["lectura_sha256"]):
                    adjustment.add(row["lectura_sha256"])
            if n in RESERVED and valid_hash(row["lectura_sha256"]):
                reserved.add(row["lectura_sha256"])
            values = [row[field] for field in MEASUREMENTS.get(n, ())]
            if any(value is None for value in values):
                problems.append("medicion_pendiente")
            elif n in MAXIMUM:
                if number(values[0]) > Decimal(MAXIMUM[n][1]):
                    problems.append("fuera_de_tolerancia")
                    counts["fuera_de_tolerancia"] += 1
            elif n == 13:
                low, high = distance_bounds(*values)
                if low <= 25 < high:
                    problems.append("intervalo_cruza_25m")
                elif low > 25:
                    problems.append("fuera_del_marco_para_revision")
            elif n == 16:
                distance, other = map(number, values)
                if radius is not None:
                    classification = separation(distance, radius, other)
                    if classification != "separado":
                        problems.append("plaza24_" + classification)
            if problems:
                row_issues[str(n)] = problems
        if adjustment & reserved:
            issues.append("lectura_de_control_reutilizada_en_ajuste")
        if not adjustment:
            issues.append("sin_lectura_de_ajuste")
        dossiers.append({"lugar": expected["lugar"], "pendientes": issues, "filas": row_issues,
                         "listo_para_revision": not issues and not row_issues})
    conflicts = 0
    for group in uses.values():
        if len(group) < 2:
            continue
        roles = {field for _, _, field, _ in group}
        problems = []
        if len(roles) > 1:
            problems.append("lectura_reutilizada_como_cotejo")
        readings = [r for r in group if r[2] == "lectura_sha256"]
        if any(r[1] in RESERVED for r in readings) and any(r[3] for r in readings):
            problems.append("lectura_de_control_reutilizada_en_ajuste")
        if len({r[0] for r in readings}) > 1:
            problems.append("lectura_compartida_entre_lugares")
        if problems:
            conflicts += 1
            for index in {r[0] for r in group}:
                dossier = dossiers[index]
                dossier["pendientes"].extend(x for x in problems if x not in dossier["pendientes"])
                dossier["listo_para_revision"] = False
    return {"version":VERSION, "expedientes":dossiers, "resumen":{**counts, "filas":21,
            "huellas_en_conflicto":conflicts,
            "para_revision":sum(r["listo_para_revision"] for r in dossiers)},
            "admite_expedientes":False, "autoriza_campana":False}


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("Campo JSON duplicado")
    return dict(pairs)


def reject_nonfinite(value):
    raise ValueError("Constante JSON no finita")


def read_sheet(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_float=Decimal, parse_constant=reject_nonfinite)


def main():
    parser = ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--plantilla", action="store_true")
    source.add_argument("--comprobar", type=Path)
    parser.add_argument("--solo-resumen", action="store_true")
    args = parser.parse_args()
    if args.plantilla:
        result = template()
    else:
        raw = args.comprobar.read_bytes()
        result = audit(read_sheet(raw))
        if args.solo_resumen:
            result.pop("expedientes")
        result["entrada_sha256"] = sha256(raw).hexdigest()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
