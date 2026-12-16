"""Regenera una hoja vacía desde el protocolo y la clasificación de las fichas."""
import csv
from pathlib import Path
import sys

if __package__:
    from . import calibration_cards as cards
else:
    import calibration_cards as cards


def field_rows(blank):
    """Solo acepta el modelo sin mediciones. Nunca redistribuye datos del custodio."""
    rows = list(csv.reader(blank))
    if (len(rows) != 22 or len(rows[0]) != 19
            or rows[0][:4] != ["recorrido", "calibracion", "uso", "medicion"]):
        raise ValueError("Cabecera o número de filas inesperados")
    protocol = cards.source_rows()
    yield ["fila", *rows[0], "criterio", "control_excluido_del_ajuste"]
    for i, (name, numbers) in enumerate(cards.check.GROUPS):
        for n in numbers:
            old = rows[n]
            place, task, precision, _ = protocol[n]
            route = "Centro" if i < 3 else "Retiro"
            if (len(old) != len(rows[0]) or any(value.strip() for value in old[4:])
                    or old[:2] != [route, name] or not name in place):
                raise ValueError(f"El modelo de la fila {n} está relleno o no corresponde al protocolo")
            reserved = n in cards.check.RESERVED
            role = "control reservado" if reserved else "cámara" if n == numbers.start else "ajuste"
            yield [n, route, name, role, task, *old[4:], precision, "sí" if reserved else "no"]


def export(source, output):
    with Path(source).open(encoding="utf-8-sig", newline="") as file:
        rows = list(field_rows(file))
    with Path(output).open("x", encoding="utf-8-sig", newline="") as file:
        csv.writer(file).writerows(rows)


if __name__ == "__main__":
    export(*sys.argv[1:])
