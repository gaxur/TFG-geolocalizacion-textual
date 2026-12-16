#!/usr/bin/env python3
"""Cualifica en CPU el menú de un handoff de desarrollo liberado y sin GT."""

import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from scripts import prepare_f53_selector_qualification as offline
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_supervisor_dispatch import digest


def write_once(path, document):
    with path.open("xb") as stream:
        stream.write(canonical_bytes(document) + b"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    offline.require(os.environ.get("CUDA_VISIBLE_DEVICES") == ""
                    and os.environ.get("HF_HUB_OFFLINE") == "1"
                    and os.environ.get("TRANSFORMERS_OFFLINE") == "1", "Se requiere entorno CPU sin red")
    source_path = args.handoff.resolve(strict=True)
    raw = source_path.read_bytes()

    offline.require(sha256(raw).hexdigest() == args.sha256, "Handoff divergente")
    handoff = json.loads(raw)
    offline.paths()
    runtime = offline.read(offline.RUNTIME)
    from backend.atlas_api import dialogue_refinement_selector_candidate as selector
    from src.tfg_phase0.f53_selector_contract import selection_input, validate_selection_input

    source = offline.load_case(handoff)
    source_provenance = handoff["provenance"]
    offline.require(source_provenance["source_session_sha256"] and source_provenance["reserve_size"] == 50,
                    "Handoff sin recibo de una reserva Top-50")
    prepared = selector.prepare(source, source_provenance["session_id"])
    offline.require(prepared["selection"] is not None, "Este handoff no requiere selector")
    inputs = selection_input(prepared)
    validate_selection_input(inputs)
    schema = inputs["native_schema"]
    # Una alternativa de gramática por grupo. El recibo no la convierte en referencia semántica.
    witness = {key: schema["properties"][key]["enum"][1] for key in schema["required"]}
    proof = offline.isolated_probe(inputs, witness)

    os.umask(0o077)
    args.output.mkdir(mode=0o700, parents=False, exist_ok=False)
    receipt = args.output.resolve() / "selector-decoder.json"
    write_once(receipt, {
        "contract": "atlas-f53-handoff-selector-decoder/v1", "python": runtime["python"],
        "base_decoder_seal_sha256": runtime["decoder_seal_sha256"],
        "handoff_sha256": digest(handoff), "input": inputs, "qualification": proof,
    })
    with receipt.open("rb") as stream:
        fingerprint = file_digest(stream, "sha256").hexdigest()
    write_once(receipt.with_name("runtime.json"), {**runtime, "selector_proof": {
        "path": str(receipt), "sha256": fingerprint}, "max_new_tokens": inputs["generation"]["max_new_tokens"]})
    print(json.dumps({"selector_proof_sha256": fingerprint, "selection_sha256": inputs["selection_sha256"],
                      "generation_calls": 0}))

if __name__ == "__main__":
    main()
