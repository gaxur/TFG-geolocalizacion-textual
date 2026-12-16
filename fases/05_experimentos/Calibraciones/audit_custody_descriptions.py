#!/usr/bin/env python3
"""Localiza entregas de descripciones en Atlas mediante recuentos y huellas."""

import argparse
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import pwd
import re
import stat
import unicodedata


CUSTODY_ROOT = Path("/srv/atlas-tfg/atlas-custody")
MAX_BYTES = 16 * 1024 * 1024
MAX_HASH_BYTES = 256 * 1024 * 1024
STRUCTURED = {".json", ".jsonl", ".ndjson", ".csv", ".tsv"}
PLAIN = {".txt", ".md"}
OPAQUE = {".pdf", ".doc", ".docx", ".odt", ".rtf", ".xls", ".xlsx", ".ods", ".zip", ".gz", ".7z"}
EXCLUDED = re.compile(
    r"(?:^|[-_. ])(?:h(?:3[89]|[45][0-9]|6[01])|results|gt|references?|referencias?|ground[-_]truth|"
    r"sellad[oa]s?|sealed|holdout|reservad[oa]s?|credentials?|credenciales?|secrets?)(?:[-_. ]|$)"
    r"|centro.*e0|e0.*centro",
)
LIKELY_NAME = re.compile(r"descrip|borrador|draft|texto|literal|testimonio|observacion|observation|cohorte|cohort")
DESCRIPTION_FIELDS = {
    "description", "description_es", "description_literal", "literal_description", "original_description",
    "description_text", "text_description", "descripcion", "descripcion_es", "descripcion_literal",
    "descripcion_original", "descripcion_textual", "texto_literal", "texto_descripcion", "observacion_literal",
    "testimonio_literal", "texto", "text",
}
WRAPPERS = {"descriptions", "descripciones", "records", "items", "rows", "rows_text", "casos", "cohort", "cohorte", "borradores"}


def normalized(text):
    return "".join(char for char in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(char))


def excluded(name):
    return name.startswith(".") or bool(EXCLUDED.search(normalized(name)))


def description(row, *, likely):
    if not isinstance(row, dict):
        return False, None
    keys = DESCRIPTION_FIELDS | ({"literal"} if likely else set())
    present = False
    for key, value in row.items():
        if isinstance(key, str) and normalized(key).replace(" ", "_") in keys:
            if isinstance(value, str) and value.strip():
                return True, value
            present = True
    return present, None


def structured_rows(suffix, raw):
    decoded = raw.decode("utf-8-sig")
    if suffix in {".jsonl", ".ndjson"}:
        return [json.loads(line) for line in decoded.splitlines() if line.strip()]
    if suffix == ".json":
        document = json.loads(decoded)
        if isinstance(document, list):
            return document
        if isinstance(document, dict):
            for key, rows in document.items():
                if normalized(key) in WRAPPERS and isinstance(rows, list):
                    return rows
            return [document]
        return []
    header = decoded.split("\n", 1)[0]
    separator = "\t" if suffix == ".tsv" else ","
    if suffix == ".csv" and any(mark in header for mark in ",;\t"):
        separator = csv.Sniffer().sniff(header, delimiters=",;\t").delimiter
    return list(csv.DictReader(io.StringIO(decoded, newline=""), delimiter=separator, strict=True))


def metadata(root, directory, name, descriptor, boundary, totals, review):
    """Abre únicamente archivos regulares del custodio sin resolver enlaces."""
    suffix = Path(name).suffix.casefold()
    path = (Path(directory) / name).relative_to(root)
    likely = bool(LIKELY_NAME.search(normalized(str(path))))
    if excluded(name) or suffix not in STRUCTURED | PLAIN | OPAQUE:
        return None
    info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
    if (not stat.S_ISREG(info.st_mode) or info.st_dev != boundary.st_dev
            or info.st_uid != boundary.st_uid or info.st_nlink != 1):
        return None
    totals["files_checked"] += 1
    row = {"candidate_id": sha256(os.fsencode(str(path))).hexdigest(),
           "directory_id": sha256(os.fsencode(str(path.parent))).hexdigest(),
           "format": suffix[1:], "bytes": info.st_size, "sha256": None, "records": None,
           "nonempty_literals": None, "distinct_literals": None, "nonempty_lines": None, "kind": "metadata_only"}
    if info.st_size > MAX_HASH_BYTES:
        totals["files_over_limit"] += 1
        return row, None, []
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=descriptor), "rb") as handle:
        opened = os.fstat(handle.fileno())
        if (opened.st_dev, opened.st_ino, opened.st_uid, opened.st_nlink) != (info.st_dev, info.st_ino, info.st_uid, 1):
            raise ValueError("El archivo cambió antes de la lectura")
        raw = handle.read(MAX_BYTES + 1) if suffix in STRUCTURED | PLAIN and info.st_size <= MAX_BYTES else b""
        checksum = sha256(raw)
        total = len(raw)
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            total += len(chunk)
            if total > MAX_HASH_BYTES:
                raise ValueError("El archivo excedió el tamaño del inventario durante la lectura")
            checksum.update(chunk)
        closed = os.fstat(handle.fileno())
        if (total, closed.st_size, closed.st_mtime_ns, closed.st_ctime_ns) != (
                info.st_size, info.st_size, info.st_mtime_ns, info.st_ctime_ns):
            raise ValueError("El archivo cambió durante la lectura")
    row["sha256"] = checksum.hexdigest()
    literals = []
    if suffix in STRUCTURED and info.st_size <= MAX_BYTES:
        try:
            fields = [description(item, likely=likely) for item in structured_rows(suffix, raw)]
        except (UnicodeDecodeError, ValueError, csv.Error, RecursionError):
            row["kind"] = "structured_unparsed"
        else:
            if not likely and not any(present for present, _ in fields):
                return None
            literals = [value for _, value in fields if value is not None]
            row.update(kind="structured", records=len(fields), nonempty_literals=len(literals),
                       distinct_literals=len(set(literals)))
    elif suffix in PLAIN and info.st_size <= MAX_BYTES:
        try:
            row.update(kind="plain_text", nonempty_lines=sum(bool(line.strip()) for line in raw.decode("utf-8-sig").splitlines()))
        except UnicodeDecodeError:
            pass
    reviewed = review == [row["candidate_id"], row["sha256"]]
    return row, path if reviewed else None, literals if reviewed else []


