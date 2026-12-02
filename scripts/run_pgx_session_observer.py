#!/usr/bin/env python3
"""Arranca el socket PGX de desarrollo con los permisos de sesión del operador."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit_pgx_custody_mount import audit
from scripts.run_development_scene_observer import DevelopmentArchive
from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock
from src.tfg_phase0.factorial_observer import CodexGeneration, ObservationArchive, ObserverFailure, serve
from src.tfg_phase0.pgx_observer_session import SessionBoundArchive


class CustodyProbeArchive(DevelopmentArchive):
    def answer(self, request):
        raise ObserverFailure("OBSERVER_CUSTODY_PROBE_ONLY")

    def check_budget(self):
        # Certifica el transporte exclusivamente. El modo operativo exige
        # el recibo de cuotas original de ObservationArchive.
        return None


class BoundDevelopmentArchive(DevelopmentArchive):
    def answer(self, request):
        # La concesión de sesión se comprobó en SessionBoundArchive.
        # El contrato base mantiene el presupuesto y la reserva durable.
        return ObservationArchive.answer(self, request)


def forbidden_generation(*args):
    raise ObserverFailure("OBSERVER_CUSTODY_PROBE_ONLY")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--grants", required=True, type=Path)
    parser.add_argument("--publisher-uid", required=True, type=int)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--socket", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--custody-only", action="store_true")
    mode.add_argument("--codex", type=Path)
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--manifest-only", action="store_true")
    args = parser.parse_args()
    if args.manifest_only and (not args.codex or args.manifest_sha256):
        parser.error("--manifest-only requiere --codex y calcula el sello")
    if args.codex and not (args.manifest_sha256 or args.manifest_only):
        parser.error("El modo operativo requiere --manifest-sha256")

    os.umask(0o077)
    evidence = audit(json.loads(args.probe.read_bytes()))
    root = args.archive.resolve(strict=True)
    config = json.loads((root / "config.json").read_bytes())
    if (config["partition"] != "development_fixture" or root.stat().st_uid != os.geteuid()
            or root.stat().st_mode & 0o077 or config["runner_uid"] in (0, os.geteuid())
            or not 1 <= config["max_calls"] <= 6):
        raise ValueError("Identidades o partición incompatibles")
    if args.custody_only:
        archive = CustodyProbeArchive(root, config, forbidden_generation)
    else:
        archive = BoundDevelopmentArchive(root, config, CodexGeneration(args.codex, config))
    bound = SessionBoundArchive(archive, args.grants, args.publisher_uid, custody_only=args.custody_only)
    if args.manifest_only:
        print(json.dumps(bound.manifest, sort_keys=True))
        return
    if not args.custody_only:
        if bound.manifest["sha256"] != args.manifest_sha256:
            raise ValueError("El manifiesto del observador difiere del autorizado")
        archive.check_budget()
    print(json.dumps({**evidence, "observer_sha256": bound.manifest["sha256"],
                      "archive_budget_sha256": archive.manifest["sha256"],
                      "entrypoint_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                      "mode": "custody_only" if args.custody_only else "authorized"}, sort_keys=True), flush=True)
    with checkpoint_writer_lock(archive.root / "cache" / "service"):
        serve(args.socket, bound)


if __name__ == "__main__":
    main()
