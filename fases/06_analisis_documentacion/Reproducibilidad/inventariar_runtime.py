"""Inventario agregado y de solo lectura de .runtime para Linux.

La clasificación es provisional. Nunca autoriza una eliminación o un traslado.
Solo el cotejo opcional lee el índice histórico de duplicados con huella conocida.
"""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat


ROOT = Path(__file__).resolve().parents[3]
INDEX = Path("cierre-2330-1512/duplicados-fisicos.json.gz")
INDEX_HASH = "57508c6ab8a14ed13073001a5c9a78eedb33b5c74160bc39de51ff54cdff82ee"
OPERATIONS = "operación o custodia"
COPY = "copia por cotejar"
TEMPORARY = "temporal candidato"

PROTECTED = re.compile(
    r"secret|credencial|credential|private|customer|sealed|holdout|ground.?truth|/gt[./_-]|authoriz"
    r"|h(3[89]|[45]\d|6[01])\b|/\.codex/|witness|official|observador|observer|/sessions/|/queries/"
    r"|/images/|/photos/|tokens?|checkpoints?|gallery-images|\.venv-cvgtext|weights|/packets/"
    r"|/operations/|/inbox/|/state/|/stagelease/|\.question$|\.answer$|\.lock$|\.sock$"
    r"|\.(jpg|webp|jpeg|png)$|\.session$|/\.git/|node_modules/|/chromium|/chrome|/ms-playwright/",
    re.I,
)
SERVICES = re.compile(
    r"custod|privad|aprobac|permission|/gt[/.]|lease|/requests/|/grants/|/venv/|/entorno/"
    r"|/site-packages/|/models?/|/personal-8080/",
    re.I,
)


def known_copies(runtime):
    path = runtime / INDEX
    if path.resolve() != path or not path.is_file():
        raise ValueError("Se requiere el índice local original de duplicados")
    packed = path.read_bytes()
    if sha256(packed).hexdigest() != INDEX_HASH:
        raise ValueError("Huella del índice de duplicados incompatible")
    groups = json.loads(gzip.decompress(packed))
    return {p: n for group in groups.values() for p, n, category, _ in group if category == "software"}


def classify(name, info, previous):
    if not stat.S_ISREG(info.st_mode) or PROTECTED.search(name):
        return OPERATIONS
    top = name.split("/", 2)[1]
    if top.startswith(("diario-", "atlas-runner", "atlas-primera", "pgx-custody",
                       "mvp-native", "mvp-real", "stagelease", "cutover")):
        return OPERATIONS
    if top.startswith("git-backups") or name.endswith(("-incremento.tgz", "-cadena.json", ".bundle",
                                                       "/restaurar.py", "/recuperar.py")):
        return "recuperación"
    if SERVICES.search(name):
        return OPERATIONS
    if re.search(r"\.osm([.]|$)|\.pbf$|\.pmtiles|\.geojson|/raster/|\.mbtiles"
                 r"|madrid-expansion.*(\.npy|\.npz|\.parquet)$", name, re.I):
        return "cartografía"
    if re.search(r"__pycache__|\.pyc$|/\.pytest_cache/|/node_modules/|\.tmp$", name):
        return TEMPORARY
    if re.search(r"backup|copia-limpia|paquete-extraido|/espejo/|/reproduccion/|/candidato/", name, re.I):
        return COPY
    if name.endswith((".py", ".sh", ".mjs", ".js", ".patch")):
        return COPY if previous.get(name) == info.st_size else "herramienta por revisar"
    if name.endswith((".tgz", ".tar.gz", ".tar.xz", ".zip", ".tar", ".gz", ".xz")):
        return "recuperación"
    if re.search(r"informe|review|ensayo|evidenc|prueba|receipt|[.]md$|[.]pdf$|[.]jsonl$"
                 r"|[.]csv$|[.]tsv$|manifest|[.]sha256|sha256sums|acta", name, re.I):
        return "evidencia potencial"
    if top.startswith(("dq-", "independent-", "qwen-", "madrid-")):
        return "histórico"
    if re.search(r"\.log([.0-9]+)?$|\.out$|\.err$|\.stdout$|\.stderr$|\.pid$|\.cache|/logs/"
                 r"|listener|server|\.so|\.pak$|\.lock|\.lck|\.c$|\.h$|\.sqlite|\.bin$|\.dat$", name, re.I):
        return OPERATIONS
    if name.lower().endswith((".json", ".txt", ".yaml", ".yml")):
        return "registro por revisar"
    if re.search(r"tmp-|/tmp/|[.]tmp|cache/", name, re.I):
        return TEMPORARY
    if re.search(r"/cierre-|/reanudacion-|/historia-|/ventana-|/corte-|/psi-|/atlas-[0-9]"
                 r"|/orden-|/continuacion-|/tfg-autonomous-", name, re.I):
        return "histórico"
    return "sin resolver"


def inventory(runtime, *, compare=False):
    runtime = runtime.absolute()
    if runtime.resolve() != runtime or not runtime.is_dir():
        raise ValueError("Se requiere un directorio .runtime local")

    def check_lease():
        if os.path.lexists(runtime / "stagelease/owner.json"):
            raise RuntimeError("StageLease en uso. Inventario interrumpido")

    check_lease()
    previous = known_copies(runtime) if compare else {}
    groups = defaultdict(Counter)
    inodes = set()
    errors = Counter()
    digest = sha256()

    def unreadable(error):
        errors[error.errno] += 1

    for folder, dirs, names, fd in os.fwalk(runtime, follow_symlinks=False, onerror=unreadable):
        check_lease()
        dirs.sort()
        relative = Path(folder).relative_to(runtime)
        for filename in sorted(names) + dirs:
            try:
                info = os.stat(filename, dir_fd=fd, follow_symlinks=False)
            except OSError as error:
                unreadable(error)
                continue
            if stat.S_ISDIR(info.st_mode):
                continue
            path = str(Path(".runtime") / relative / filename)
            category = classify(path, info, previous)
            counts = groups[category]
            counts["n"] += 1
            counts["bytes"] += info.st_size
            inode = (info.st_dev, info.st_ino)
            if inode not in inodes:
                counts["allocated"] += info.st_blocks * 512
                inodes.add(inode)
            digest.update(os.fsencode(path) + b"\0" + category.encode() + b"\0"
                          + str(info.st_size).encode() + b"\n")
    check_lease()
    total = sum(groups.values(), Counter())
    return dict(classes=groups, errors=errors, entries=total["n"], size=total["bytes"],
                allocated=total["allocated"], metadata_sha256=digest.hexdigest(),
                duplicate_index=INDEX_HASH if compare else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cotejar-duplicados", action="store_true", help="Verificar el índice del 15 de diciembre")
    options = parser.parse_args()
    print(json.dumps(inventory(ROOT / ".runtime", compare=options.cotejar_duplicados),
                     ensure_ascii=False, indent=2, sort_keys=True))
