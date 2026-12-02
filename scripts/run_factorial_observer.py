#!/usr/bin/env python3
"""Fase 5. Valida y sirve expedientes bajo la cuenta Linux del observador."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock
from src.tfg_phase0.factorial_observer import CodexGeneration, ObservationArchive, private_write, serve


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--codex", type=Path, required=True)
    actions = parser.add_subparsers(dest="action", required=True)
    freeze = actions.add_parser("freeze")
    freeze.add_argument("--manifest", type=Path, required=True)
    run = actions.add_parser("serve")
    run.add_argument("--socket", type=Path, required=True)
    run.add_argument("--sha256", required=True)
    args = parser.parse_args()
    config = json.loads((args.archive / "config.json").read_bytes())
    generation = CodexGeneration(args.codex, config)
    archive = ObservationArchive(args.archive, config, generation)
    if args.action == "freeze":
        identity = {key: value for key, value in archive.manifest.items() if key != "sha256"}
        manifest = private_write(args.manifest, identity)
        print(manifest["sha256"])
        return
    if archive.manifest["sha256"] != args.sha256:
        raise ValueError("Los expedientes o la configuración difieren del observador congelado")
    with checkpoint_writer_lock(archive.root / "service"):
        serve(args.socket, archive)


if __name__ == "__main__":
    main()
