#!/usr/bin/env python3
"""Reproduce sin modelos el historial completo en los dos montajes archivados."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from scripts import prepare_qwen_text_independent as archive
from src.tfg_phase0 import dialogue_proposition_history as history, dialogue_scene_propositions as scene


def audit():
    read, sha, digest, require = archive.read, archive.sha256, archive.digest, archive.require
    closure_path = archive.CLOSURE / "consolidated-report.json"
    closure = read(closure_path)
    session_file, = (name for name in closure["sha256"] if name.startswith("expanded/sessions/"))
    session_path = archive.CLOSURE / session_file
    session = read(session_path)
    require(sha(session_path) == closure["sha256"][session_file], "Cierre archivado divergente")
    mounts = archive.BASE / "ct2l-qwen-dq-vlm-followup-20261201/qwen-mount-verify"
    stages, checkpoint = [], {}
    for index, (area, operation) in enumerate(archive.ARCHIVES):
        source = archive.BASE / area / "expanded/operations" / operation
        expected = read(source / "pending.json")["expected"]
        terminal_path = source / "inbox/terminals" / f"{operation}.json"
        terminal = read(terminal_path)
        require(terminal["status"] == "SUCCEEDED" and terminal["operation_sha256"] == digest(expected)
                and terminal["output_sha256"] == digest(terminal["result"]),
                "La propuesta debe proceder de un recibo Qwen íntegro")
        decisions = []
        mount_hashes = {}
        for mount in ("ordinary", "factorial/native"):
            pending = mounts / mount / "expanded/operations" / operation / "pending.json"
            replay = read(pending)["expected"]
            values = replay["input"]
            require(values == expected["input"], "Entrada histórica divergente entre montajes")
            proposal = archive.blocks.cartographic_proposal(
                values["state"], values["turns"], values["request"], raw_output=terminal["result"]["raw_output"],
                producer=expected["model"]["model_id"],
            )
            require(proposal == session["text_proposals"][index]["proposal"], "Propuesta no reproducida")
            decisions.append(history.assess(values["state"], proposal))
            mount_hashes[mount] = sha(pending)
        decision, factorial = decisions
        require(decision == factorial and decision["decision"] == "admitted"
                and decision["before"] == checkpoint and not decision["retire"]
                and all(decision["after"].get(key) == value for key, value in checkpoint.items()),
                "Cobertura del historial o paridad de admisión incompleta")
        checkpoint = decision["checkpoint"]
        stages.append({"stage": expected["stage"], "mount_hashes": mount_hashes,
                       "terminal_file_sha256": sha(terminal_path), **decision})
    return {
        "contract": history.POLICY, "status": "archive_parity_pass",
        "implementations": {Path(module.__file__).name: sha(Path(module.__file__)) for module in (history, scene)},
        "closure_sha256": sha(closure_path), "session_sha256": sha(session_path), "stages": stages,
        "model_loads": 0, "inferences": 0, "downloads": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = audit()
    archive.publish(args.output, archive.native_bytes(result))
    print([(stage["stage"], stage["active_fact_count"]) for stage in result["stages"]])


if __name__ == "__main__":
    main()
