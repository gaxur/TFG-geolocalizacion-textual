#!/usr/bin/env python3
"""Probe F511 CPU del atomic_write real usado por Qwen FreeText."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from backend.atlas_api.dialogue_sessions import atomic_write


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    directory = args.output.parent
    before = sorted(path.name for path in directory.iterdir())
    document = {"schema_version": "1.0", "contract_version": "dq-dev632-atomic-publication-probe-v1", "uid": os.getuid(), "gid": os.getgid(), "payload": "create-write-fsync-rename-read-cleanup"}
    atomic_write(args.output, document)
    loaded = json.loads(args.output.read_text())
    temporaries = sorted(path.name for path in directory.iterdir() if path.name.startswith(f".{args.output.name}."))
    if loaded != document or temporaries:
        raise SystemExit("publicación atómica o cleanup divergente")
    print(json.dumps({"status": "ATOMIC_PUBLICATION_PASS", "uid": os.getuid(), "gid": os.getgid(), "directory_mode": oct(directory.stat().st_mode & 0o777), "before": before, "published": args.output.name, "readback": True, "temporaries_after": temporaries}, sort_keys=True))
    return 0


if __name__ == "__main__": raise SystemExit(main())