def scan(root, review=None):
    boundary = root.stat()
    totals = {"files_checked": 0, "files_over_limit": 0, "excluded_directories": 0, "errors": 0}
    matches = []

    def error(_):
        totals["errors"] += 1

    for directory, dirs, names, descriptor in os.fwalk(root, follow_symlinks=False, onerror=error):
        here = os.fstat(descriptor)
        if (here.st_dev, here.st_uid) != (boundary.st_dev, boundary.st_uid):
            totals["excluded_directories"] += 1
            dirs.clear()
            continue
        allowed = []
        for name in dirs:
            try:
                info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
                if (not excluded(name) and stat.S_ISDIR(info.st_mode) and info.st_dev == boundary.st_dev
                        and info.st_uid == boundary.st_uid):
                    allowed.append(name)
            except OSError as problem:
                error(problem)
        totals["excluded_directories"] += len(dirs) - len(allowed)
        dirs[:] = sorted(allowed)
        for name in sorted(names):
            try:
                if match := metadata(root, directory, name, descriptor, boundary, totals, review):
                    matches.append(match)
            except (OSError, ValueError) as problem:
                error(problem)
    return totals, matches


def group_candidates(candidates):
    groups = {}
    for row in candidates:
        key = row["directory_id"], row["format"]
        group = groups.setdefault(key, {"directory_id": key[0], "format": key[1], "files": 0,
                                        "structured_records": 0, "nonempty_literals": 0, "plain_nonempty_lines": 0})
        group["files"] += 1
        group["structured_records"] += row["records"] or 0
        group["nonempty_literals"] += row["nonempty_literals"] or 0
        group["plain_nonempty_lines"] += row["nonempty_lines"] or 0
    return [groups[key] for key in sorted(groups)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", nargs=2, metavar=("CANDIDATE_ID", "FILE_SHA256"),
                        help="Muestra solo en el terminal personal el archivo cotejado y sus literales reconocidos")
    args = parser.parse_args()
    if args.review and (not os.isatty(1) or any(not re.fullmatch(r"[a-f0-9]{64}", value) for value in args.review)):
        parser.exit(2, "La revisión personal requiere un terminal directo y dos huellas válidas.\n")
    try:
        custody = pwd.getpwnam("atlas-custody")
        if (os.geteuid() != custody.pw_uid or Path(custody.pw_dir) != CUSTODY_ROOT
                or CUSTODY_ROOT.resolve(strict=True) != CUSTODY_ROOT
                or CUSTODY_ROOT.stat().st_uid != custody.pw_uid or CUSTODY_ROOT.stat().st_mode & 0o077):
            parser.exit(2, "Se requiere la cuenta de custodia y su directorio privado de Atlas.\n")
        totals, matches = scan(CUSTODY_ROOT, args.review)
    except (OSError, KeyError):
        parser.exit(2, "El directorio de custodia no está disponible para esta cuenta.\n")
    if args.review:
        for row, path, literals in matches:
            if path is not None:
                print(json.dumps({"path": str(CUSTODY_ROOT / path), "file": row, "literals": [
                    {"id": sha256(f"{row['candidate_id']}:{row['sha256']}:{index}".encode()).hexdigest()[:20], "text": text}
                    for index, text in enumerate(literals, 1)
                ]}, ensure_ascii=True, indent=2))
                return 0
        parser.exit(2, "El candidato no coincide con su huella en custodia.\n")
    candidates = sorted((row for row, _, _ in matches), key=lambda row: row["candidate_id"])
    report = {"contract": "atlas-custody-description-discovery/v1", **totals,
              "candidate_count": len(candidates), "groups": group_candidates(candidates), "candidates": candidates}
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return int(bool(totals["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
