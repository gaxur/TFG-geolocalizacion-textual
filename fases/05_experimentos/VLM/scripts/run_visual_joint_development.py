#!/usr/bin/env python3
"""Fase 4. Una validación delegada gate/claims contra recibos CPU archivados."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys
from threading import Event
from time import monotonic
from uuid import uuid4


def read_reference(packet, lease, digest, read):
    sealed = read(packet / "pending.json")
    operation = sealed["expected"]
    key = sealed["plan"]["operation_sha256"]
    terminal = read(packet / "inbox" / "terminals" / f"{operation['operation_id']}.json")
    decision = read(packet / "state" / key / "decision.json")
    release = read(lease.root / f"{key}.release.json")
    run = read(packet / "out" / "run.json")
    if not (key == digest(operation) and decision["terminal"] == terminal
            and release["terminal_sha256"] == digest(terminal)
            and release["postflight_sha256"] == terminal["postflight_sha256"]
            and release["cgroup_state"] == "removed" and terminal["status"] == "SUCCEEDED"
            and decision["postflight"]["policy_compliant"] is True
            and terminal["result"]["resources"] == run["resources"]
            and terminal["result"].get("records", [terminal["result"].get("record")])
            == run.get("records", run.get("attempts"))):
        raise ValueError("Referencia histórica sin salida nativa y liberación verificadas")
    return run, release


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "runtime", "checkpoint-runtime", "archived-gate", "archived-claims",
                 "geometry-receipt", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--authority", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[4]
    sys.path[:0] = [str(root), str(args.runtime.resolve())]
    from src import tfg_phase0

    for tree in (args.runtime, args.source):
        tfg_phase0.__path__.append(str(tree.resolve() / "src" / "tfg_phase0"))
    from backend.atlas_api.dialogue_native import NativeWorkers, digest, read
    from backend.atlas_api.dialogue_refinement_native import NativeRefinement
    from backend.atlas_api.dialogue_sessions import atomic
    from backend.atlas_api.dialogue_workers import operation_for
    from research.dq_pilot_stage_lease_v1 import StageLease

    output = args.output.resolve()
    lease = StageLease.for_host()
    gate, gate_release = read_reference(args.archived_gate, lease, digest, read)
    claims, claim_release = read_reference(args.archived_claims, lease, digest, read)
    fixture = read(args.archived_claims / "inputs" / "fixture.json")
    [selection] = fixture["associations"]
    [asset] = read(args.archived_claims / "inputs" / "assets.json")["assets"]
    atoms = claims["approved_claims"]
    raw = (args.archived_claims / "inputs" / asset["logical_path"]).read_bytes()
    geometry = args.geometry_receipt.read_bytes()
    [assessment] = gate["attempts"]
    geometry_report = read(args.geometry_receipt)
    policy = read(args.source / "config" / "visual_quality_gate_v1.json")
    # El recibo CPU usó el mismo gate con la etiqueta del prompt de motivo único.
    policy["quality_model"]["prompt_version"] = gate["policy"]["quality_model"]["prompt_version"]
    if not (geometry_report["same_admitted_candidates"] is True
            and geometry_report["live_workers_started"] == 0
            and geometry_report["ground_truth_used"] is False
            and gate["policy"] == policy
            and policy["quality_model"]["prompt_version"] == "visual-image-quality-primary-reason-v2"
            and gate["resources"]["execution_profile"] == claims["resources"]["execution_profile"]
            and assessment["quality_decision"] == "ACCEPT"
            and assessment["image_sha256"] == selection["image_sha256"] == asset["sha256"] == sha256(raw).hexdigest()
            and len(raw) == asset["size_bytes"] and sum(atom["requires_ocr"] for atom in atoms) == 1):
        raise ValueError("Se necesita un par CPU válido con una única foto y un claim OCR")
    output.mkdir(mode=0o700)
    workers = NativeWorkers(output / "sessions")
    refiner = NativeRefinement(workers, args.source.resolve(), args.checkpoint_runtime.resolve(),
                               quality_policy=policy)
    photo = {**asset, "sequence_id": selection["sequence_id"]}
    with (output / photo["logical_path"]).open("xb") as stream:
        stream.write(raw)
    operation_input = {
        "phase": 4, "authority": args.authority, "maximum_launches": 1, "retries": 0,
        "technical_association": "blind_development_fixture",
        "archive_claim_release_sha256": digest(claim_release),
        "archive_gate_release_sha256": digest(gate_release),
        "geometry_replay_sha256": sha256(geometry).hexdigest(),
        "image_sha256": photo["sha256"], "claims": atoms, "ground_truth_used": False,
    }
    operation = operation_for(str(uuid4()), "vlm", 0, "supervised", operation_input)
    atomic(output / "delegated-scope.json", {"operation": operation, **operation_input})
    started = monotonic()
    result, receipt = refiner.gate_and_claims(
        operation, selection["candidate_id"], photo, atoms, output, Event(),
    )
    comparisons = {"gate": False, "claims": [], "vision_reused": False}
    if result is not None:
        resources = result["resources"]
        comparisons = {
            "gate": resources["gate"]["native_quality_output"] == gate["resources"]["native_quality_output"]
            and result["record"]["quality_decision"] == assessment["quality_decision"],
            "claims": [
                {"claim_id": after["claim_id"], "ocr": atom["requires_ocr"], "verdict": after["verdict"],
                 "equivalent": all(before[key] == after[key] for key in ("claim_id", "raw_output", "verdict"))}
                for atom, before, after in zip(atoms, claims["records"], result["records"], strict=True)
            ] if result["record"]["quality_decision"] == "ACCEPT" else [],
            "vision_reused": resources["vision_feature_reuse"]["vision_reused"] == len(atoms),
        }
    receipt_document = {
        "equivalent": comparisons["gate"] and len(comparisons["claims"]) == len(atoms)
        and all(row["equivalent"] for row in comparisons["claims"]),
        "comparison": comparisons, "elapsed_seconds": monotonic() - started,
        "supervised": receipt, "native": result,
    }
    atomic(output / "comparison.json", receipt_document)
    print(comparisons, flush=True)
    return 0 if receipt_document["equivalent"] and comparisons["vision_reused"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
