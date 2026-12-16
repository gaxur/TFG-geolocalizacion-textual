#!/usr/bin/env python3
"""Sirve las dos vistas de desarrollo mediante el transporte existente del observador."""

import argparse
from datetime import date
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock
from src.tfg_phase0.factorial_observer import (
    CodexGeneration, EGOCENTRIC, ObserverFailure, ObservationArchive, public_text,
    digest, fields, literal, private_read, query_id, serve, validate_request,
)


class DevelopmentArchive(ObservationArchive):
    """El punto nominal se conserva bajo custodia, fuera del contexto del observador."""

    evidence_kind = "photo"

    def _validate_dossier(self, doc, identifier):
        fields(doc, {"query_id", "description", "orientation_degrees", "evidence", "statements"})
        if doc["query_id"] != identifier or doc["orientation_degrees"] is not None or self.production:
            raise ValueError("El expediente exige desarrollo y orientación indeterminada")
        public_text(doc["description"])
        if len(doc["evidence"]) != 1 or not 1 <= len(doc["statements"]) <= 64:
            raise ValueError("Descripción o inventario de evidencia incompatibles")
        image, = doc["evidence"]
        fields(image, {"id", "kind", "path", "sha256", "source", "date", "authorized_for_codex"})
        query_id(image["id"])
        literal(image["source"], 512)
        date.fromisoformat(image["date"])
        if image["kind"] != self.evidence_kind or image["authorized_for_codex"] is not True:
            raise ValueError("Se requiere el tipo de evidencia autorizado para este servicio")
        self._asset(Path(image["path"]), image["sha256"], self.config["max_image_bytes"])
        seen = set()
        for row in doc["statements"]:
            fields(row, {"id", "literal", "evidence_ids", "verified_by"})
            query_id(row["id"])
            text = public_text(literal(row["literal"], 320))
            literal(row["verified_by"], 128)
            if (row["id"] in seen or row["evidence_ids"] != [image["id"]]
                    or EGOCENTRIC.search(text)):
                raise ValueError("Enunciado sin soporte para este expediente")
            seen.add(row["id"])

    def answer(self, request):
        validate_request(request)
        directory = self.root / "approvals"
        slot = f'{request["query_id"]}-Q{request["question"]["round"]}'
        body = private_read(directory / f"{slot}.json")
        if (set(body) != {"request_sha256", "observer_sha256", "maximum_calls", "approval_reference", "sha256"}
                or body["observer_sha256"] != self.manifest["sha256"]
                or body["request_sha256"] != digest(request) or body["maximum_calls"] != 1
                or not body["approval_reference"]):
            raise ObserverFailure("OBSERVER_AUTHORIZATION_INVALID")
        return super().answer(request)


def main():
    import json

    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--codex", required=True, type=Path)
    parser.add_argument("--socket", required=True, type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    args = parser.parse_args()
    root = args.archive.resolve(strict=True)
    config = json.loads((root / "config.json").read_bytes())
    if (config["partition"] != "development_fixture" or not 1 <= config["max_calls"] <= 6
            or config["runner_uid"] in (0, os.geteuid()) or os.geteuid() in (0, config["runner_uid"])
            or root.stat().st_uid != os.geteuid() or root.stat().st_mode & 0o077):
        raise ValueError("El servicio requiere cuentas separadas y archivo privado de desarrollo")
    archive = DevelopmentArchive(root, config, CodexGeneration(args.codex, config))
    if archive.manifest["sha256"] != args.manifest_sha256 or len(archive.documents) != 2:
        raise ValueError("Configuración o expedientes incompatibles con el observador sellado")
    with checkpoint_writer_lock(archive.root / "service"):
        serve(args.socket, archive)


if __name__ == "__main__":
    main()
