"""Verifica las rutas propias del inventario, sin leer datos ni consultar servicios."""

import csv
import os
from collections import Counter
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
AREAS = ("config", "docs", "research", "scripts", "src", "tests")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def local(name):
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts and path.parts
            and path.parts[0] in (*AREAS, "fases"), f"Ruta inesperada {name!r}")
    path = ROOT / path
    require(path.parent.resolve() == path.parent, f"Directorio indirecto {name}")
    return path


def sources():
    output = subprocess.check_output(
        ["git", "ls-files", "-co", "--exclude-standard", "-z", "--", *AREAS], cwd=ROOT,
    )
    return {os.fsdecode(name) for name in output.split(b"\0")
            if name and os.path.lexists(ROOT / os.fsdecode(name))}


def verify():
    phases = {int(p.name[:2]): p for p in (ROOT / "fases").glob("[0-9][0-9]_*") if p.is_dir()}
    require(set(phases) == set(range(1, 7)), "Falta una fase oficial")
    with (HERE / "rutas.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    previous, expected, targets = set(), set(), set()
    for row in rows:
        origin, name = row["origen"], row["destino"]
        if origin:
            require(origin not in previous, f"Origen repetido {origin}")
            previous.add(origin)
            if origin != name:
                require(not os.path.lexists(local(origin)), f"Permanece el origen {origin}")
        target = local(name)
        link = row["enlace_a"]
        if link:
            end = local(link)
            require(target.is_symlink() and os.readlink(target) == os.path.relpath(end, target.parent)
                    and not end.is_symlink() and end.is_file(), f"Enlace indirecto o roto {name}")
        else:
            require(not target.is_symlink() and target.is_file(), f"Destino incorrecto {name}")
        phase, component = phases[int(row["fase"])], row["componente"]
        if component != "Documentación transversal":
            folder = phase / component
            local(str(folder.relative_to(ROOT)))
            require((folder / "README.md").is_file(), f"Falta la guía de {component}")
            if row["accion"] == "traslado":
                require(target.is_relative_to(folder), f"Propietario incorrecto {name}")
        if row["accion"] == "traslado":
            require(name not in targets, f"Traslado repetido {name}")
            targets.add(name)
        if Path(name).parts[0] in AREAS:
            expected.add(name)
    diff = expected ^ sources()
    require(not diff, f"{len(diff)} rutas generales requieren revisar el inventario")
    for line in (HERE / "regresion_cpu.txt").read_text(encoding="utf-8").splitlines():
        require(local(line.split("::")[0]).is_file(), f"Falta la prueba {line}")
    print(f"{len(rows)} registros, {len(targets)} traslados, {len(expected)} rutas generales")
    print(dict(sorted(Counter(Path(k).parts[0] for k in expected).items())))


if __name__ == "__main__":
    verify()
