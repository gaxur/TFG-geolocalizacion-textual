#!/usr/bin/env python3
"""Prepara una propuesta F5.3 o VLM desde la petición de la sesión y el plan nativo."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest
from src.tfg_phase0.pgx_trajectory_scope import refinement_scope


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--pending", type=Path, required=True)
    parser.add_argument("--custody-receipt-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    uid = os.geteuid()
    document = refinement_scope(decode(bounded_file(args.request, uid)),
                                decode(bounded_file(args.pending, uid, limit=1024**2)),
                                custody_receipt_sha256=args.custody_receipt_sha256)
    os.umask(0o077)
    with args.output.open("xb") as stream:
        stream.write(canonical_bytes(document) + b"\n")
    print(json.dumps({"manifest_sha256": digest(document), "status": document["status"],
                      "slot": document["stage_order"][0]["id"], "approved": False}))


if __name__ == "__main__":
    main()
