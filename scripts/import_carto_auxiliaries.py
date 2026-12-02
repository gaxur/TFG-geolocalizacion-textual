#!/usr/bin/env python3
"""Importa los ZIP locales Carto por flujo conservando las tablas y sus índices."""

from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlparse
from zipfile import ZipFile

import psycopg2
import yaml


def main():
    importer_path, config = (Path(value) for value in sys.argv[1:])
    importer = runpy.run_path(str(importer_path))
    document = yaml.safe_load(config.read_text(encoding="utf-8"))
    settings, sources = document["settings"], document["sources"]
    database = settings["database"]
    schema, temp_schema = settings["schema"], settings["temp_schema"]
    conn = psycopg2.connect(database=database)
    try:
        importer["database_setup"](conn, temp_schema, schema, settings["metadata_table"])
        for name, source in sources.items():
            url = urlparse(source["url"])
            if url.scheme != "file" or url.netloc or source["archive"]["format"] != "zip" or not name.isidentifier():
                raise ValueError("El lote solo admite archivos ZIP locales con tablas Carto identificadas")
            archive_path = Path(unquote(url.path))
            table = importer["Table"](name, conn, temp_schema, schema, settings["metadata_table"])
            table.clean_temp()
            print(f"Carto {name}: extrayendo miembros sellados", flush=True)
            with TemporaryDirectory(dir="/tmp", prefix=f"carto-{name}-") as scratch:
                with ZipFile(archive_path) as archive:
                    members = source["archive"]["files"]
                    if source["file"] not in members or any(Path(item).is_absolute() or ".." in Path(item).parts
                                                           for item in members):
                        raise ValueError(f"Miembros ZIP no coherentes en {name}")
                    archive.extractall(scratch, members=members)
                print(f"Carto {name}: importando todas las geometrías", flush=True)
                subprocess.run(["ogr2ogr", "-f", "PostgreSQL", "-lco", "GEOMETRY_NAME=way",
                                "-lco", "SPATIAL_INDEX=FALSE", "-lco", "EXTRACT_SCHEMA_FROM_LAYER_NAME=YES",
                                "-nln", f"{temp_schema}.{name}", *source.get("ogropts", ()),
                                f"PG:dbname={database}", str(Path(scratch) / source["file"])], check=True)
                table.index()
                if settings.get("renderuser"):
                    table.grant_access(settings["renderuser"])
                table.replace(str(archive_path.stat().st_mtime))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
