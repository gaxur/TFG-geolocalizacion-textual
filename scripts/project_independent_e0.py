#!/usr/bin/env python3
"""Proyecta Qwen/CT2L E0 persistidos a un expediente independiente."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.atlas_api.dialogue_handoff import project_independent_e0
from src.tfg_phase0 import dialogue_text_blocks as blocks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("session", "ct2l-plan", "catalog", "embedding", "visual", "output"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    parser.add_argument("--validation-id", type=UUID)
    args = parser.parse_args()
    source = args.session.read_bytes()
    session = json.loads(source)
    pending = json.loads(args.ct2l_plan.read_bytes())
    expected, plan = pending["expected"], pending["plan"]
    inp = expected["input"]
    checkpoint = session["rankings"][0]
    query = checkpoint["query"]
    operation_id = expected["operation_id"]
    if (inp["query_id"] != f"dq-iterative-{session['id']}-E0" or inp["text"] != query["text"]
            or inp["text_sha256"] != query["text_sha256"]
            or inp["interpretation_sha256"] != blocks.digest(session["text_proposals"][0])
            or expected["component"] != "crosstext2loc" or expected["ground_truth_used"] is not False
            or not any(row["status"] == "SUCCEEDED" and row["operation"]["operation_id"] == operation_id
                       and row["operation"]["stage"] == "retrieval" for row in session["workers"])):
        raise ValueError("La recuperación CT2L sellada no corresponde a este E0")
    handoff = project_independent_e0(
        session, plan["files"], validation_id=str(args.validation_id or uuid4()),
        catalog_bytes=args.catalog.read_bytes(), embedding_bytes=args.embedding.read_bytes(),
        visual_bytes=args.visual.read_bytes(),
    )
    handoff["provenance"].update(source_session_file_sha256=sha256(source).hexdigest(),
                                 source_ct2l_operation_id=operation_id)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(handoff, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
