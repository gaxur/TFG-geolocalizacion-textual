"""Contraste opcional en custodia entre la hoja y un acta independiente previamente identificada.

Solo abre dos JSON explícitos. No recibe archivos de imagen, rutas de evidencias,
datos personales ni coordenadas. El diagnóstico no autentica al emisor del acta.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

if __package__:
    from . import check_calibration_receipts as check
else:
    import check_calibration_receipts as check

VERSION = "calibration-independent-review/v1"
LIMIT = 256 * 1024


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def magnitude(value):
    if value is None:
        return None
    d = check.number(value)
    # Nunca redondear a la precisión por defecto de decimal ni convertir a float.
    if d == 0:
        return "0"
    whole, _, frac = format(d, "f").partition(".")
    return (whole + "." + frac.rstrip("0")).removesuffix(".")


def draft(sheet):
    check.audit(sheet)
    groups = []
    for group in sheet["expedientes"]:
        common = dict(version=VERSION, lugar=group["lugar"], actas=group["actas"],
                      incertidumbre_horizontal_m=magnitude(group["incertidumbre_horizontal_m"]))
        binding = digest(common)
        rows = []
        for source in group["filas"]:
            row = dict(source)
            for name in check.MEASUREMENTS.get(row["fila"], ()):
                row[name] = magnitude(row[name])
            rows.append(dict(fila=row["fila"], fila_sha256=digest([binding, row]),
                             original_marcado_sha256=None, responsable_lectura=None, responsable_cotejo=None))
        groups.append(dict(ficha_sha256=binding, filas=rows))
    return dict(version=VERSION, expedientes=groups)


def verify(sheet_raw, review_raw, expected_review):
    if not check.valid_hash(expected_review) or sha256(review_raw).hexdigest() != expected_review:
        raise ValueError("Huella del acta distinta de la recibida por el canal independiente")
    sheet, review = map(check.read_sheet, (sheet_raw, review_raw))
    expected = draft(sheet)
    report = check.audit(sheet)
    check.check_keys(review, expected)
    if review["version"] != VERSION or not isinstance(review["expedientes"], list):
        raise ValueError("Formato de revisión incompatible")
    bound = independent = marks = ready = 0
    reserved = 0
    for template, group, state in zip(expected["expedientes"], review["expedientes"],
                                      report["expedientes"], strict=True):
        check.check_keys(group, template)
        if not isinstance(group["filas"], list):
            raise ValueError("Cotejos ausentes")
        same = group["ficha_sha256"] == template["ficha_sha256"]
        ok = same and state["listo_para_revision"]
        for source, row in zip(template["filas"], group["filas"], strict=True):
            check.check_keys(row, source)
            if type(row["fila"]) is not int or row["fila"] != source["fila"]:
                raise ValueError("Numeración de cotejo incompatible")
            for key, value in row.items():
                if key != "fila" and value is not None and not check.valid_hash(value):
                    raise ValueError("El cotejo solo acepta huellas opacas")
            match = same and row["fila_sha256"] == source["fila_sha256"]
            names = (row["responsable_lectura"], row["responsable_cotejo"])
            different = all(names) and names[0] != names[1]
            marked = row["original_marcado_sha256"] is not None
            bound += int(match)
            independent += int(match and different)
            marks += int(match and marked)
            complete = match and different and marked and str(source["fila"]) not in state["filas"]
            reserved += int(complete and source["fila"] in check.RESERVED)
            ok = ok and complete
        ready += int(ok)
    return dict(version=VERSION, filas_vinculadas=bound, responsables_declarados_distintos=independent,
                originales_marcados_referenciados=marks, controles_cotejados=reserved,
                fichas_con_cotejo_completo=ready, para_revision_numerica=report["resumen"]["para_revision"],
                autentica_identidades=False, admite_expedientes=False, autoriza_campana=False)


def read(path):
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("Se requiere una ruta directa")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT:
            raise ValueError("El documento debe ser un JSON ordinario acotado")
        data = stream.read(LIMIT+1)
        if len(data) != info.st_size:
            raise ValueError("Cambió el tamaño del documento")
        return data


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("hoja", type=Path)
    op = parser.add_mutually_exclusive_group(required=True)
    op.add_argument("--borrador-privado", type=Path)
    op.add_argument("--acta", type=Path)
    parser.add_argument("--huella-acta")
    args = parser.parse_args()
    if bool(args.acta) != bool(args.huella_acta):
        parser.error("--acta y --huella-acta deben usarse conjuntamente")
    try:
        raw = read(args.hoja)
        if args.borrador_privado:
            content = draft(check.read_sheet(raw))
            fd = os.open(args.borrador_privado, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(content, stream, indent=2)
                stream.write("\n")
            return
        result = verify(raw, read(args.acta), args.huella_acta)
    except (OSError, ValueError, TypeError, RecursionError, KeyError) as error:
        parser.exit(2, f"Contraste de custodia no verificable ({type(error).__name__}).\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
