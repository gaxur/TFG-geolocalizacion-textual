#!/usr/bin/env python3
"""Contrasta el panel de Q1 archivado con una proyección sellada por el custodio."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.atlas_api.dialogue_checkpoint import check_archived_q1_panel
from backend.atlas_api.dialogue_workers import StageStopped
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion


def check(snapshot, snapshot_sha, manifest, canonical_sha, file_sha):
    raw = snapshot.read_bytes()
    if sha256(raw).hexdigest() != snapshot_sha:
        raise ValueError("Huella del expediente archivado divergente")
    if sha256(manifest.read_bytes()).hexdigest() != file_sha:
        raise ValueError("Huella de bytes del manifiesto divergente")
    policy = PhotoExclusion.load(manifest, canonical_sha)
    if not policy.hashes or sha256(manifest.read_bytes()).hexdigest() != file_sha:
        raise ValueError("El manifiesto carece de huellas exactas o cambió durante la carga")
    state = json.loads(raw)
    stored_panel, = state["panels"]
    entry, = state["rankings"]
    if (state["round"], entry["round"], stored_panel["round"]) != (0, 0, 0):
        raise ValueError("El expediente no corresponde a la entrada de Q1")
    panel = {key: value for key, value in stored_panel.items() if key != "round"}
    photos = check_archived_q1_panel(snapshot, panel, entry["ranking"], policy, minimum=state["visual_minimum"])
    return {
        "status": "PASS_PANEL",
        "source_snapshot_sha256": snapshot_sha,
        "panel_sha256": digest(panel),
        "exclusion_canonical_sha256": policy.seal,
        "exclusion_file_sha256": file_sha,
        "jpeg_count": len(photos),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--snapshot-sha256", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--canonical-sha256", required=True)
    parser.add_argument("--file-sha256", required=True)
    args = parser.parse_args()
    try:
        report = check(args.snapshot, args.snapshot_sha256, args.manifest, args.canonical_sha256, args.file_sha256)
    except (OSError, KeyError, ValueError, StageStopped) as error:
        parser.exit(1, f"Panel Q1 vetado ({type(error).__name__}).\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
